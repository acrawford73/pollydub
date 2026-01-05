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

from .models import Media
from encodes.models import Encode
from languages.models import Language, Font
from transcriptions.models import Transcription

from files.utils.ffmpeg import run_cmd, ffprobe_duration, extract_audio_to_wav
from transcriptions.utils import whisper_local, srt_tools
from transcriptions.tasks import transcribe_captions_task
from translations.utils import translate_local

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)


### !!! WARNING: Code changes in tasks.py files requires restarting the Celery service !!!


# Task Chaining
# def video_task_chain(video_id, user_id)
# 	chain = extract_audio_task.s(video_id, user_id) | transcribe_video_captions_task.si(video_id, user_id)
# 	chain()

def update_cache_status(media_id, status, progress, user_id):
	try:
		media_cache = caches['media_status']
		cache_key = f"media_status:{media_id}:{user_id}"
		media_cache.set(cache_key, {"status": status, "progress": progress}, timeout=60)
		logger.debug(f"Media status cached: media={media_id}, status={status}, progress={progress}, user={user_id}")
		return True
	except Exception as e:
		logger.exception(f"Error updating media status cache: media={media_id}, user={user_id}, error='{e}'")
		return False


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 30})
def extract_audio_task(self, media_id, user_id):
	"""
	1. Extract audio from video or audio file
	2. Detect the spoken language after extraction
	"""
	try:
		media = Media.objects.get(pk=media_id)
		user_id = media.owner.id
		logger.debug(f"Starting audio extraction task: task=extract_audio_task, media={media.id}, user={user_id}")
		logger.debug(f"Media record retrieved: task=extract_audio_task, media={media.id}, user={user_id}")
		
		media.status = Media.Status.PROCESSING
		media.save(update_fields=["status"])
		logger.debug(f"Media status updated: status={media.status}, task=extract_audio_task, media={media.id}, user={user_id}")

		# Get source path: prefer file_path (absolute path), fallback to media_file.path
		if media.file_path and os.path.exists(media.file_path):
			src_path = media.file_path
		elif media.media_file and os.path.exists(media.media_file.path):
			src_path = media.media_file.path
		else:
			logger.error(f"No audio file found: media={media_id}, task=extract_audio_task, user={user_id}")
			raise ValueError(f"No audio file found: media={media_id}, task=extract_audio_task, user={user_id}")
		
		# Setup destination path for extracted audio file
		audio_tmp = BASE_MEDIA_ROOT / str(media.owner.id) / 'audio'
		audio_tmp.mkdir(parents=True, exist_ok=True)
		audio_file = str(media_id) + '.wav'
		audio_dir = audio_tmp / audio_file
		audio_path = Path(audio_dir)
		
		logger.debug(f"Extracting audio: from path={src_path}, to path={audio_path}, task=extract_audio_task, media={media_id}, user={user_id}")
		try:
			extract_audio_to_wav(src_path, str(audio_path), media.owner.id)
			if not audio_path.exists():
				raise FileNotFoundError(f"FFmpeg did not extract audio file: from path={src_path}, to path={audio_path}, video={media_id}, user={user_id}")
			with audio_path.open("rb") as f:
				media.audio_file.save(audio_path.name, File(f), save=False)
			media.save(update_fields=['audio_file'])
			logger.debug(f"Audio file saved: from path={src_path}, to path={audio_path}, media={media_id}, user={user_id}")
		except Exception:
			logger.exception(f"Failed to extract or save audio: from path={src_path}, to path={audio_path}, video={media_id}, user={user_id}")
			raise

		# Also detect the native language while we're at it
		logger.debug(f"Starting language detection: media={media.id}, task=extract_audio_task, user={user_id}")
		# original_language = 'en'
		# Get duration from metadata (JSONField is a dict)
		audio_duration = int(media.metadata.get('duration', 0)) if media.metadata else 0
		original_language = None
		original_language_detected = None
		
		# Avoid language detection if duration is 0
		if audio_duration == 0:
			logger.warning(f"Duration not found in metadata or 0, media={media.id}, task=extract_audio_task, user={user_id}")
			raise ValueError(f"Duration not found in metadata or 0, media={media.id}, task=extract_audio_task, user={user_id}")

		# Detect original language
		# string returned "en"
		original_language_detected = whisper_local.detect_language(media_id, user_id, media.audio_file.path, audio_duration)
		if original_language_detected:
			try:
				# Ensure we have a string value (handle case where it might be a list/QuerySet)
				language_code = str(original_language_detected).lower().strip()
				original_language = Language.objects.get(language_code=language_code)
				logger.info(f"Original language detected: language={language_code}, task=extract_audio_task, media={media.id}, user={user_id}")
			except Language.DoesNotExist:
				logger.warning(f"Language not found for code={original_language_detected}, task=extract_audio_task, media={media.id}, user={user_id}")
				original_language = None
			except (ValueError, TypeError) as e:
				logger.warning(f"Invalid language code format: code={original_language_detected}, error={e}, task=extract_audio_task, media={media.id}, user={user_id}")
				original_language = None
			
		if original_language:
			media.original_language = original_language
		else:
			# Force to EN if not found
			# try:
			media.original_language = Language.objects.get(language_code='en')
			# except Language.DoesNotExist:
			# 	logger.warning(f"Default language 'en' not found in database, task=extract_audio_task, media={media.id}, user={user_id}")
			# 	media.original_language = None

		# media.status = Media.Status.READY
		# media.save(update_fields=["status", "original_language"])
		
		# media.status = Media.Status.READY
		media.save(update_fields=['original_language'])

		logger.debug(f"Media record updated: status={media.status}, original_language={original_language_detected}, task=extract_audio_task, media={media_id}, user={user_id}")
		logger.info(f"Audio extraction task completed: task=extract_audio_task, media={media_id}, path={audio_path}, user={user_id}")
		return str(media_id)
	except Media.DoesNotExist:
		logger.error(f"Media record not found: media={media_id}, task=extract_audio_task, user={user_id}")
		raise
	except Exception as e:
		media.status = Media.Status.FAILED
		media.save(update_fields=["status"])
		logger.exception(f"Error in running task: task=extract_audio_task, status={media.status}, media={media_id}, user={user_id}, error='{e}'")
		raise


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 1, "countdown": 10})
def process_media_pipeline(self, media_id):
	"""
	Task steps:
	1. extract_audio_task
	2. detect_language_task
	3. transcribe_task
	"""
	try:
		media = Media.objects.get(pk=media_id)
		user_id = media.owner.id
		logger.debug(f"Media record retrieved: task=process_media_pipeline, media={media.id}, user={user_id}")
		logger.debug(f"Starting task=process_media_pipeline, media={media_id}, user={user_id}")
		
		# Step 1 - Extract Audio
		logger.debug(f"Step 1: Extracting audio: task=process_media_pipeline, media={media.id}, user={user_id}")
		extract_audio_task.delay(media.id, user_id)
		logger.info(f"Step 1 completed, audio extracted: task=process_media_pipeline, media={media.id}, user={user_id}")
		
		# Step 2 - Transcribe (ENGLISH ONLY)
		logger.debug(f"Step 2: Transcribing audio: task=process_media_pipeline, media={media.id}, user={user_id}")
		transcribe_captions_task.delay(media.id, user_id)
		logger.info(f"Step 2 completed, audio transcribed: task=process_media_pipeline, media={media.id}, user={user_id}")
		
		# # Step 3 - Load target languages (exclude original 'en' if present)
		# logger.debug(f"Step 3: Loading target languages: media={media.id}, user={media.owner.id}")
		# langs = list(Language.objects.exclude(code="en"))
		# logger.info(f"Step 3: Found {len(langs)} target languages for translation: media={media.id}, user={media.owner.id}")

		# # Step 4 - Translate in parallel
		# logger.debug(f"Step 4: Starting parallel translation for {len(langs)} languages: media={media.id}, user={media.owner.id}")
		# from translations.tasks import translate_caption_task
		# translation_jobs = group(translate_caption_task.s(media.id, lang.language_code) for lang in langs)
		# translation_results = translation_jobs.apply_async().get()
		# logger.info(f"Step 4 completed, translations completed: media={media.id}, user={media.owner.id}")

		# # Step 5 - Burn in subtitles sequentially or parallel depending on load
		# logger.debug(f"Step 5: Burning subtitles into media={media.id}, user={media.owner.id}")
		# from translations.tasks import burn_subtitle_task
		# burn_jobs = group(burn_subtitle_task.s(media.id, lang.code) for lang in [Language.objects.get(code="en")] + langs)
		# burn_jobs.apply_async().get()
		# logger.info(f"Step 5 completed, captions burned: media={media.id}, user={media.owner.id}")

		media.status = Media.Status.READY
		media.save(update_fields=["status"])
		logger.debug(f"Media status updated: status={media.status}, task=process_media_pipeline, media={media.id}, user={media.owner.id}")
		logger.info(f"Media pipeline task completed successfully: task=process_media_pipeline, media={media.id}, user={media.owner.id}")
	except Media.DoesNotExist:
		logger.error(f"Media record not found: task=process_media_pipeline, media={media.id}, user={media.owner.id}")
		raise
	except Exception as e:
		logger.exception(f"Media pipeline failed: task=process_media_pipeline, media={media.id}, user={media.owner.id}, error='{e}'")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		logger.debug(f"Media status updated: status={media.status}, task=process_media_pipeline, media={media.id}, user={media.owner.id}, error='{e}'")
		raise


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 10})
def calculate_checksum_task(self, media_id):
	"""Calculate SHA256 checksum for media file and update checksum_sha256 field"""
	logger.debug(f"Starting checksum calculation: media={media_id}")

	try:
		media = Media.objects.get(pk=media_id)
		logger.debug(f"Media record retrieved: media={media.id}, task=calculate_checksum_task, user={media.owner.id}")
	except Media.DoesNotExist:
		logger.error(f"Media record not found: media={media_id}, task=calculate_checksum_task")
		raise

	# Get file path: prefer file_path (absolute path), fallback to media_file.path
	file_path = "None"
	if media.file_path and os.path.exists(media.file_path):
		file_path = media.file_path
	elif media.media_file and os.path.exists(media.media_file.path):
		file_path = media.media_file.path
	else:
		logger.error(f"No media file found: media={media.id}, task=calculate_checksum_task, path={file_path}, media_file={media.media_file}")
		raise ValueError(f"No media file found: media={media.id}, task=calculate_checksum_task, path={file_path}, user={media.owner.id}")

	logger.debug(f"Calculating SHA256 checksum: media={media.id}, task=calculate_checksum_task, path={file_path}, user={media.owner.id}")
	try:
		checksum = ""
		cmd = ["sha256sum", file_path]
		stdout = run_cmd(cmd)
		if stdout:
			checksum = stdout.split()[0]
			logger.debug(f"Media checksum calculated: checksum={checksum}, task=calculate_checksum_task, media={media.id}, path={file_path}, user={media.owner.id}")
			media.checksum_sha256 = checksum
			media.save(update_fields=["checksum_sha256"])
			logger.debug(f"Media checksum updated: checksum={checksum}, task=calculate_checksum_task, media={media.id}, path={file_path}, user={media.owner.id}")
			return checksum
		else:
			logger.error(f"No checksum calculated: media={media.id}, task=calculate_checksum_task, path={file_path}, user={media.owner.id}")
			raise Exception(f"No checksum calculated: media={media.id}, task=calculate_checksum_task, path={file_path}, user={media.owner.id}")
	except Exception as e:
		logger.exception(f"Error calculating checksum: media={media.id}, task=calculate_checksum_task, path={file_path}, error='{e}'")
		media.last_error = str(e)
		media.save(update_fields=["last_error"])
		return None
