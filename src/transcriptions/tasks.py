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
from django.core.cache import caches

from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription, Segment

from transcriptions.utils import whisper_local, srt_tools

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)

# TODO: Determine number of retries and timeouts


# def transcription_status_update_cache(media_id, status, progress, user_id):
# 	try:
# 		transcribe_cache = caches['transcribe_status']
# 		cache_key = f"transcribe_status:{media_id}:{user_id}"
# 		transcribe_cache.set(cache_key, {"status": status}, timeout=60)
# 		logger.debug(f"Transcription status cache updated: status={status}, media={media_id}, user={user_id}")
# 		return True
# 	except Exception as e:
# 		logger.exception(f"Error updating transcription status cache: media={media_id}, user={user_id}, error='{e}'")
# 		return False


class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def transcribe_detect_language_task(self, media_id):
	""" Detect the original language of the media """
	logger.debug(f"Starting task: task=transcribe_detect_language_task, media={media_id}")
	media = Media.objects.get(pk=media_id)
	user_id = media.owner.id
	audio_duration = media.metadata['duration']
	try:
		language = whisper_local.detect_language(media_id, user_id, media.audio_file.path, audio_duration)
		media.original_language = language
		media.save(update_fields=["original_language"])
		logger.debug(f"Original language updated: language={language}, task=transcribe_detect_language_task, media={media_id}, user={user_id}")
		return language
	except Exception as e:
		logger.error(f"Error detecting original language: task=transcribe_detect_language_task, media={media_id}, user={user_id}, error='{e}'")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		raise


@shared_task(bind=True, base=BaseTaskWithRetry)
def transcribe_captions_task(self, media_id, user_id):
	""" Transcribe the audio to captions from the original language """
	try:
		media = Media.objects.get(pk=media_id)
		user_id = media.owner.id
	except Media.DoesNotExist:
		logger.error(f"Media not found: media={media_id}, task=transcribe_captions_task, user={user_id}")
		raise ValueError("Media not found in database")
	
	logger.debug(f"Starting transcription: task=transcribe_captions_task, media={media_id}, user={user_id}")
	
	#transcription_status_update_cache(media_id, Transcription.Status.TRANSCRIBING, 0, user_id)

	media.status = Media.Status.TRANSCRIBING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, media={media_id}, user={user_id}")

	try:
		started_at = timezone.now()

		# Transcribe Audio and generate Captions
		# Returns list of dictionaries with 'index', 'start', 'end', 'text' keys
		segment_data = whisper_local.transcribe_to_srt(media.id, user_id, media.media_file.path, media.original_language)
		#
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

		# update_or_create: lookup fields are direct kwargs, update/create fields go in defaults
		# This ensures JSONField segments is properly saved in a single database write
		try:
			transcription, created = Transcription.objects.update_or_create(
				media=media,
				original_language=media.original_language,
				defaults={
					'owner': media.owner,
					'started_at': started_at,
					'finished_at': finished_at,
					'runtime': runtime,
					'status': Transcription.Status.COMPLETE,
				}
			)
		except Exception as e:
			transcription.status = Transcription.Status.FAILED
			transcription.last_error = str(e)
			transcription.save(update_fields=['status', 'last_error'])
			logger.error(f"Error updating or creating transcription: task=transcribe_captions_task, language={media.original_language}, media={media_id}, user={user_id}, error='{e}'")
			raise ValueError("Error updating or creating transcription")

		try:
			Segment.objects.bulk_create([
				Segment(
					transcription=transcription,
					idx=int(seg['idx']),
					start=round(float(seg['start']), 3),
					end=round(float(seg['end']), 3),
					text=seg['text'].strip(),
					confidence=float(seg['confidence']),
				)
				for seg in segment_data
			])
		except Exception as e:
			transcription.status = Transcription.Status.FAILED
			transcription.last_error = str(e)
			transcription.save(update_fields=['status', 'last_error'])
			logger.error(f"Error creating segments: task=transcribe_captions_task, transcription={transcription.id}, language={media.original_language}, media={media_id}, user={user_id}, error='{e}'")
			raise ValueError("Error creating segments")

		logger.debug(f"Transcribed segments={len(segment_data)}, task=transcribe_captions_task, transcription={transcription.id}, media={media_id}, user={user_id}")

		#transcription_status_update_cache(media_id, Transcription.Status.COMPLETE, 100, user_id)

		media.status = Media.Status.READY
		media.save(update_fields=['status'])
		logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, transcription={transcription.id}, media={media_id}, user={user_id}")

		logger.debug(f"Transcription completed successfully: runtime={runtime}s, media={media_id}, transcription={transcription.id}, task=transcribe_captions_task, language={media.original_language}, user={user_id}")

	except Exception as e:
		logger.error(f"Error transcribing media: media={media_id}, task=transcribe_captions_task, language={media.original_language}, user={user_id}, error='{e}'")

		#transcription_status_update_cache(media_id, Transcription.Status.FAILED, 0, user_id)

		# Update Media status
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, language={media.original_language}, media={media_id}, user={user_id}")
		raise ValueError("Error transcribing media")
