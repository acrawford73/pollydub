import os
import uuid
import datetime
import logging
import tempfile

from celery import shared_task, chain, group, Task
from django.conf import settings
from pathlib import Path

from django.utils import timezone
from django.core.files.base import ContentFile
from django.core.files import File
from django.db import transaction

from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment
from dubs.models import Dub, Voice

from encodes.utils import ffmpeg
from files.utils.ffmpeg import run_cmd
from encodes.utils.ffmpeg import get_video_metadata
from encodes.utils.kokoro import generate_dub


logger = logging.getLogger('dubs')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



def cleanup_dub_temp_files(path, media_id, user_id, context="cleanup"):
	"""Try to delete an dub file on disk; log warning on failure."""
	try:
		p = Path(path)
		if p.exists():
			p.unlink(missing_ok=True)
			logger.info(f"Deleted dub temp files during {context}: path={p}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete dub temp files during {context}: path={path}, media={media_id}, user={user_id}, error='{e}'")


# All tasks use these retry parameters
class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def dub_task(self, media_id, user_id, target_language_id, target_language_code, stt_type, voice_name_kokoro):
	""" Dub the media based on the selected target language. """

	# Check that the media exists first
	try:
		media = Media.objects.get(pk=media_id)
		# for logs
		media_id = media.id
		user_id = media.owner.id
	except Media.DoesNotExist:
		logger.error(f"Media not found: media={media_id}, task=dub_task")
		raise RuntimeError(f"Media not found: media={media_id}, task=dub_task")

	# Ignore if already running a dub on this media
	dub = Dub.objects.filter(media=media.id, target_language=target_language_id).only('id', 'status').first()
	if dub:
		if dub.status != Dub.Status.COMPLETE and media.status == Media.Status.DUBBING:
			logger.warning(f"Dub already in progress or complete, skipping request: status={dub.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
			raise RuntimeError(f"Dub already in progress or complete, skipping request: status={dub.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")

	logger.info(f"Starting dub task: task=dub_task, target_language={target_language_code}, media={media.id}, user={user_id}")

	# Generate the dub audio file
	try:
		started_at = timezone.now()

		dub_path = generate_dub_audio(media.id, user_id, temp_dub_path, target_language_id, target_language_code)
		
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		logger.info(f"Successfully generated dub audio: runtime={runtime}s, task=dub_task, target_language={target_language_code}, media={media.id}, user={user_id}")
	except Exception as e:
		logger.exception(f"Error generating dub audio: dub={dub_id}, task=dub_task, media={media_id}, user={user_id}, target_language={target_language_code}, error='{e}'")
		raise RuntimeError(f"Error generating dub audio: dub={dub_id}, task=dub_task, media={media_id}, user={user_id}, target_language={target_language_code}, error='{e}'") from e

	# Save the dub audio file to database
	# Gets a new filename: *_aaaaaaa.mp3
	try:
		with open(dub_path, 'rb') as f:
			media.dub_file.save(dub_file, ContentFile(f.read()), save=False)
			media.save(update_fields=['dub_file'])
		logger.debug(f"Dub audio file saved to database: path={dub_path}, language={target_language_code}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.exception(f"Error saving dub audio file to database: dub={dub_id}, task=dub_task, media={media_id}, user={user_id}, target_language={target_language_code}, error='{e}'")
		raise RuntimeError(f"Error saving dub audio file to database: dub={dub_id}, task=dub_task, media={media_id}, user={user_id}, target_language={target_language_code}, error='{e}'") from e

	# Update the completed dub record
	dub.status = Dub.Status.COMPLETE
	dub.started_at = started_at
	dub.finished_at = finished_at
	dub.runtime = runtime
	dub.save(update_fields=['status', 'started_at', 'finished_at', 'runtime'])
	logger.debug(f"Dub record updated: task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
	logger.info(f"Dub task completed: task=dub_task, dub={dub.id}, target_language={target_language_code}, dub={dub.id}, media={media_id}, user={user_id}")

	return str(media_id)


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 10})
def calculate_checksum_task(self, dub_id):
	"""Calculate SHA256 checksum for encode file and update checksum_sha256 field"""
	try:
		dub = Dub.objects.select_related('owner', 'media').get(pk=dub_id)
		user_id = dub.owner.id
		media_id = dub.media.id
		logger.debug(f"Starting checksum calculation: dub={dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
		logger.debug(f"Dub record retrieved: dub{dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		logger.error(f"Dub record not found: dub={dub_id}, task=calculate_checksum_task")
		raise

	# Get file path: check if encode_file field has a value and the file exists
	dub_file = None
	if dub.dub_file and dub.dub_file.name:
		# Check if file exists on storage
		if os.path.exists(dub.dub_file.path):
			dub_file = dub.dub_file.path
		else:
			logger.error(f"Dub file not found on disk: dub={dub.id}, task=calculate_checksum_task, path={dub.dub_file.path}, media={media_id}, user={user_id}")
			raise ValueError(f"Dub file not found on disk: dub={dub.id}, task=calculate_checksum_task, path={dub.dub_file.path}, media={media_id}, user={user_id}")
	else:
		logger.error(f"No dub file found: dub={dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
		raise ValueError(f"No dub file found: dub={dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")

	logger.debug(f"Calculating SHA256 checksum: dub={dub.id}, task=calculate_checksum_task, path={dub_file}, media={media_id}, user={user_id}")
	try:
		checksum = ""
		cmd = ["sha256sum", dub_file]
		stdout = run_cmd(cmd)
		if stdout:
			checksum = stdout.split()[0]
			logger.info(f"Dub checksum calculated: checksum={checksum}, task=calculate_checksum_task, dub={dub.id}, path={dub_file}, media={media_id}, user={user_id}")
			dub.checksum_sha256 = checksum
			dub.save(update_fields=["checksum_sha256"])
			logger.debug(f"Dub checksum updated: checksum={checksum}, task=calculate_checksum_task, dub={dub.id}, path={dub_file}, media={media_id}, user={user_id}")
			return checksum
		else:
			logger.error(f"No checksum calculated: dub={dub.id}, task=calculate_checksum_task, path={dub_file}, media={media_id}, user={user_id}")
			raise Exception(f"No checksum calculated: dub={dub.id}, task=calculate_checksum_task, path={dub_file}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.exception(f"Error calculating checksum: dub{dub.id}, task=calculate_checksum_task, path={dub_file}, media={media_id}, user={user_id}, error='{e}'")
		dub.status = Dub.Status.FAILED
		dub.last_error = str(e)
		dub.save(update_fields=["last_error"])
		return None
