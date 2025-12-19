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


def _mark_transcription_failed(media, transcription, exc):
	error_msg = str(exc)

	if media:
		try:
			media.status = Media.Status.FAILED
			media.last_error = error_msg
			media.save(update_fields=["status", "last_error"])
		except Exception:
			logger.exception("Failed to update media failure state: media=%s", media.id)

	if transcription:
		try:
			transcription.status = Transcription.Status.FAILED
			transcription.last_error = error_msg
			transcription.save(update_fields=["status", "last_error"])
		except Exception:
			logger.exception("Failed to update transcription failure state: transcription=%s", transcription.id)


class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def transcribe_captions_task(self, media_id, user_id):
	logger.debug("Starting transcription task: task=transcribe_captions_task, media=%s, user=%s", media_id, user_id,)

	media = None
	transcription = None

	# 1. Load media
	try:
		media = Media.objects.select_related("owner").get(pk=media_id)
		user_id = media.owner_id
	except Media.DoesNotExist:
		logger.error("Media not found: media=%s, task=transcribe_captions_task, user=%s", media_id, user_id,)
		return None

	# Idempotency guard - is this media transcription already done or in progress?
	# For this transcription task, idempotent means:
	# - The same media is never transcribed twice concurrently
	# - Retries do not duplicate segments
	# - A completed transcription is not reprocessed
	# - A failed transcription can be safely retried

	existing = (Transcription.objects.filter(media=media, original_language=media.original_language).only("id", "status").first())
	if existing:
		if existing.status == Transcription.Status.COMPLETE:
			logger.info("Skipping transcription, already complete: media=%s, transcription=%s", media.id, existing.id)
			return existing.id

		if existing.status == Transcription.Status.TRANSCRIBING:
			logger.warning("Skipping transcription, already in progress: media=%s, transcription=%s", media.id, existing.id)
			return None

	try:
		# 2. Update Media state
		media.status = Media.Status.TRANSCRIBING
		media.save(update_fields=["status"])

		# 3. Transcribe audio
		started_at = timezone.now()

		segment_data = whisper_local.transcribe_to_srt(media.id, user_id, media.audio_file.path, media.original_language)

		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

		with transaction.atomic():
			
			# 4. Create or update transcription
			transcription, _ = Transcription.objects.select_for_update().update_or_create(
				media=media,
				original_language=media.original_language,
				defaults={
					"owner": media.owner,
					"started_at": started_at,
					"finished_at": finished_at,
					"runtime": runtime,
					"status": Transcription.Status.TRANSCRIBING,
				},
			)

			# 5. Persist segments
			Segment.objects.filter(transcription=transcription).delete()
			Segment.objects.bulk_create(
				[
					Segment(
						transcription=transcription,
						idx=int(seg["idx"]),
						start=round(float(seg["start"]), 3),
						end=round(float(seg["end"]), 3),
						text=seg["text"].strip(),
						confidence=float(seg["confidence"]),
					)
					for seg in segment_data
				]
			)

			# 6. Final media states
			transcription.status = Transcription.Status.COMPLETE
			transcription.save(update_fields=["status"])

			media.status = Media.Status.READY
			media.save(update_fields=["status"])

		logger.info("Transcription completed: media=%s, transcription=%s, runtime=%ss, user=%s", media.id, transcription.id, runtime, user_id)
		return transcription.id

	except Exception as exc:
		logger.error("Transcription failed: media=%s, user=%s, error=%s", media_id, user_id, exc, exc_info=True)
		_mark_transcription_failed(media, transcription, exc)
		raise



# @shared_task(bind=True, base=BaseTaskWithRetry)
# def transcribe_captions_task(self, media_id, user_id):
# 	""" Transcribe the audio to captions from the original language """
# 	try:
# 		media = Media.objects.get(pk=media_id)
# 		user_id = media.owner.id
# 	except Media.DoesNotExist:
# 		logger.error(f"Media not found: media={media_id}, task=transcribe_captions_task, user={user_id}")
# 		raise ValueError("Media not found.")
	
# 	logger.debug(f"Starting transcription: task=transcribe_captions_task, media={media_id}, user={user_id}")
	
# 	#transcription_status_update_cache(media_id, Transcription.Status.TRANSCRIBING, 0, user_id)

# 	try:
# 		media.status = Media.Status.TRANSCRIBING
# 		media.save(update_fields=['status'])
# 		logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, media={media_id}, user={user_id}")

# 		started_at = timezone.now()

# 		# Transcribe Audio and generate Captions
# 		# Returns list of dictionaries with 'index', 'start', 'end', 'text' keys
# 		segment_data = whisper_local.transcribe_to_srt(media.id, user_id, media.media_file.path, media.original_language)

# 		finished_at = timezone.now()
# 		runtime = round((finished_at - started_at).total_seconds(), 3)
# 		logger.debug(f"Transcribed SRT captions: media={media_id}, original_language={media.original_language}, task=transcribe_captions_task, user={user_id}")

# 		# update_or_create: lookup fields are direct kwargs, update/create fields go in defaults
# 		# This ensures JSONField segments are properly saved in a single database write
# 		transcription, created = Transcription.objects.update_or_create(
# 			media=media,
# 			original_language=media.original_language,
# 			defaults={
# 				'owner': media.owner,
# 				'started_at': started_at,
# 				'finished_at': finished_at,
# 				'runtime': runtime,
# 				'status': Transcription.Status.COMPLETE,
# 			}
# 		)

# 		# Now save all the segments for the new Transcription
# 		Segment.objects.bulk_create([
# 			Segment(
# 				transcription=transcription,
# 				idx=int(seg['idx']),
# 				start=round(float(seg['start']), 3),
# 				end=round(float(seg['end']), 3),
# 				text=seg['text'].strip(),
# 				confidence=float(seg['confidence']),
# 			)
# 			for seg in segment_data
# 		])

# 		logger.debug(f"Transcribed segments={len(segment_data)}, task=transcribe_captions_task, transcription={transcription.id}, media={media_id}, user={user_id}")

# 		#transcription_status_update_cache(media_id, Transcription.Status.COMPLETE, 100, user_id)

# 		media.status = Media.Status.READY
# 		media.save(update_fields=['status'])
# 		logger.debug(f"Media status updated: status={media.status}, task=transcribe_captions_task, transcription={transcription.id}, media={media_id}, user={user_id}")

# 		logger.info(f"Transcription completed successfully: runtime={runtime}s, media={media_id}, transcription={transcription.id}, task=transcribe_captions_task, language={media.original_language}, user={user_id}")

# 	except Exception as e:
# 		logger.error(f"Error transcribing media: media={media_id}, task=transcribe_captions_task, user={user_id}, error='{e}'", exc_info=True)

# 		#transcription_status_update_cache(media_id, Transcription.Status.FAILED, 0, user_id)

# 		# Update Media status
# 		try:
# 			media.status = Media.Status.FAILED
# 			media.last_error = str(e)
# 			media.save(update_fields=['status', 'last_error'])
# 			logger.info(f"Media status updated: status={media.status}, task=transcribe_captions_task, media={media_id}, user={user_id}")
# 		except Exception as save_error:
# 			logger.error(f"Error updating media status after transcription failure: media={media_id}, user={user_id}, error='{save_error}'", exc_info=True)

# 		# Update transcription status if it was created
# 		try:
# 			if 'transcription' in locals() and transcription:
# 				transcription.status = Transcription.Status.FAILED
# 				transcription.last_error = str(e)
# 				transcription.save(update_fields=['status', 'last_error'])
# 				logger.debug(f"Transcription status updated: status={transcription.status}, task=transcribe_captions_task, transcription={transcription.id}, media={media_id}, user={user_id}")
# 		except Exception as transcription_error:
# 			logger.error(f"Error updating transcription status after failure: media={media_id}, user={user_id}, error='{transcription_error}'", exc_info=True)

# 		raise ValueError(f"Error transcribing media: media={media_id}, user={user_id}, error='{e}'")

# 	return transcription.id if created else None