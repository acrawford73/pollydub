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
from dubs.utils.ffmpeg import create_dub_audio
from files.utils.ffmpeg import extract_audio_dub
from files.utils.storage import resolve_media_source_path, sha256_file_field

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
	The files that this task creates are the dubbed audio preview MP3 file AND dubbed audio WAV files for preparing dubbed audio files later.
	The dubbed audio WAV files are stored in the user's media folder, under the 'dubs' subfolder (for each target language).
	The dubbed audio WAV files must remain on the server, not in remote storage.
	The preview MP3 file is saved to remote storage for download.
	The 'DubPlaylist' information is generated during Kokoro's create_dub function.
	Returns the new Dub record id.
	"""

	# Check if media exists first
	try:
		media = Media.objects.get(pk=media_id)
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
			logger.warning(f"Dub already in progress, skipping task: status={dub.status}, task=dub_task, target_language={target_language_code}, voice={dub.voice.voice_name_kokoro}, dub={dub.id}, media={media_id}, user={user_id}")
			return None

	# Does the selected voice installed and enabled?
	try:
		voice = Voice.objects.get(pk=voice_id, enabled=True)
	except Voice.DoesNotExist:
		error_msg = f"Voice missing or disabled: voice={voice_id}, task=dub_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		logger.warning(f"This voice model must be enabled or installed: voice={voice_id}, task=dub_task, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg)

	logger.info(f"Starting dub task: task=dub_task, target_language={target_language_code}, voice={voice.voice_name_kokoro}, media={media_id}, user={user_id}")

	# Get the translation for the target language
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

	media.status = Media.Status.DUBBING
	media.save(update_fields=['status', 'updated_at'])
	logger.debug(f"Media status updated: status={media.status}, task=dub_task, language={language_code}, media={media_id}, user={user_id}")

	# Generates:
	# - WAV audio files for future encoding tasks with dubbed audio (Kokoro)
	# - DubPlaylist for the translated media (Database)
	# - Dubbed audio preview MP3 file (FFmpeg)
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
					'updated_at': timezone.now(),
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
		# 'dub_temp_path' is the location of the dub audio file compiled from the temporary wav files
		# dub_files_temp = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / language_code / voice.voice_name_kokoro
		# dub_type = 'Preview'
		# try:
		# 	dub_file_temp_preview = create_dub_audio(media_id, user_id, dub.id, dub_type, language_code, dub_files_temp, voice.voice_name_kokoro)
		# 	if dub_file_temp_preview:
		# 		logger.info(f"Successfully created preview dub audio MP3 file: path={dub_file_temp_preview}, target_language={language_code}, voice={voice.voice_name_kokoro}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")
		# except Exception as e:
		# 	error_msg = f"Error creating preview dub audio file: target_language={language_code}, voice={voice.voice_name_kokoro}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		# 	logger.exception(error_msg)
		# 	raise RuntimeError(error_msg) from e

		# dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
		# dub_dir.mkdir(parents=True, exist_ok=True)
		# dub_filename_preview = f"{media_id}_{language_code}_{voice.voice_name_kokoro}.mp3"

		# try:
		# 	with open(dub_file_temp_preview, 'rb') as f:
		# 		# dub.dub_file_preview is the field in the database
		# 		# dub_filename_preview is the filename of the file that is getting saved to the database
		# 		# In the Dub model, the dub media path is automatically added to the dub_filename_preview using the dub_path function.
		# 		dub.dub_file_preview.save(dub_filename_preview, File(f), save=False)
		# 		# This writes the file to the database, and copies the new file to the media folder.
		# 		dub.save(update_fields=['dub_file_preview'])
		# 	logger.info(f"Dub audio file preview saved to media folder: path={dub.dub_file_preview}, task=dub_task, target_language={language_code}, voice={voice.voice_name_kokoro}, dub={dub.id}, media={media_id}, user={user_id}")
		# except Exception as e:
		# 	error_msg = f"Error saving dub audio file preview to media folder: task=dub_task, target_language={language_code}, voice={voice.voice_name_kokoro}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		# 	logger.exception(error_msg)
		# 	raise RuntimeError(error_msg) from e
		# finally:
		# 	Path(dub_file_temp_preview).unlink(missing_ok=True)


		### Copy the dubbed audio files to the user's dubs folder.
		# These are preserved for subsequent encoding tasks
		# item["dub_file"] is a filename, such as '1.wav', '2.wav', etc.
		# src is the path to the temporary dub audio file, such as '/var/tmp/dubs/{user}/{media}/{language_code}/{voice_name_kokoro}/1.wav'
		# dest is the path to the user's media folder, such as '/media/{user}/dubs/{dub}/1.wav'
		
		dub_files_temp = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / language_code / voice.voice_name_kokoro
		dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
		dub_dir.mkdir(parents=True, exist_ok=True)
		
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
		media.save(update_fields=['status', 'updated_at'])
		logger.debug(f"Media status updated: status={media.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")

		dub.status = Dub.Status.COMPLETE
		dub.started_at = started_at
		dub.finished_at = finished_at
		dub.runtime = runtime
		dub.save(update_fields=['status', 'started_at', 'finished_at', 'runtime', 'updated_at'])
		logger.debug(f"Dub record updated: status={dub.status}, task=dub_task, dub={dub.id}, media={media_id}, user={user_id}")

		logger.info(f"Dub task completed successfully: status={dub.status}, runtime={runtime}s, task=dub_task, target_language={language_code}, dub={dub.id}, media={media_id}, user={user_id}")
		return dub.id

	except Exception as e:
		error_msg = f"Error processing dub task results: task=dub_task, target_language={language_code}, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error_msg)
		if dub is not None:
			media.status = Media.Status.FAILED
			media.last_error = str(e)
			media.save(update_fields=['status', 'last_error', 'updated_at'])
			logger.debug(f"Media status updated: status={media.status}, task=dub_task, media={media_id}, user={user_id}")
			dub.status = Dub.Status.FAILED
			dub.last_error = str(e)
			dub.save(update_fields=['status', 'last_error', 'updated_at'])
			logger.debug(f"Dub status updated: task=dub_task, status={dub.status}, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg) from e


@shared_task(bind=True, base=BaseTaskWithRetry)
def prep_dub_audio_preview_task(self, dub_id, media_id, user_id):
	"""
	Prep the dub audio preview from the DubPlaylist and dubbed audio WAV files.
	Receives dub_id from dub_task via a Celery chain.
	Returns: dub_audio_path
	"""
	dub_type = 'Preview'  # override the dub type so create_dub_audio() can be reused

	# Get the dub record
	try:
		dub = Dub.objects.select_related('target_language', 'voice').get(pk=dub_id)
		user_id = dub.owner.id
		media_id = dub.media.id
		language_code = dub.target_language.language_code
		voice_name_kokoro = dub.voice.voice_name_kokoro
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: task=prep_dub_audio_preview_task, dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Remove the old dub audio file from storage if it exists (remote storage has no .path)
	if dub.dub_file_preview:
		old_dub_file_preview = dub.dub_file_preview.name
		dub.dub_file_preview.delete(save=False)
		logger.debug(f"Old dub audio file preview removed: task=prep_dub_audio_preview_task, path={old_dub_file_preview}, dub={dub_id}, media={media_id}, user={user_id}")

	logger.info(f"Starting task: task=prep_dub_audio_preview_task, dub_type={dub_type}, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")
	
	dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub_id)
	dub_media_path.mkdir(parents=True, exist_ok=True)
	
	try:
		dub_audio_path = create_dub_audio(media_id, user_id, dub_id, dub_type, language_code, dub_media_path, voice_name_kokoro)
		logger.info(f"Successfully created dub audio preview: path={dub_audio_path}, task=prep_dub_audio_preview_task, dub={dub_id}, media={media_id}, user={user_id}")
	except Exception as e:
		error_msg = f"Error creating dub audio for preview: task=prep_dub_audio_preview_task, dub={dub_id}, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error_msg)
		raise RuntimeError(error_msg) from e

	dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
	dub_dir.mkdir(parents=True, exist_ok=True)
	dub_filename = dub_audio_path.name

	try:
		with open(dub_audio_path, 'rb') as f:
			dub.dub_file_preview.save(dub_filename, File(f), save=False)
			dub.save(update_fields=['dub_file_preview', 'updated_at'])
		logger.debug(f"Dub audio file preview updated: path={dub.dub_file_preview}, task=prep_dub_audio_preview_task, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")
		logger.info(f"Dub audio file preview saved to media folder: path={dub.dub_file_preview}, task=prep_dub_audio_preview_task, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")
		logger.info(f"Task completed successfully: task=prep_dub_audio_preview_task, dub_type={dub_type}, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")
		return str(dub_audio_path)
	except Exception as e:
		error_msg = f"Error saving dub audio file preview to media folder: task=prep_dub_audio_preview_task, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error_msg)
		raise RuntimeError(error_msg) from e
	finally:
		Path(dub_audio_path).unlink(missing_ok=True)


@shared_task(bind=True, base=BaseTaskWithRetry)
def prep_dub_audio_voiceover_task(self, media_id, user_id, dub_type, subtitle_type, language_ids):
	"""
	Prep the dub audio for a 'voiceover' dub type.
	Generates dub_audio_voiceover file based on the DubPlaylist and the source media 'audio_file_dub' file.
	This audio file will be used during encoding to replace the source media audio with this dubbed audio.
	Returns: dub_audio_path
	"""
	# Loop through all selected languages.
	for lang_id in language_ids:
		
		# Get the language object 
		language = Language.objects.get(id=lang_id)

		# Check that the Dub record exists
		try:
			dub = Dub.objects.select_related('target_language', 'voice').get(media=media_id, owner=user_id, target_language=language)
			dub_id = dub.id
			user_id = dub.owner.id
			media_id = dub.media.id
			language_code = dub.target_language.language_code
			voice_name_kokoro = dub.voice.voice_name_kokoro
			logger.debug(f"Dub record found: task=prep_dub_audio_voiceover_task, target_language={language_code}, dub={dub_id}, media={media_id}, user={user_id}")
		except Dub.DoesNotExist:
			error_msg = f"Dub record not found: task=prep_dub_audio_voiceover_task, target_language={language.language_code}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		# Remove the old dub audio file voiceover from disk if it exists
		if dub.dub_file_voiceover:
			old_dub_audio_path = Path(dub.dub_file_voiceover.path)
			if old_dub_audio_path.exists():
				old_dub_audio_path.unlink()
				logger.debug(f"Old dub audio voiceoverfile removed: task=prep_dub_audio_voiceover_task, path={old_dub_audio_path}, dub={dub_id}, media={media_id}, user={user_id}")

		logger.info(f"Starting task: task=prep_dub_audio_voiceover_task, dub_type={dub_type}, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")

		dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub_id)
		dub_media_path.mkdir(parents=True, exist_ok=True)

		# Combine the dub audio with the source media audio
		try:
			dub_audio_path = create_dub_audio(media_id, user_id, dub_id, dub_type, language_code, dub_media_path, voice_name_kokoro)

			logger.info(f"Successfully combined dub audio with source media audio: path={dub_audio_path}, task=prep_dub_audio_voiceover_task, dub={dub_id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error combining dub audio with source media audio: task=prep_dub_audio_voiceover_task, dub={dub_id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e

		# Save the dub audio path to the media record
		# dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
		# dub_dir.mkdir(parents=True, exist_ok=True)
		dub_filename = dub_audio_path.name

		try:
			with open(dub_audio_path, 'rb') as f:
				dub.dub_file_voiceover.save(dub_filename, File(f), save=False)
				dub.save(update_fields=['dub_file_voiceover', 'updated_at'])
			logger.debug(f"Dub dub_file_voiceover updated: path={dub_audio_path}, task=prep_dub_audio_voiceover_task, target_language={language_code}, dub={dub_id}, media={media_id}, user={user_id}")
			logger.info(f"Successfully prepped dubbed audio for voiceover: path={dub_audio_path}, task=prep_dub_audio_voiceover_task, target_language={language_code}, dub={dub_id}, media={media_id}, user={user_id}")
			logger.info(f"Task completed successfully: task=prep_dub_audio_voiceover_task, dub_type={dub_type}, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")
			return str(dub_audio_path)
		except Exception as e:
			error_msg = f"Error saving dub audio file preview to media folder: task=prep_dub_audio_voiceover_task, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e
		finally:
			Path(dub_audio_path).unlink(missing_ok=True)


@shared_task(bind=True, base=BaseTaskWithRetry)
def prep_dub_audio_task(self, media_id, user_id, dub_type, subtitle_type, language_ids):
	"""
	Prep the dub audio for a 'replace' or 'track' dub type.
	Generates dub_audio file based on the DubPlaylist, the dubbed audio WAV files, and the temporary silent WAV file.
	This audio file will be used during encoding to replace the source media audio with this dubbed audio.
	Returns: dub_audio_path
	"""

	# Loop through all selected languages.
	for lang_id in language_ids:
		
		# Get the language object 
		language = Language.objects.get(id=lang_id)
		
		# Get the dub record
		try:
			dub = Dub.objects.select_related('target_language', 'voice').get(media=media_id, owner=user_id, target_language=language)
			dub_id = dub.id
			user_id = dub.owner.id
			media_id = dub.media.id
			language_code = dub.target_language.language_code
			voice_name_kokoro = dub.voice.voice_name_kokoro
			logger.debug(f"Dub record found: task=prep_dub_audio_task, target_language={language_code}, dub={dub_id}, media={media_id}, user={user_id}")
		except Dub.DoesNotExist:
			error_msg = f"Dub record not found: task=prep_dub_audio_task, target_language={language.language_code}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		# Remove the old dub audio file from disk if it exists
		if dub.dub_file:
			old_dub_audio_path = Path(dub.dub_file.path)
			if old_dub_audio_path.exists():
				old_dub_audio_path.unlink()
				logger.debug(f"Old dub audio file removed: task=prep_dub_audio_task, path={old_dub_audio_path}, dub={dub_id}, media={media_id}, user={user_id}")

		logger.info(f"Starting task: task=prep_dub_audio_task, dub_type={dub_type}, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")

		dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub_id)
		dub_media_path.mkdir(parents=True, exist_ok=True)

		try:
			dub_audio_path = create_dub_audio(media_id, user_id, dub_id, dub_type, language_code, dub_media_path, voice_name_kokoro)
			logger.info(f"Successfully created dub audio: path={dub_audio_path}, task=prep_dub_audio_task, dub={dub_id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error creating dub audio for replace or track dub type: task=prep_dub_audio_task, dub={dub_id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e

		dub_filename = dub_audio_path.name

		try:
			with open(dub_audio_path, 'rb') as f:
				dub.dub_file.save(dub_filename, File(f), save=False)
				dub.save(update_fields=['dub_file', 'updated_at'])
			logger.debug(f"Dub dub_file updated: path={dub_audio_path}, task=prep_dub_audio_task, target_language={language_code}, dub={dub_id}, media={media_id}, user={user_id}")
			logger.info(f"Successfully prepped dubbed audio for replace or track types: path={dub_audio_path}, task=prep_dub_audio_task, target_language={language_code}, dub={dub_id}, media={media_id}, user={user_id}")
			logger.info(f"Task completed successfully: task=prep_dub_audio_task, dub_type={dub_type}, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}")
			return str(dub_audio_path)
		except Exception as e:
			error_msg = f"Error saving dub audio file to media folder: task=prep_dub_audio_task, target_language={language_code}, voice={voice_name_kokoro}, dub={dub_id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e
		finally:
			Path(dub_audio_path).unlink(missing_ok=True)


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 2, 'countdown': 10})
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
		dub.save(update_fields=["checksum_sha256", "updated_at"])
		logger.debug(f"Dub checksum updated: checksum={checksum}, task=calculate_checksum_task, dub={dub.id}, file={dub_file_field.name}, media={media_id}, user={user_id}")
		return checksum
	except Exception as e:
		logger.exception(f"Error calculating checksum: dub={dub.id}, task=calculate_checksum_task, file={dub_file_field.name}, media={media_id}, user={user_id}, error='{e}'")
		dub.status = Dub.Status.FAILED
		dub.last_error = str(e)
		dub.save(update_fields=["last_error", "updated_at"])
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
