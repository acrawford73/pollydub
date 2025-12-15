import os
import uuid
import logging

from celery import shared_task, chain, group, Task
from django.conf import settings
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files import File
from django.db import transaction
from django.utils import timezone

from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation, Segment

from transcriptions.utils import whisper_local, srt_tools
from translations.utils import translate_local

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)


# def load_marian_translation_model(argos_model_name):
# 	tok = MarianTokenizer.from_pretrained(marian_model_name)
# 	model = MarianMTModel.from_pretrained(marian_model_name)
# 	return tok, model


@shared_task(bind=True)
def translate_captions_task(self, media_id, target_language):
	try:
		media = Media.objects.get(pk=media_id)
		user_id = media.owner.id
		logger.debug(f"Media found: media={media_id}, task=translate_captions_task, user={user_id}")
	except Media.DoesNotExist:
		logger.error(f"Media not found: media={media_id}, task=translate_captions_task")
		raise ValueError("Media not found in database: task=translate_captions_task")
	
	# Get the target language object
	try:
		target_lang = Language.objects.get(code_iso_639_1=target_language, enabled=True)
		logger.debug(f"Target language found: target_language={target_language}, task=translate_captions_task, media={media_id}, user={user_id}")
	except Language.DoesNotExist:
		logger.error(f"Target language code not supported or not enabled: target_language={target_language}, task=translate_captions_task, media={media_id}, user={user_id}")
		raise ValueError("Target language code not supported or not enabled: task=translate_captions_task")
	
	# Get the original transcription from DB
	# Must be status = Complete
	try:
		transcription = Transcription.objects.get(media=media_id) #, status=Transcription.Status.COMPLETE)
		srt_text = transcription.srt_text
		original_language = transcription.original_language
		logger.debug(f"Transcription found: media={media_id}, original_language={original_language}, target_language={target_language}, task=translate_captions_task, user={user_id}")
	except Transcription.DoesNotExist:
		logger.error(f"Transcription not found: media={media_id}, task=translate_captions_task, user={user_id}")
		raise RuntimeError("Transcription not found: task=translate_captions_task")
	
	media.status = Media.Status.TRANSLATING
	media.save(update_fields=["status"])
	logger.debug(f"Media status updated: status={media.status}, task=translate_captions_task, media={media_id}, user={user_id}")
	
	try:
		started_at = timezone.now()
		translated_srt = srt_tools.srt_translate_text_only(srt_text, lambda lines: translate_local.translate_lines(lines, src={original_language}, tgt=target_language))
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		logger.debug(f"Translated SRT captions: media={media_id}, target_language={target_language}, original_language={original_language}, task=translate_captions_task, user={user_id}")
	except Exception as e:
		logger.error(f"Error translating SRT captions: media={media_id}, target_language={target_language}, original_language={original_language}, task=translate_captions_task, user={user_id}, error='{e}'")
		raise ValueError("Error translating SRT captions")
	
	try:
		translation, created = Translation.objects.update_or_create(
			media=media,
			target_language=target_lang,
			defaults={
				'owner': media.owner,
				'srt_text': translated_srt,
				'started_at': started_at,
				'finished_at': finished_at,
				'runtime': runtime,
				'status': Translation.Status.COMPLETE,
			}
		)
		media.status = Media.Status.READY
		media.save(update_fields=["status"])
		logger.debug(f"Media status updated: status={media.status}, task=translate_captions_task, media={media_id}, user={user_id}")
		
		logger.info(f"Captions translated successfully: media={media_id}, target_language={target_language}, original_language={original_language}, task=translate_captions_task, user={user_id}")
		return str(translation.id)
	except Exception as e:
		translation.status = Translation.Status.FAILED
		translation.last_error = str(e)
		translation.save(update_fields=["status", "last_error"])
		logger.debug(f"Translation status updated: status={translation.status}, task=translate_captions_task, media={media_id}, user={user_id}")
		
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		logger.debug(f"Media status updated: status={media.status}, task=translate_captions_task, media={media_id}, user={user_id}")

		logger.error(f"Error saving translation: media={media_id}, target_language={target_language}, original_language={original_language}, task=translate_captions_task, user={user_id}, error='{e}'")
		raise ValueError("Error saving translation: task=translate_captions_task")



class BaseTaskWithRetry(Task):
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 3, 'countdown': 10}
	retry_backoff = True


# Why is this duplicated?
@shared_task(bind=True, base=BaseTaskWithRetry)
def translate_caption_task(self, media_id, lang_code):
	media = Media.objects.get(pk=media_id)
	try:
		# get original segments from metadata for good per-segment translation preserving timing
		segments = media.metadata.get("segments", [])
		if not segments:
			raise RuntimeError("No segments in metadata to translate")

		language = Language.objects.get(code=lang_code)
		argos_model_name = language.argos_model or f"Helsinki-NLP/opus-mt-en-{language.code_iso_639_1}"
		# load tokenizer and model
		tok, model = load_translation_model(argos_model_name)
		translated_segments = []
		for seg in segments:
			text = seg.get("text", "").strip()
			if not text:
				translated_text = ""
			else:
				batch = tok.prepare_seq2seq_batch([text], return_tensors="pt")
				translated = model.generate(**batch)
				translated_text = tok.batch_decode(translated, skip_special_tokens=True)[0]
			translated_segments.append({"start": seg["start"], "end": seg["end"], "text": translated_text})

		srt_text = srt_tools.segments_to_srt(translated_segments)
		caption, _ = Transcription.objects.update_or_create(
			media=media,
			original_language=language,
			defaults={"srt_text": srt_text}
		)
		# write to disk
		user_id = media.owner.id
		translation_dir = BASE_MEDIA_ROOT / f"{user_id}" / "translations"
		translation_dir.mkdir(parents=True, exist_ok=True)
		srt_path = translation_dir / f"{media.id}_{language.code_iso_639_1}.srt"
		srt_path.write_text(srt_text, encoding="utf-8")

		translation.status = Translation.Status.COMPLETE
		translation.last_error = str(e)
		translation.save(update_fields=["status"])
		
		media.status = Media.Status.COMPLETE
		media.last_error = str(e)
		media.save(update_fields=["status"])

		return {"srt_path": str(srt_path)}
	except Exception as e:
		translation.status = Translation.Status.FAILED
		translation.last_error = str(e)
		translation.save(update_fields=["status", "last_error"])
		
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		raise
