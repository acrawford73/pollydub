import os
import uuid
import datetime
import logging

from celery import shared_task, chain, group, Task
from django.conf import settings
from pathlib import Path

from django.utils import timezone
from django.core.files.base import ContentFile
from django.core.files import File
from django.db import transaction

from files.models import Media
from encodes.models import Encode
from languages.models import Language, Font
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment

from transcriptions.utils.srt_tools import format_ts
from encodes.utils import ffmpeg
#from encodes.utils.ffmpeg import burn_srt_into_video, add_srt_into_video

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


# @shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 1, "countdown": 10})
@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_caption_task(self, media_id, lang_code, user_id, is_translation: False):
	"""
	Add captions by burning into the video stream.
	"""
	logger.debug(f"Starting task encode_caption_task: media={media_id}, language={lang_code}, user={user_id}")
	
	try:
		media = Media.objects.get(pk=media_id)
		user_id = media.owner.id
		lang = Language.objects.get(code_iso_639_1=lang_code)  # Language ID
		lang_id = lang.id
		logger.debug(f"Media record retrieved: media={media_id}, language={lang_code}, user={user_id}")
		
		# Check if there is a transcription or translation for this target language
		# Encoding occurs for a transcription only or translation only not both at the same time
		if is_translation:
			try:
				captions = Translation.objects.select_related('media', 'owner')
				logger.debug(f"Translation found: media={media_id}, language={lang_code}, user={user_id}")
			except Transcription.DoesNotExist:
				logger.error(f"Translation not found: media={media_id}, language={lang_code}, user={user_id}")
				raise RuntimeError("Translation not found for requested language.")
		else:
			try:
				captions = Transcription.objects.select_related('media', 'owner')
				logger.debug(f"Transcription found: media={media_id}, language={lang_code}, user={user_id}")
			except Transcription.DoesNotExist:
				logger.error(f"Transcription not found: media={media_id}, language={lang_code}, user={user_id}")
				raise RuntimeError("Transcription not found for requested language.")
		
		enc, created = Encode.objects.get_or_create(
			media=media, 
			target_language=lang, 
			defaults={
				"status": Encode.Status.PENDING, 
				"owner": media.owner
			}
		)

		if created:
			logger.info(f"Created new Encode record: media={media_id}, language={lang_code}, user={user_id}")
		else:
			logger.debug(f"Using existing Encode: media={media_id}, language={lang_code}, user={user_id}")
		
		enc.status = Encode.Status.ENCODING
		enc.save(update_fields=["status"])
		logger.debug(f"Encode status updated: status={enc.status}, media={media_id}, language={lang_code}, user={user_id}")
		
		# Save encoded video in user's video folder
		# encode_dir = os.path.join(settings.MEDIA_ROOT, str(user_id), 'encodes')
		# encode_file = str(media_id) + '_' + lang_code + '.mp4'
		# encode_path = os.path.join(encode_dir, encode_file)
		# encode_path = Path(encode_path)
		
		# # Get source path: prefer file_path (absolute path), fallback to original_video_file.path
		# if media.file_path and os.path.exists(media.file_path):
		# 	src_media_path = media.file_path
		# elif media.media_file and os.path.exists(media.media_file.path):
		# 	src_media_path = media.media_file.path
		# else:
		# 	raise ValueError(f"No video file found: media={media_id}, path={media.file_path}, user={user_id}")
		
		# Get SRT file path from the saved transcription or translationfile
		# if lang_code == "en":
		# 	captions_dir = os.path.join(settings.MEDIA_ROOT, str(user_id), 'transcriptions')
		# 	captions_path = Path(captions_dir)
		# 	srt_file_path = captions_path / f"{media.id}_en.srt"
		# else:
		# 	captions_dir = os.path.join(settings.MEDIA_ROOT, str(user_id), 'translations')
		# 	captions_path = Path(captions_dir)
		# 	srt_file_path = captions_path / f"{media.id}_{lang_code}.srt"
		
		# Load segments
		if is_translation:
			segments = Translation.TranslationSegment.objects.filter(translation=captions.id)
		else:
			segments = Transcription.TranscriptionSegment.objects.filter(transcription=captions.id)

		# load segment into segment_data file in srt format in /tmp directory, with filename media_id_lang_code.srt
		srt_file_path = Path(f"/tmp/{media_id}_{lang_code}.srt")
		with open(srt_file_path, "w") as f:
			for segment in segments:
				f.write(f"{segment.idx}\n{format_ts(segment.start)} --> {format_ts(segment.end)}\n{segment.text}\n\n")
		
		logger.debug(f"Burning subtitles into video: media={media_id}, from path={src_media_path}, to path={encode_path}, language={lang_code}, srt={srt_file_path}, user={user_id}")
		try:
			started_at = timezone.now()

			# if is_subtitles:
			# 	encoded_path = ffmpeg.add_srt_into_video()
			# else:
			encoded_path = ffmpeg.burn_srt_into_video(str(media_id), str(media.media_file), str(srt_file_path), str(encode_path), lang_code, None)
			
			finished_at = timezone.now()
			runtime = round((finished_at - started_at).total_seconds(), 3)

			with open(encode_path, "rb") as f:
				enc.file_name.save(encode_path.name, File(f), save=False)
			
			enc.status = Encode.Status.COMPLETE
			enc.started_at = started_at
			enc.finished_at = finished_at
			enc.runtime = runtime
			enc.save(update_fields=["encoded_file", "status", "started_at", "finished_at", "runtime"])
			
			logger.info(f"Encode timing: start={start_time}, end={timezone.now()}")
			logger.info(f"Encoding completed successfully: media={media_id}, path={encode_path}, language={lang_code}, user={user_id}")
		except Exception as e:
			logger.error(f"Encoding failed: media={media_id}, path={encode_path}, language={lang_code}, user={user_id}, error='{e}'")
			enc.status = Encode.Status.FAILED
			enc.meta = {"error": str(e)}
			enc.save(update_fields=["status", "meta"])
			raise
		return str(encode_path.relative_to(settings.MEDIA_ROOT))
	except Media.DoesNotExist:
		logger.error(f"Media record not found: media={media_id}, user={user_id}")
		raise
	except Language.DoesNotExist:
		logger.error(f"Language not found: language={lang_code}")
		raise
	except Exception as e:
		logger.exception(f"Error in task encode_caption_task: media={media_id}, language={lang_code}, user={user_id}, error='{e}'")
		raise


@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_subtitle_task(self, media_id, lang_code, user_id):
	"""
	Add captions into video as subtitles.
	"""
	return True


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 10})
def calculate_checksum_task(self, encode_id):
	"""Calculate SHA256 checksum for encode file and update checksum_sha256 field"""
	logger.debug(f"Starting checksum calculation: encode={encode_id}")

	try:
		encode = Encode.objects.get(pk=encode_id)
		logger.debug(f"Encode record retrieved: encode{encode.id}, task=calculate_checksum_task, user={encode.owner.id}")
	except Encode.DoesNotExist:
		logger.error(f"Encode record not found: encode={encode_id}, task=calculate_checksum_task")
		raise

	# Get file path: prefer file_path (absolute path), fallback to media_file.path
	file_path = "None"
	if encode.file_path and encode.file_path.exists():
		file_path = encode.file_name.path
	else:
		logger.error(f"No media file found: encode={media.id}, task=calculate_checksum_task, path={file_path}, media_file={media.media_file}")
		raise ValueError(f"No media file found: encode={media.id}, task=calculate_checksum_task, path={file_path}, user={media.owner.id}")

	logger.debug(f"Calculating SHA256 checksum: encode={encode.id}, task=calculate_checksum_task, path={file_path}, user={encode.owner.id}")
	try:
		checksum = ""
		cmd = ["sha256sum", file_path]
		stdout = run_cmd(cmd)
		if stdout:
			checksum = stdout.split()[0]
			logger.debug(f"Encode checksum calculated: checksum={checksum}, task=calculate_checksum_task, encode={encode.id}, path={file_path}, user={encode.owner.id}")
			media.checksum_sha256 = checksum
			media.save(update_fields=["checksum_sha256"])
			logger.debug(f"Encode checksum updated: checksum={checksum}, task=calculate_checksum_task, encode={encode.id}, path={file_path}, user={encode.owner.id}")
			return checksum
		else:
			logger.error(f"No checksum calculated: encode={encode.id}, task=calculate_checksum_task, path={file_path}, user={encode.owner.id}")
			raise Exception(f"No checksum calculated: encode={encode.id}, task=calculate_checksum_task, path={file_path}, user={encode.owner.id}")
	except Exception as e:
		logger.exception(f"Error calculating checksum: encode{encode.id}, task=calculate_checksum_task, path={file_path}, error='{e}'")
		media.last_error = str(e)
		media.save(update_fields=["last_error"])
		return None
