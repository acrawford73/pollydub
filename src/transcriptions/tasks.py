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
from transcriptions.models import Transcription, TranscriptionSegment, TranscriptionWord

from transcriptions.utils import whisper_local, srt_tools
from files.utils.storage import materialize_file_field_to_local

logger = logging.getLogger('transcriptions')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)

# TODO: Determine number of retries and timeouts


### Key design rules (important)
# Do NOT reload models per file, load once per worker.
# Use process-based parallelism, not threads, Python GIL will limit you.
# Limit CPU/GPU contention, 1 to 2 workers per CPU/GPU is usually optimal.
# Make jobs idempotent, skip if .srt already exists.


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


def mark_transcription_failed(media, transcription, exc):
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
			transcription.save(update_fields=["status", "last_error", "updated_at"])
		except Exception:
			logger.exception("Failed to update transcription failure state: transcription=%s", transcription.id)


class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def transcribe_captions_task(self, media_id, user_id):
	"""
	Transcribe media in its original language.
	"""
	media = None
	transcription = None

	# 1. Load media
	try:
		media = Media.objects.select_related('owner', 'original_language').get(pk=media_id)
		user_id = media.owner.id
	except Media.DoesNotExist:
		logger.error("Media not found: media=%s, task=transcribe_captions_task, user=%s", media_id, user_id)
		return None

	logger.info("Starting transcription task: task=transcribe_captions_task, media=%s, user=%s", media.id, user_id)

	# Check if original_language is set
	if not media.original_language:
		error_msg = "Original language is not set for this media. Please set the original language before transcribing."
		logger.error("Transcription failed: media=%s, user=%s, error=%s", media_id, user_id, error_msg)
		media.status = Media.Status.FAILED
		media.last_error = error_msg
		media.save(update_fields=['status', 'last_error', 'updated_at'])
		raise ValueError(error_msg)

	# Idempotency guard - is this media transcription already done or in progress?
	# For this transcription task, idempotent means:
	# - The same media is never transcribed twice concurrently
	# - Retries do not duplicate segments
	# - A completed transcription is not reprocessed
	# - A failed transcription can be safely retried
	#existing = Transcription.objects.filter(media=media.id, original_language=media.original_language).only('id', 'status').first()
	existing = Transcription.objects.filter(media=media.id).only('id', 'status').first()
	if existing:
		# Allow for re-transcribing
		# if existing.status == Transcription.Status.COMPLETE:
		# 	logger.info("Skipping transcription, already complete: task=transcribe_captions_task, media=%s, transcription=%s, user=%s", media.id, existing.id, user_id)
		# 	return existing.id

		if existing.status == Transcription.Status.TRANSCRIBING:
			logger.warning("Transcription already in progress, skipping: transcription=%s, media=%s, user=%s", existing.id, media.id, user_id)
			return None

	# 2. Update Media state
	media.status = Media.Status.TRANSCRIBING
	media.save(update_fields=['status', 'updated_at'])

	# 3. Transcribe audio with performance timing
	try:
		started_at = timezone.now()

		audio_path, audio_cleanup = materialize_file_field_to_local(media.audio_file)
		try:
			segment_data = whisper_local.transcribe_to_srt(media.id, user_id, str(audio_path), media.original_language)
		finally:
			if audio_cleanup:
				audio_cleanup()

		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
	except Exception as e:
		error_msg = f"Error transcribing: task=transcribe_captions_task, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error_msg)
		mark_transcription_failed(media, transcription, e)
		raise RuntimeError(error_msg) from e

	# 4. Create or update transcription record
	try:
		with transaction.atomic():

			transcription = (
				Transcription.objects.select_for_update()
				.filter(media=media)
				.order_by("-updated_at")
				.first()
			)
			if transcription:
				transcription.owner = media.owner
				transcription.original_language = media.original_language
				transcription.started_at = started_at
				transcription.finished_at = finished_at
				transcription.runtime = runtime
				transcription.status = Transcription.Status.TRANSCRIBING
				transcription.last_error = None
				transcription.save(update_fields=[
					"original_language",
					"owner",
					"started_at",
					"finished_at",
					"runtime",
					"status",
					"last_error",
					"updated_at",
				])
			else:
				transcription = Transcription.objects.create(
					media=media,
					owner=media.owner,
					original_language=media.original_language,
					started_at=started_at,
					finished_at=finished_at,
					runtime=runtime,
					status=Transcription.Status.TRANSCRIBING,
				)

			Transcription.objects.filter(media=media).exclude(pk=transcription.pk).delete()

			# 5. Persist segments
			TranscriptionSegment.objects.filter(transcription=transcription).delete()

			TranscriptionSegment.objects.bulk_create(
				[
					TranscriptionSegment(
						transcription=transcription,
						idx=int(seg['idx']),
						start=round(float(seg['start']), 3),
						end=round(float(seg['end']), 3),
						text=seg['text'].strip(),
						#confidence=float(seg['confidence']),
					)
					for seg in segment_data
				]
			)

			# 6. Persist segment words (idx, start, end, text per word)
			segment_ids = list(
				TranscriptionSegment.objects.filter(transcription=transcription).order_by("idx").values_list("id", flat=True)
			)
			word_objs = []
			for seg_dict, segment_id in zip(segment_data, segment_ids):
				for w in seg_dict.get("words", []):
					start_ts = round(float(w["start"]), 3)
					end_ts = round(float(w["end"]), 3)
					if end_ts <= start_ts:
						continue
					word_objs.append(
						TranscriptionWord(
							segment_id=segment_id,
							idx=int(w["idx"]),
							start=start_ts,
							end=end_ts,
							text=(w["text"] or "")[:100],
						)
					)
			if word_objs:
				TranscriptionWord.objects.bulk_create(word_objs)

			# 7. Final media states
			transcription.status = Transcription.Status.COMPLETE
			transcription.save(update_fields=['status', 'updated_at'])
			logger.debug("Transcription status updated: status=%s, task=transcribe_captions_task, transcription=%s, media=%s, user=%s", transcription.status, transcription.id, media.id, user_id)
			
			media.status = Media.Status.READY
			media.save(update_fields=['status', 'updated_at'])
			logger.debug("Media status updated: status=%s, task=transcribe_captions_task, media=%s, user=%s", media.status, media.id, user_id)

		logger.info("Transcription completed successfully: runtime=%ss, task=transcribe_captions_task, media=%s, transcription=%s, user=%s", runtime, media.id, transcription.id, user_id)
		return transcription.id

	except Exception as exc:
		logger.error("Transcription failed: media=%s, user=%s, error=%s", media_id, user_id, exc, exc_info=True)
		if transcription is None and media is not None:
			transcription = Transcription.objects.filter(media=media).order_by("-updated_at").first()
		mark_transcription_failed(media, transcription, exc)
		raise
