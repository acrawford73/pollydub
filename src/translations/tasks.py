import os
import uuid
import logging

from celery import shared_task, chain, group, Task
from django.conf import settings
from django.utils import timezone
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files import File
from django.db import transaction
from django.utils import timezone

from languages.models import Language
from files.models import Media
from transcriptions.models import Transcription
from translations.models import Translation, TranslationSegment, TranslationWord, TranslationSentence, TranslationMap

from transcriptions.utils import srt_tools
from translations.utils import whisper_local, translate_local
from translations.utils.redistribute import redistribute_text
from translations.utils.argos_local import ArgosTranslator, ArgosTranslatorText

logger = logging.getLogger('translations')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



def mark_translation_failed(media, translation, exc):
	error_msg = str(exc)

	if media:
		try:
			media.status = Media.Status.FAILED
			media.last_error = error_msg
			media.save(update_fields=["status", "last_error"])
		except Exception:
			logger.exception("Failed to update media failure state: task=translate_captions_task, media=%s", media.id)

	if translation:
		try:
			translation.status = Translation.Status.FAILED
			translation.last_error = error_msg
			translation.save(update_fields=["status", "last_error"])
		except Exception:
			logger.exception("Failed to update translation failure state: task=translate_captions_task, translation=%s", translation.id)


class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def translate_captions_task(self, media_id, user_id, target_language, target_language_code):
	"""
	FOREIGN --> ENGLISH
	Translates from the original language, Foreign to English.
	"""
	media = None
	translation = None

	# 1. Load media
	try:
		media = Media.objects.select_related('owner', 'original_language').get(pk=media_id)
		media_id = media.id
		user_id = media.owner.id
	except Media.DoesNotExist:
		logger.error("Media not found: media=%s, task=translate_captions_task, user=%s", media_id, user_id)
		return None

	logger.info("Starting translation task: task=translate_captions_task, from_language=%s, to_language=%s, media=%s, user=%s", media.original_language.language_code.upper(), target_language_code.upper(), media_id, user_id)

	# Normalize target_language to Language instance (it may be passed as an ID)
	if isinstance(target_language, (int, str)):
		try:
			target_language = Language.objects.get(pk=target_language, enabled=True)
		except Language.DoesNotExist:
			logger.error("Target language not found: target_language=%s, task=translate_captions_task, media=%s, user=%s", target_language.language_code, media_id, user_id)
			return None

	# Idempotency guard - is this media translation already done or in progress?
	# For this translation task, idempotent means:
	# - The same media is never transcribed twice concurrently
	# - Retries do not duplicate segments
	# - A completed translation is not reprocessed
	# - A failed translation can be safely retried

	existing = Translation.objects.filter(media=media, target_language=target_language).only('id', 'status').first()
	if existing:
		if existing.status == Translation.Status.COMPLETE:
			logger.warning("Re-translating translation: task=translate_captions_task_foreign, media=%s, translation=%s, user=%s", media_id, existing.id, user_id)
		if existing.status == Translation.Status.TRANSLATING:
			logger.warning("Skipping translation, already in progress: task=translate_captions_task, media=%s, translation=%s, user=%s", media.id, existing.id, user_id)
			return None

	# Get the foreign_to_en field from Language model for this target language
	foreign_to_en = target_language.foreign_to_en
	if not foreign_to_en:
		logger.error("Target language does not support Foreign to English translation: target_language=%s, task=translate_captions_task, media=%s, user=%s", target_language.language_code, media_id, user_id)
		raise ValueError(f"Target language does not support Foreign to English translation: target_language={target_language.language_code}, media={media_id}, user={user_id}")

	# Get the translation model for this language pair
	translation_map = TranslationMap.objects.get(language_from=media.original_language, language_to=target_language)

	if not translation_map:
		logger.error("Translation map not found: language_from=%s, language_to=%s, task=translate_captions_task, media=%s, user=%s", media.original_language.language_code, target_language.language_code, media_id, user_id)
		raise ValueError(f"Translation map not found: language_from={media.original_language.language_code}, language_to={target_language.language_code}, media={media_id}, user={user_id}")

	translation_model = translation_map.translation_model
	if not translation_model:
		logger.error("Target language does not support translation: target_language=%s, task=translate_captions_task_foreign, media=%s, user=%s", target_language.language_code, media_id, user_id)
		raise ValueError(f"Target language does not support translation: target_language={target_language.language_code}, media={media_id}, user={user_id}")

	media.status = Media.Status.TRANSLATING
	media.save(update_fields=["status"])

	started_at = timezone.now()

	# Translate depending on the translation model selected in the TranslationMap
	# 3a. Translate from audio with Whisper model
	if translation_model == TranslationMap.TranslationModel.WHISPER_MODEL:
		logger.info("Translating from audio with Whisper: task=translate_captions_task, original_language=%s, target_language=%s, media=%s, user=%s", media.original_language.language_code, target_language.language_code, media_id, user_id)
		segment_data = whisper_local.translate_to_srt(media_id, user_id, media.audio_file.path, target_language)
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

	# 3b. Translate from audio with Argos model
	elif translation_model == TranslationMap.TranslationModel.ARGOS_MODEL:
		logger.info("Translating from transcription with Argos: task=translate_captions_task, original_language=%s, target_language=%s, media=%s, user=%s", media.original_language.language_code, target_language.language_code, media_id, user_id)
		translator = ArgosTranslator()

		# Get the transcription segments for this translation
		try:
			transcription = Transcription.objects.select_related('media', 'owner', 'original_language').get(media=media_id)
		except Transcription.DoesNotExist:
			logger.error("Transcription not found: media=%s, task=translate_captions_task, user=%s", media_id, user_id)
			raise ValueError(f"Transcription not found: media={media_id}, user={user_id}")

		# Group segments into full sentences (dicts: "text", "segments")
		segments = list(transcription.transcription_segments.all())
		sentence_groups = translate_local.group_segments_into_sentences(segments)
		translated_rows = []

		# Translate the segments
		for group in sentence_groups:
			translated_text = translator.translate(media_id, user_id, group["text"], transcription.original_language, target_language)
			if translated_text is None:
				logger.warning("Argos returned no translation for sentence group: target_language=%s, media=%s, user=%s", target_language.language_code, media_id,	user_id)
				translated_text = ""

			split_texts = redistribute_text(translated_text, group["segments"])

			for segment, piece in zip(group["segments"], split_texts):
				translated_rows.append(
					{
						"idx": segment.idx,
						"start": segment.start,
						"end": segment.end,
						"text": (piece or "").strip(),
					}
				)
		
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		segment_data = translated_rows
		translated_rows = None
	else:
		raise ValueError(f"Invalid translation model: translation_model={translation_model}, media={media_id}, user={user_id}")

	if not segment_data or not any((row.get("text") or "").strip() for row in segment_data):
		raise ValueError(f"Translation produced no text content: target_language={target_language.language_code}, media={media_id}, user={user_id}")

	# 4. Create or update translation
	try:
		with transaction.atomic():
			translation, _ = Translation.objects.select_for_update().update_or_create(
				media=media,
				target_language=target_language,
				defaults={
					"owner": media.owner,
					"started_at": started_at,
					"finished_at": finished_at,
					"runtime": runtime,
					"status": Translation.Status.TRANSLATING,
				},
			)
			
			# 5. Persist segments
			TranslationSegment.objects.filter(translation=translation).delete()

			TranslationSegment.objects.bulk_create(
				[
					TranslationSegment(
						translation=translation,
						idx=int(seg["idx"]),
						start=round(float(seg["start"]), 3),
						end=round(float(seg["end"]), 3),
						text=seg["text"],
						# confidence=float(seg["confidence"]),
					)
					for seg in segment_data
				]
			)

			# 6. Persist segment words (idx, start, end, text per word)
			# (WHISPER ONLY)
			if translation_model == TranslationMap.TranslationModel.WHISPER_MODEL:
				segment_ids = list(TranslationSegment.objects.filter(translation=translation).order_by("idx").values_list("id", flat=True))
				word_objs = []
				for seg_dict, segment_id in zip(segment_data, segment_ids):
					for w in seg_dict.get("words", []):
						start_ts = round(float(w["start"]), 3)
						end_ts = round(float(w["end"]), 3)
						if end_ts <= start_ts:
							continue
						word_objs.append(
							TranslationWord(
								segment_id=segment_id,
								idx=int(w["idx"]),
								start=start_ts,
								end=end_ts,
								text=(w["text"] or "")[:100],
							)
						)
				if word_objs:
					TranslationWord.objects.bulk_create(word_objs)
			
			# 7. Final media states
			translation.status = Translation.Status.COMPLETE
			translation.save(update_fields=["status"])
			logger.debug("Translation status updated: status=%s, task=translate_captions_task, translation=%s, media=%s, user=%s", translation.status, translation.id, media.id, user_id)
			
			media.status = Media.Status.READY
			media.save(update_fields=["status"])
			logger.debug("Media status updated: status=%s, task=translate_captions_task, media=%s, user=%s", media.status, media.id, user_id)

		logger.info("Translation completed successfully: runtime=%ss, task=translate_captions_task, media=%s, translation=%s, runtime=%ss, user=%s", runtime, media.id, translation.id, runtime, user_id)
		return translation.id

	except Exception as exc:
		logger.error("Translation failed: task=translate_captions_task, media=%s, user=%s, error=%s", media_id, user_id, exc, exc_info=True)
		mark_translation_failed(media, translation, exc)
		raise


# ------------------------------------------------------------


@shared_task(bind=True, base=BaseTaskWithRetry)
def translate_captions_task_foreign(self, media_id, user_id, target_language, target_language_code):
	""" 
	ENGLISH --> FOREIGN
	Translate Captions Task for English to Foreign Languages only.
	Can use alternative translation models.
	"""
	media = None
	translation = None
	
	# 1. Load media
	try:
		media = Media.objects.select_related('owner', 'original_language').get(pk=media_id)
		media_id = media.id
		user_id = media.owner.id
	except Media.DoesNotExist:
		logger.error("Media not found: media=%s, task=translate_captions_task, user=%s", media_id, user_id)
		return None
	
	logger.info("Starting translation task: task=translate_captions_task_foreign, from_language=%s, to_language=%s, media=%s, user=%s", media.original_language.language_code.upper(), target_language_code.upper(), media_id, user_id)

	if isinstance(target_language, (int, str)):
		try:
			target_language = Language.objects.get(pk=target_language, enabled=True)
		except Language.DoesNotExist:
			logger.error("Target language not found: target_language=%s, task=translate_captions_task_foreign, media=%s, user=%s", target_language.language_code, media_id, user_id)
			return None

	# Does this transcription already exist for this media and target language?
	existing = Translation.objects.filter(media=media_id, target_language=target_language).only('id', 'status').first()
	if existing:
		if existing.status == Translation.Status.COMPLETE:
			logger.warning("Re-translating translation: task=translate_captions_task_foreign, media=%s, translation=%s, user=%s", media_id, existing.id, user_id)
		if existing.status == Translation.Status.TRANSLATING:
			logger.warning("Skipping translation, already in progress: task=translate_captions_task_foreign, media=%s, translation=%s, user=%s", media_id, existing.id, user_id)
			return None

	# Get the en_to_foreign field from Language model for this target language
	en_to_foreign = target_language.en_to_foreign
	if not en_to_foreign:
		logger.error("Target language does not support English to Foreign translation: target_language=%s, task=translate_captions_task_foreign, media=%s, user=%s", target_language.language_code, media_id, user_id)
		raise ValueError(f"Target language does not support English to Foreign translation: target_language={target_language.language_code}, media={media_id}, user={user_id}")

	# Get the translation model for this language pair
	translation_map = TranslationMap.objects.get(language_from=media.original_language, language_to=target_language)
	translation_model = translation_map.translation_model
	if not translation_model:
		logger.error("Target language does not support translation: target_language=%s, task=translate_captions_task_foreign, media=%s, user=%s", target_language.language_code, media_id, user_id)
		raise ValueError(f"Target language does not support translation: target_language={target_language.language_code}, media={media_id}, user={user_id}")
	
	if translation_model == TranslationMap.TranslationModel.ARGOS_MODEL:
		logger.info("Translating from transcription with Argos: task=translate_captions_task_foreign, original_language=%s, target_language=%s, media=%s, user=%s", media.original_language.language_code, target_language.language_code, media_id, user_id)
		translator = ArgosTranslator()
	# Alternate translation model example (TBD)
	# elif translation_model == TranslationMap.TranslationModel.WHISPER_MODEL:
	# 	translator = WhisperTranslator()
	else:
		logger.error("Invalid translation model: translation_model=%s, task=translate_captions_task_foreign, media=%s, user=%s", translation_model, media_id, user_id)
		raise ValueError(f"Invalid translation model: translation_model={translation_model}, media={media_id}, user={user_id}")

	# Get the transcription segments for this
	try:
		transcription = Transcription.objects.select_related('media', 'owner', 'original_language').get(media=media_id)
	except Transcription.DoesNotExist:
		logger.error("Transcription not found: media=%s, task=translate_captions_task_foreign, user=%s", media_id, user_id)
		return None

	# We're good to go... Let's translate!

	# Update Media state
	media.status = Media.Status.TRANSLATING
	media.save(update_fields=["status"])

	# Group segments into full sentences (dicts: "text", "segments")
	segments = list(transcription.transcription_segments.all())
	sentence_groups = translate_local.group_segments_into_sentences(segments)
	translated_rows = []

	# Translate the segments
	started_at = timezone.now()

	for group in sentence_groups:
		translated_text = translator.translate(media_id, user_id, group["text"], transcription.original_language, target_language)
		if translated_text is None:
			logger.warning("Argos returned no translation for sentence group: target_language=%s, media=%s, user=%s", target_language.language_code, media_id, user_id)
			translated_text = ""

		split_texts = redistribute_text(translated_text, group["segments"])

		for segment, piece in zip(group["segments"], split_texts):
			translated_rows.append(
				{
					"idx": segment.idx,
					"start": segment.start,
					"end": segment.end,
					"text": (piece or "").strip(),
				}
			)

	finished_at = timezone.now()
	runtime = round((finished_at - started_at).total_seconds(), 3)

	if not translated_rows or not any((row.get("text") or "").strip() for row in translated_rows):
		raise ValueError(f"Translation produced no text content: target_language={target_language.language_code}, media={media_id}, user={user_id}")

	# Create or update translation
	try:
		with transaction.atomic():
			translation, _ = Translation.objects.select_for_update().update_or_create(
				media=media,
				target_language=target_language,
				defaults={
					"owner": transcription.owner,
					"started_at": started_at,
					"finished_at": finished_at,
					"runtime": runtime,
					"status": Translation.Status.TRANSLATING,
				},
			)

			# Persist segments
			TranslationSegment.objects.filter(translation=translation).delete()

			TranslationSegment.objects.bulk_create(
				[
					TranslationSegment(
						translation=translation,
						idx=int(row["idx"]),
						start=round(float(row["start"]), 3),
						end=round(float(row["end"]), 3),
						text=row["text"],
					)
					for row in translated_rows
				]
			)

			# For English to Foreign translation with Argos, words with timings are not available.

			# Final media states
			translation.status = Translation.Status.COMPLETE
			translation.save(update_fields=['status'])
			logger.debug("Translation status updated: status=%s, task=translate_captions_task_foreign, translation=%s, media=%s, user=%s", translation.status, translation.id, media.id, user_id)

			media.status = Media.Status.READY
			media.save(update_fields=['status'])
			logger.debug("Media status updated: status=%s, task=translate_captions_task_foreign, media=%s, user=%s", media.status, media.id, user_id)

		logger.info("Translation completed successfully: runtime=%ss, task=translate_captions_task_foreign, media=%s, translation=%s, runtime=%ss, user=%s", runtime, media.id, translation.id, runtime, user_id)
		return translation.id

	except Exception as exc:
		logger.error("Translation failed: task=translate_captions_task_foreign, media=%s, user=%s, error=%s", media_id, user_id, exc, exc_info=True)
		mark_translation_failed(media, translation, exc)
		raise


@shared_task(bind=True, base=BaseTaskWithRetry)
def translate_text_task(self, user_id, text, original_language, target_language):
	""" 
	Translate text from one language to another through the UI form.
	Input languages are language IDs from the form view.
	Language objects are retrieved from the database to provide to the translator class.
	"""
	try:
		language_from = Language.objects.get(id=original_language)
	except Language.DoesNotExist:
		logger.error(f"Language not found: task=translate_text_task, original_language={original_language.language_code}, user={user_id}")
		raise ValueError(f"Language not found: task=translate_text_task, original_language={original_language.language_code}, user={user_id}")

	try:
		language_to = Language.objects.get(id=target_language)
	except Language.DoesNotExist:
		logger.error(f"Language not found: task=translate_text_task, target_language={target_language.language_code}, user={user_id}")
		raise ValueError(f"Language not found: task=translate_text_task, target_language={target_language.language_code}, user={user_id}")

	logger.info(f"Translation task started: task=translate_text_task, original_language={language_from.language_code}, target_language={language_to.language_code}, user={user_id}")
	logger.debug(f"Translation task started: task=translate_text_task, text={text}, original_language={language_from.language_code}, target_language={language_to.language_code}, user={user_id}")

	translator = ArgosTranslatorText()
	translated_text = translator.translate(user_id, text, language_from, language_to)
	
	# if translated_text is None or translated_text == "":
	# 	logger.error(f"Translation task failed: task=translate_text_task, original_language={language_from.language_code}, target_language={language_to.language_code}, user={user_id}")
	# 	logger.debug(f"Translation task failed: task=translate_text_task, text={text}, original_language={language_from.language_code}, target_language={language_to.language_code}, user={user_id}")
	# 	raise ValueError(f"Translation task failed: task=translate_text_task, original_language={language_from.language_code}, target_language={language_to.language_code}, user={user_id}")
	
	logger.info(f"Translation task completed successfully: task=translate_text_task, original_language={language_from.language_code}, target_language={language_to.language_code}, user={user_id}")
	return translated_text
