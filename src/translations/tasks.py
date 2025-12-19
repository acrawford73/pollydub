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


class BaseTaskWithRetry(Task):
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def translate_captions_task(self, media_id, target_language):
	try:
		media = Media.objects.get(pk=media_id)
		user_id = media.owner.id
		original_language = media.original_language
		logger.debug(f"Media found: media={media_id}, original_language={original_language}, task=translate_captions_task, user={user_id}")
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
	
	media.status = Media.Status.TRANSLATING
	media.save(update_fields=["status"])
	logger.debug(f"Media status updated: status={media.status}, task=translate_captions_task, media={media_id}, user={user_id}")
	
	try:
		started_at = timezone.now()

		# Translate Audio and generate Captions
		# Returns list of dictionaries with 'index', 'start', 'end', 'text' keys
		translated_srt = whisper_local.translate_to_srt(media_id, user_id, media.audio_file.path, target_language)
		
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		logger.debug(f"Translated SRT captions: media={media_id}, target_language={target_language}, original_language={original_language}, task=translate_captions_task, user={user_id}")
	except Exception as e:
		logger.error(f"Error translating SRT captions: media={media_id}, target_language={target_language}, original_language={original_language}, task=translate_captions_task, user={user_id}, error='{e}'")
		raise ValueError("Error translating SRT captions")
	
	try:
		translation, created = Translation.objects.update_or_create(
			media=media,
			target_language=media.target_language,
			defaults={
				'owner': media.owner,
				'started_at': started_at,
				'finished_at': finished_at,
				'runtime': runtime,
				'status': Translation.Status.COMPLETE,
			}
		)
	except Exception as e:
		translation.status = Translation.Status.FAILED
		translation.last_error = str(e)
		v.save(update_fields=['status', 'last_error'])
		logger.error(f"Error updating or creating translation: task=translate_captions_task, language={media.target_language}, media={media_id}, user={user_id}, error='{e}'")
		raise ValueError("Error updating or creating translation")
		
		try:
			Segment.objects.bulk_create([
				Segment(
					translation=translation,
					idx=int(seg['idx']),
					start=round(float(seg['start']), 3),
					end=round(float(seg['end']), 3),
					text=seg['text'].strip(),
					confidence=float(seg['confidence']),
				)
				for seg in segment_data
			])
		except Exception as e:
			translation.status = Translation.Status.FAILED
			translation.last_error = str(e)
			translation.save(update_fields=['status', 'last_error'])
			logger.error(f"Error creating segments: task=transcribe_captions_task, translation={translation.id}, language={media.original_language}, media={media_id}, user={user_id}, error='{e}'")
			raise ValueError("Error creating segments")

		logger.debug(f"Transcribed segments={len(segment_data)}, task=transcribe_captions_task, translation={translation.id}, media={media_id}, user={user_id}")

		#translation_status_update_cache(media_id, Translation.Status.COMPLETE, 100, user_id)

		media.status = Media.Status.READY
		media.save(update_fields=['status'])
		logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, translation={translation.id}, media={media_id}, user={user_id}")

		logger.debug(f"Translation completed successfully: runtime={runtime}s, media={media_id}, translation={translation.id}, task=transcribe_captions_task, language={media.original_language}, user={user_id}")

	except Exception as e:
		logger.error(f"Error transcribing media: media={media_id}, task=transcribe_captions_task, language={media.original_language}, user={user_id}, error='{e}'")

		#translation_status_update_cache(media_id, Translation.Status.FAILED, 0, user_id)

		# Update Media status
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, language={media.original_language}, media={media_id}, user={user_id}")
		raise ValueError("Error transcribing media")
