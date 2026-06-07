import os
import uuid
import datetime
from datetime import timedelta
import logging
import shutil
import tempfile
from pathlib import Path

from celery import shared_task, chain, group, Task
from django.conf import settings
from django.utils import timezone
from django.core.files import File
from django.db import transaction

from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment
from dubs.models import Dub, Voice

from files.utils.ffmpeg import run_cmd, validate_audio_file
from dubs.utils.kokoro import create_dub, cleanup_dub_temp_folder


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
def dub_task(self, media_id, user_id, target_language_id, target_language_code, voice_id):
	"""
	Dub the media based on the selected target language.
	Returns the new Dub record id.
	"""

	# Check that the media exists first
	try:
		media = Media.objects.get(pk=media_id)
		# for logs
		media_id = media.id
		user_id = media.owner.id
	except Media.DoesNotExist:
		logger.error(f"Media not found: media={media_id}, task=dub_task")
		raise RuntimeError(f"Media not found: media={media_id}, task=dub_task")

	# Ignore if already running a dub task for this media, language, and voice
	dub = Dub.objects.filter(media=media.id, target_language=target_language_id, voice=voice_id).only('id', 'status').first()
	if dub:
		if dub.status != Dub.Status.COMPLETE and media.status == Media.Status.DUBBING:
			logger.warning(f"Dub already in progress or complete, skipping request: status={dub.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
			raise None

	try:
		voice = Voice.objects.get(pk=voice_id, enabled=True)
	except Voice.DoesNotExist:
		logger.error(f"Voice not found or disabled: voice={voice_id}, task=dub_task, media={media_id}, user={user_id}")
		raise RuntimeError(f"Voice not found or disabled: voice={voice_id}, task=dub_task, media={media_id}, user={user_id}")

	logger.info(f"Starting dub task: task=dub_task, target_language={target_language_code}, voice={voice.voice_name_kokoro}, media={media_id}, user={user_id}")

	### Dubs are for translations only.

	try:
		translation = Translation.objects.select_related('target_language').get(
			media=media,
			target_language=target_language_id,
			status=Translation.Status.COMPLETE,
		)
		language_code = translation.target_language.language_code
		logger.debug(f"Translation found: translation={translation.id}, language={language_code}, media={media_id}, user={user_id}")
	except Translation.DoesNotExist:
		logger.error(f"Translation not found for language: task=dub_task, language={language_code}, media={media_id}, user={user_id}")
		raise RuntimeError(f"Translation not found for requested language: task=dub_task, language={language_code}, media={media_id}, user={user_id}")

	segment_texts = TranslationSegment.objects.filter(translation=translation).order_by('idx').values_list('text', flat=True)
	segment_count = len(segment_texts)
	dub_text = " ".join(text or "" for text in segment_texts).strip()
	if not dub_text:
		logger.error(f"Translation has no text for dubbing: translation={translation.id}, task=dub_task, segments={segment_count}, target_language={language_code}, media={media_id}, user={user_id}")
		raise RuntimeError(f"Translation has no text for dubbing. Re-run translation for {language_code} before creating a voiceover. task=dub_task, language={language_code}, media={media_id}, user={user_id}")

	media.status = Media.Status.ENCODING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, task=dub_task, language={language_code}, media={media_id}, user={user_id}")

	# Generate the dub audio file
	# dub_temp_path is the location of the dub audio file compiled from the temporary wav files
	try:
		started_at = timezone.now()

		dub_media_path, dub_media_path_preview = create_dub(media.id, user_id, target_language_id, language_code, voice.voice_name_kokoro)

		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		logger.info(f"Successfully generated dubbed audio: runtime={runtime}s, path={dub_media_path}, path_preview={dub_media_path_preview}, task=dub_task, target_language={language_code}, media={media.id}, user={user_id}")
	except Exception as e:
		logger.exception(f"Error generating dubbed audio: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Error generating dubbed audio: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'") from e

	# Database: Persist results (update_or_create, save file, metadata, statuses)
	dub = None

	try:
		dub, created = Dub.objects.update_or_create(
			media=media,
			target_language=translation.target_language,
			voice=voice,
			defaults={
				'owner': media.owner,
				'started_at': started_at,
				'finished_at': finished_at,
				'runtime': runtime,
			}
		)
		if created:
			logger.debug(f"Created new Dub record: dub={dub.id}, task=dub_task, language={language_code}, media={media_id}, user={user_id}")
		else:
			logger.debug(f"Updated existing Dub record: dub={dub.id}, task=dub_task, language={language_code}, media={media_id}, user={user_id}")

		# File that will be saved to the database
		dub_dir = BASE_MEDIA_ROOT / str(user_id) / 'dubs'
		dub_dir.mkdir(parents=True, exist_ok=True)

		dub_file = f"{media_id}_{language_code}_{voice.voice_name_kokoro}.wav"
		dub_path = dub_dir / dub_file
		dub_filename = dub_path.name
		
		dub_file_preview = f"{media_id}_{language_code}_{voice.voice_name_kokoro}.mp3"
		dub_path_preview = dub_dir / dub_file_preview
		dub_filename_preview = dub_path_preview.name

		# Save the dub audio file to database
		# Gets a new filename: *_aaaaaaa.wav
		try:
			with open(dub_media_path, 'rb') as f:
				dub.dub_file.save(dub_filename, File(f), save=False)  # Copies file, SQL Update not done yet
				dub.save(update_fields=['dub_file'])  # SQL Update with new file path
			logger.debug(f"Dub audio file reference saved to database: dub={dub.id}, task=dub_task, path={dub_media_path}, target_language={language_code}, media={media_id}, user={user_id}")
		except Exception as e:
			logger.exception(f"Error saving dub audio file reference to database: dub={dub.id}, task=dub_task, path={dub_media_path}, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'")
			raise RuntimeError(f"Error saving dub audio file reference to database: dub={dub.id}, task=dub_task, path={dub_media_path}, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'") from e
		
		try:
			with open(dub_media_path_preview, 'rb') as f:
				dub.dub_file_preview.save(dub_filename_preview, File(f), save=False)  # Copies file, SQL Update not done yet
				dub.save(update_fields=['dub_file_preview'])  # SQL Update with new file path
			logger.debug(f"Dub audio file preview reference saved to database: dub={dub.id}, task=dub_task, path={dub_media_path_preview}, target_language={language_code}, media={media_id}, user={user_id}")
		except Exception as e:
			logger.exception(f"Error saving dub audio file preview reference to database: dub={dub.id}, task=dub_task, path={dub_media_path_preview}, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'")
			raise RuntimeError(f"Error saving dub audio file preview reference to database: dub={dub.id}, task=dub_task, path={dub_media_path_preview}, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'") from e

		# Grab WAV file metadata
		is_valid, error_message, metadata = validate_audio_file(dub_media_path)
		if is_valid:
			dub.metadata = metadata or {}
			dub.save(update_fields=['metadata'])
			logger.debug(f"Dub audio WAV file metadata saved to database: dub={dub.id}, task=dub_task, path={dub_media_path}, target_language={language_code}, media={media_id}, user={user_id}")
		else:
			logger.error(f"Error getting dub audio WAV file metadata: dub={dub.id}, task=dub_task, path={dub_media_path}, target_language={language_code}, media={media_id}, user={user_id}, error='{error_message}'")
			raise RuntimeError(f"Error getting dub audio WAV file metadata: dub={dub.id}, task=dub_task, path={dub_media_path}, target_language={language_code}, media={media_id}, user={user_id}, error='{error_message}'")

		# Remove the temporary dub audio file
		try:
			if Path(dub_media_path).exists():
				Path(dub_media_path).unlink(missing_ok=True)
				logger.debug(f"Temporary dub audio file deleted: path={dub_media_path}, task=dub_task, media={media_id}, user={user_id}")
			else:
				logger.debug(f"Temporary dub audio file not found: path={dub_media_path}, task=dub_task, media={media_id}, user={user_id}")
		except Exception as e:
			logger.exception(f"Error deleting temporary dub audio file: path={dub_media_path}, task=dub_task, media={media_id}, user={user_id}, error='{e}'")
			raise RuntimeError(f"Error deleting temporary dub audio file: path={dub_media_path}, task=dub_task, media={media_id}, user={user_id}, error='{str(e)}'") from e

		# Remove the temporary dub audio file preview
		try:
			if Path(dub_media_path_preview).exists():
				Path(dub_media_path_preview).unlink(missing_ok=True)
				logger.debug(f"Temporary dub audio file preview deleted: path={dub_media_path_preview}, task=dub_task, media={media_id}, user={user_id}")
			else:
				logger.debug(f"Temporary dub audio file preview not found: path={dub_media_path_preview}, task=dub_task, media={media_id}, user={user_id}")
		except Exception as e:
			logger.exception(f"Error deleting temporary dub audio file preview: path={dub_media_path_preview}, task=dub_task, media={media_id}, user={user_id}, error='{e}'")
			raise RuntimeError(f"Error deleting temporary dub audio file preview: path={dub_media_path_preview}, task=dub_task, media={media_id}, user={user_id}, error='{str(e)}'") from e

		# Update the completed dub record
		media.status = Media.Status.READY
		media.save(update_fields=['status'])
		logger.debug(f"Media status updated: status={media.status}, task=dub_task, media={media_id}, user={user_id}")
		dub.status = Dub.Status.COMPLETE
		dub.started_at = started_at
		dub.finished_at = finished_at
		dub.runtime = runtime
		dub.save(update_fields=['status', 'started_at', 'finished_at', 'runtime'])
		logger.debug(f"Dub record updated: dub={dub.id}, task=dub_task, media={media_id}, user={user_id}")

		logger.info(f"Dub task completed successfully: runtime={runtime}s, task=dub_task, target_language={language_code}, dub={dub.id}, media={media_id}, user={user_id}")
		return str(dub.id)

	except Exception as e:
		logger.exception(f"Error processing dub task: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'")
		if dub is not None:
			media.status = Media.Status.FAILED
			media.last_error = str(e)
			media.save(update_fields=['status', 'last_error'])
			logger.debug(f"Media status updated: status={media.status}, task=dub_task, media={media_id}, user={user_id}")
			dub.status = Dub.Status.FAILED
			dub.last_error = str(e)
			dub.save(update_fields=['status', 'last_error'])
			logger.debug(f"Dub status updated: task=dub_task, status={dub.status}, media={media_id}, user={user_id}")
		raise RuntimeError(f"Error processing dub task results: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{str(e)}'") from e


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


@shared_task(bind=True, base=BaseTaskWithRetry)
def cleanup_dub_temp_files_task(self):
	"""
	Cleanup dub temp files.
	Deletes folders inside the dubs temp folder older than the configured hours.
	Path: /var/tmp/dubs/<user_id>/<media_id>
	"""
	dub_temp_path = Path(settings.DUBS_TEMP_PATH)
	logger.debug(f"Starting cleanup of dub temp files: task=cleanup_dub_temp_files_task, path={dub_temp_path}")

	now = timezone.now()
	cleanup_hours_ago = now - timedelta(hours=settings.TEMP_CLEANUP_HOURS)

	# First get a list of user_id folders inside the dub temp directory
	user_ids = [f.name for f in dub_temp_path.iterdir() if f.is_dir()]
	for user_id in user_ids:
		# Get list of media_id folders inside the dub temp directory
		media_ids = [f.name for f in (dub_temp_path / user_id).iterdir() if f.is_dir()]
		for media_id in media_ids:
			dub_temp = (dub_temp_path / user_id) / media_id
			if dub_temp.exists() and dub_temp.stat().st_mtime < cleanup_hours_ago.timestamp():
				shutil.rmtree(dub_temp, ignore_errors=True)
				logger.debug(f"Deleted temporary dub folder: task=cleanup_dub_temp_files_task, path={dub_temp}")
			else:
				logger.error(f"Temporary dub folder not found: task=cleanup_dub_temp_files_task, path={dub_temp}")

	logger.info(f"Cleanup of dub temp files completed: task=cleanup_dub_temp_files_task, path={dub_temp_path}")
	return None
