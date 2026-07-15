import os
import uuid
import datetime
from datetime import timedelta
import logging
from pathlib import Path
import shutil
import tempfile

from django.conf import settings
from django.core.files import File
from django.db import transaction
from django.utils import timezone

from celery import shared_task, chain, group, Task

from dubs.models import Dub, Voice, DubPlaylist
from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment

from dubs.utils.kokoro import create_dub, cleanup_dub_temp_folder
from dubs.utils.ffmpeg import create_dub_audio_from_dub_playlist, create_dub_audio_file_preview
from files.utils.storage import resolve_media_source_path, sha256_file_field
from files.utils.ffmpeg import extract_audio_original_wav

logger = logging.getLogger('dubs')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)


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
	Dubs are for translations only.
	Returns the new Dub record id.
	"""

	# Check if media exists first
	try:
		media = Media.objects.get(pk=media_id)
		# for logs
		media_id = media.id
		user_id = media.owner.id
	except Media.DoesNotExist:
		error_msg = f"Media not found: task=dub_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Ignore if already running a dub task for this media, language, and voice
	dub = Dub.objects.filter(media=media.id, target_language=target_language_id, voice=voice_id).only('id', 'status').first()
	if dub:
		if dub.status != Dub.Status.COMPLETE and media.status == Media.Status.DUBBING:
			logger.warning(f"Dub already in progress or complete, skipping request: status={dub.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
			return None

	try:
		voice = Voice.objects.get(pk=voice_id, enabled=True)
	except Voice.DoesNotExist:
		error_msg = f"Voice not found or disabled: voice={voice_id}, task=dub_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		logger.warning(f"Contact the sysadmin to enable this voice, or install the voice model: voice={voice_id}, task=dub_task, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg)

	logger.info(f"Starting dub task: task=dub_task, target_language={target_language_code}, voice={voice.voice_name_kokoro}, media={media_id}, user={user_id}")

	try:
		translation = Translation.objects.select_related('target_language').get(
			media=media,
			target_language=target_language_id,
			status=Translation.Status.COMPLETE,
		)
		language_code = translation.target_language.language_code
		logger.debug(f"Translation found: translation={translation.id}, language={language_code}, media={media_id}, user={user_id}")
	except Translation.DoesNotExist:
		error_msg = f"Translation not found for language: task=dub_task, language={language_code}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# segment_texts = TranslationSegment.objects.filter(translation=translation).order_by('idx').values_list('text', flat=True)
	# segment_count = len(segment_texts)
	# #dub_text = " ".join(text or "" for text in segment_texts).strip()
	# if segment_count == 0:
	# 	error_msg = f"Translation has no text for dubbing: translation={translation.id}, task=dub_task, segments={segment_count}, target_language={language_code}, media={media_id}, user={user_id}"
	# 	logger.error(error_msg)
	# 	raise RuntimeError(error_msg)

	media.status = Media.Status.DUBBING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, task=dub_task, language={language_code}, media={media_id}, user={user_id}")

	# First extract the original audio from the media file for this dub
	audio_tmp = BASE_MEDIA_ROOT / str(media.owner.id) / str(media_id) / 'audio'
	audio_tmp.mkdir(parents=True, exist_ok=True)
	audio_file = str(media_id) + '_original.wav'
	audio_path = audio_tmp / audio_file

	# check if audio_file_dub exists already, if so, skip the extraction
	if media.audio_file_dub and media.audio_file_dub.exists():
		logger.info(f"Original audio file for dubbing already exists, skipping extraction: name={media.audio_file_dub.name}, task=dub_task, media={media_id}, user={user_id}")
	else:
		src_path, src_cleanup = resolve_media_source_path(media)
		try:
			extract_audio_original_wav(str(src_path), str(audio_path), media.id, user_id)
			# Saves the extracted audio file to the media object '_xxxxxxx.wav'
			with audio_path.open("rb") as f:
				media.audio_file_dub.save(audio_path.name, File(f), save=False)
			# Updates the audio_file field in the DB
			media.save(update_fields=['audio_file_dub'])
			logger.debug(f"Original audio file reference saved to database: from path={src_path}, to path={audio_path}, task=dub_task, media={media_id}, user={user_id}")
			logger.info(f"Original audio extracted to WAV for dubbing: from path={src_path}, to path={audio_path}, task=dub_task, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error extracting original audio to WAV for dubbing: task=dub_task, language={language_code}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			media.status = Media.Status.FAILED
			media.last_error = str(e)
			media.save(update_fields=['status', 'last_error'])
			logger.debug(f"Media status updated: status={media.status}, task=dub_task, media={media_id}, user={user_id}")
			raise RuntimeError(error_msg) from e
		# finally:
		# 	if src_cleanup:
		# 		src_cleanup()
		# 	if audio_path.exists():
		# 		try:
		# 			audio_path.unlink(missing_ok=True)
		# 			logger.debug(f"Temporary original audio file deleted: path={audio_path}, task=dub_task, media={media_id}, user={user_id}")
		# 		except Exception as e:
		# 			error_msg = f"Error deleting temporary original audio file: path={audio_path}, task=dub_task, media={media_id}, user={user_id}, error='{e}'"
		# 			logger.exception(error_msg)
		# 			raise RuntimeError(error_msg) from e

	# Generate the dubbed audio file
	# dub_temp_path is the location of the dub audio file compiled from the temporary wav files
	try:
		started_at = timezone.now()

		dub_playlist = create_dub(media.id, user_id, target_language_id, language_code, voice.voice_name_kokoro)

		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		logger.info(f"Successfully generated dubbed audio: runtime={runtime}s, task=dub_task, target_language={language_code}, media={media.id}, user={user_id}")
	except Exception as e:
		error_msg = f"Error generating dubbed audio: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error_msg)
		raise RuntimeError(error_msg) from e

	# Database: Persist results (update_or_create, save file, statuses)
	dub = None

	try:
		with transaction.atomic():
			dub, _ = Dub.objects.select_for_update().update_or_create(
				media=media,
				target_language=translation.target_language,
				voice=voice,
				defaults={
					'owner': media.owner,
					'started_at': started_at,
					'finished_at': finished_at,
					'runtime': runtime,
					'status': Dub.Status.DUBBING,
				}
			)

			DubPlaylist.objects.filter(dub=dub).delete()

			DubPlaylist.objects.bulk_create(
				[
					DubPlaylist(
						dub=dub, 
						idx=int(item['idx']), 
						start_time=round(float(item['start_time']), 3), 
						dub_file=str(item['dub_file']),
					)
					for item in dub_playlist
				]
			)

		# Generate the combined dub audio file from the DubPlaylist, based on the audio codec detected in media metadata field.
		# dub_file = create_dub_audio_from_dub_playlist(media_id, user_id, dub.id, language_code, dub_files_temp, voice.voice_name_kokoro)

		# Create the combined preview dub audio file in /var/tmp/..., then save to media storage.
		dub_files_temp = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / language_code / voice.voice_name_kokoro
		try:
			#dub_file_temp_preview = create_dub_audio_file_preview(media_id, user_id, language_code, dub_files_temp, voice.voice_name_kokoro)
			dub_file_temp_preview = create_dub_audio_from_dub_playlist(media_id, user_id, dub.id, language_code, dub_files_temp, voice.voice_name_kokoro)
			if dub_file_temp_preview:
				logger.info(f"Successfully created preview dub audio MP3 file: path={dub_file_temp_preview}, target_language={language_code}, voice={voice.voice_name_kokoro}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error creating preview dub audio file: target_language={language_code}, voice={voice.voice_name_kokoro}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e

		dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
		dub_dir.mkdir(parents=True, exist_ok=True)
		dub_filename_preview = f"{media_id}_{language_code}_{voice.voice_name_kokoro}.mp3"

		try:
			with open(dub_file_temp_preview, 'rb') as f:
				# dub.dub_file_preview is the field in the database
				# dub_filename_preview is the filename of the file that is getting saved to the database
				# In the Dub model, the dub media path is automatically added to the dub_filename_preview using the dub_path function.
				dub.dub_file_preview.save(dub_filename_preview, File(f), save=False)
				# This writes the file to the database, and copies the new file to the media folder.
				dub.save(update_fields=['dub_file_preview'])
			logger.info(f"Dub audio file preview saved to media folder: path={dub.dub_file_preview}, task=dub_task, target_language={language_code}, voice={voice.voice_name_kokoro}, dub={dub.id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error saving dub audio file preview to media folder: task=dub_task, target_language={language_code}, voice={voice.voice_name_kokoro}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e
		finally:
			Path(dub_file_temp_preview).unlink(missing_ok=True)

		### Copy the dubbed audio files to the user's dubs folder.
		# These are preserved for subsequent encoding tasks
		# item["dub_file"] is a filename, such as '1.wav', '2.wav', etc.
		# src is the path to the temporary dub audio file, such as '/var/tmp/dubs/{user}/{media}/{language_code}/{voice_name_kokoro}/1.wav'
		# dest is the path to the user's media folder, such as '/media/{user}/dubs/{dub}/1.wav'
		try:
			for item in dub_playlist:
				src = dub_files_temp / item['dub_file']
				dest = dub_dir / item['dub_file']
				shutil.copy(src, dest)
				logger.debug(f"Dub temp audio file copied to media folder: src_path={src}, dest_path={dest}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error copying temp dub audio files to media folder: task=dub_task, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e

		# Clean out the temporary dub audio files folder for this language in /var/tmp/...
		dub_temp_path = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / language_code
		try:
			shutil.rmtree(dub_temp_path, ignore_errors=True)
			logger.debug(f"Temporary dub audio files deleted: path={dub_temp_path}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error deleting temporary dub audio files: path={dub_temp_path}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e

		# Update the completed dub record
		media.status = Media.Status.READY
		media.save(update_fields=['status'])
		logger.debug(f"Media status updated: status={media.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")

		dub.status = Dub.Status.COMPLETE
		dub.started_at = started_at
		dub.finished_at = finished_at
		dub.runtime = runtime
		dub.save(update_fields=['status', 'started_at', 'finished_at', 'runtime'])
		logger.debug(f"Dub record updated: dub={dub.id}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")

		logger.info(f"Dub task completed successfully: runtime={runtime}s, task=dub_task, target_language={language_code}, dub={dub.id}, media={media_id}, user={user_id}")
		return str(dub.id)

	except Exception as e:
		error_msg = f"Error processing dub task results: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error_msg)
		if dub is not None:
			media.status = Media.Status.FAILED
			media.last_error = str(e)
			media.save(update_fields=['status', 'last_error'])
			logger.debug(f"Media status updated: status={media.status}, task=dub_task, media={media_id}, user={user_id}")
			dub.status = Dub.Status.FAILED
			dub.last_error = str(e)
			dub.save(update_fields=['status', 'last_error'])
			logger.debug(f"Dub status updated: task=dub_task, status={dub.status}, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg) from e


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 10})
def calculate_checksum_task(self, dub_id):
	""" Calculate SHA256 checksum for dub file and update checksum_sha256 field. """
	try:
		dub = Dub.objects.select_related('owner', 'media').get(pk=dub_id)
		user_id = dub.owner.id
		media_id = dub.media.id
		logger.info(f"Starting checksum calculation: dub={dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
		logger.debug(f"Dub record retrieved: dub{dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, task=calculate_checksum_task"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	dub_file_field = None
	if dub.dub_file and dub.dub_file.name:
		dub_file_field = dub.dub_file
	elif dub.dub_file_preview and dub.dub_file_preview.name:
		dub_file_field = dub.dub_file_preview

	if not dub_file_field:
		error_msg = f"No dub file found: dub={dub.id}, task=calculate_checksum_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	logger.debug(f"Calculating SHA256 checksum: dub={dub.id}, task=calculate_checksum_task, file={dub_file_field.name}, media={media_id}, user={user_id}")
	try:
		checksum = sha256_file_field(dub_file_field)
		logger.info(f"Dub checksum calculated: checksum={checksum}, task=calculate_checksum_task, dub={dub.id}, file={dub_file_field.name}, media={media_id}, user={user_id}")
		dub.checksum_sha256 = checksum
		dub.save(update_fields=["checksum_sha256"])
		logger.debug(f"Dub checksum updated: checksum={checksum}, task=calculate_checksum_task, dub={dub.id}, file={dub_file_field.name}, media={media_id}, user={user_id}")
		return checksum
	except Exception as e:
		logger.exception(f"Error calculating checksum: dub={dub.id}, task=calculate_checksum_task, file={dub_file_field.name}, media={media_id}, user={user_id}, error='{e}'")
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
	logger.info(f"Starting cleanup of dub temp files: task=cleanup_dub_temp_files_task, path={dub_temp_path}")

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
