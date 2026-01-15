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
from files.utils.ffmpeg import run_cmd, get_video_metadata

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



# All tasks use these retry parameters
class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


# @shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 1, "countdown": 10})
@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_caption_task(self, media_id, is_transcription, is_captions):
	""" Add captions by burning into the video stream. """
	try:
		media = Media.objects.get(pk=media_id)
	except Media.DoesNotExist:
		logger.error(f"Media not found: media={media_id}, task=encode_caption_task")
		raise RuntimeError("Media not found for requested ID.")

	media_id = media.id
	user_id = media.owner.id

	logger.debug(f"Starting task encode_caption_task: media={media_id}, user={user_id}")

	if is_transcription:
		try:
			transcription = Transcription.objects.select_related('owner', 'original_language').get(media=media_id)
			language_id = transcription.original_language.id
			language_code = transcription.original_language.language_code
			language_font = transcription.original_language.font.font_name
			logger.debug(f"Transcription found: media={media_id}, language={language_code}, user={user_id}")
		except Transcription.DoesNotExist:
			logger.error(f"Transcription not found: media={media_id}, user={user_id}")
			raise RuntimeError("Transcription not found for requested language.")
	else:
		try:
			translation = Translation.objects.select_related('owner', 'target_language').get(media=media_id)
			language_id = translation.target_language.id
			language_code = translation.target_language.language_code
			language_font = translation.target_language.font.font_name
			logger.debug(f"Translation found: media={media_id}, language={language_code}, user={user_id}")
		except Translation.DoesNotExist:
			logger.error(f"Translation not found: media={media_id}, user={user_id}")
			raise RuntimeError("Translation not found for requested language.")


	# enc.status = Encode.Status.ENCODING
	# enc.save(update_fields=["status"])
	# logger.debug(f"Encode status updated: status={enc.status}, media={media_id}, language={lang_code}, user={user_id}")
	
	media.status = Media.Status.ENCODING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, media={media_id}, language={language_code}, user={user_id}")
	
	# Save encoded video in user's video folder
	encode_dir = BASE_MEDIA_ROOT / str(user_id) / 'encodes'
	encode_dir.mkdir(parents=True, exist_ok=True)
	if is_captions:
		encode_file = str(media_id) + '_' + language_code + '_captions.mp4'
	else:
		encode_file = str(media_id) + '_' + language_code + '_subtitles.mp4'
	encode_path = encode_dir / encode_file
	encode_path = Path(encode_path)
	
	# # Get source path: prefer file_path (absolute path), fallback to original_video_file.path
	# if media.file_path and os.path.exists(media.file_path):
	# 	src_media_path = media.file_path
	# elif media.media_file and os.path.exists(media.media_file.path):
	# 	src_media_path = media.media_file.path
	# else:
	# 	raise ValueError(f"No video file found: media={media_id}, path={media.file_path}, user={user_id}")

	src_media_path = media.media_file.path

	# Load segments
	if is_transcription:
		segments = TranscriptionSegment.objects.filter(transcription_id=transcription.id).order_by('idx').values('idx', 'start', 'end', 'text')
	else:
		segments = TranslationSegment.objects.filter(translation_id=translation.id).order_by('idx').values('idx', 'start', 'end', 'text')

	# create temporary SRT file from segments
	srt_dir = BASE_MEDIA_ROOT / str(user_id) / 'encodes'
	srt_dir.mkdir(parents=True, exist_ok=True)
	if is_captions:
		srt_file = str(media_id) + '_' + language_code + '_captions.srt'
	else:
		srt_file = str(media_id) + '_' + language_code + '_subtitles.srt'
	srt_path = srt_dir / srt_file
	srt_path = Path(srt_path)

	# save the temporary SRT file
	# written as UTF-8 by default
	try:
		with open(srt_path, 'w') as f:
			for segment in segments:
				f.write(f"{segment['idx']}\n")
				f.write(f"{format_ts(segment['start'])} --> {format_ts(segment['end'])}\n")
				f.write(f"{segment['text']}\n\n")
			logger.debug(f"Temporary SRT file saved: path={srt_path}, media={media_id}, language={language_code}, user={user_id}")
	except Exception as e:
		logger.error(f"Error saving temporary SRT file: path={srt_path}, media={media_id}, language={language_code}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Error saving temporary SRT file: path={srt_path}, media={media_id}, language={language_code}, user={user_id}, error='{e}'") from e

	logger.debug(f"Burning captions into video: media={media_id}, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={srt_path}, user={user_id}")

	try:
		encoded_path = None
		started_at = timezone.now()
		
		if is_captions:
			encoded_path = ffmpeg.burn_srt_into_video(media_id, user_id, src_media_path, str(srt_path), str(encode_path), language_code, language_font)
		else:
			encoded_path = ffmpeg.insert_srt_into_video(media_id, user_id, src_media_path, str(srt_path), str(encode_path), language_code)
		
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

		if encoded_path is not None:
			# Create a new encode record!
			try:
				encode, created = Encode.objects.get_or_create(
					media=media,
					target_language=language_id,
					defaults={
						'owner': media.owner,
						'started_at': started_at,
						'finished_at': finished_at,
						'runtime': runtime,
					}
				)
			except Exception as e:
				logger.error(f"Failed to create Encode record: media={media_id}, language={language_id}, user={user_id}, error='{e}'")
				media.status = Media.Status.FAILED
				media.save(update_fields=['status'])
				logger.debug(f"Media status updated: status={media.status}, media={media_id}, language={language_id}, user={user_id}")
				raise RuntimeError(f"Failed to create Encode record: media={media_id}, language={language_id}, user={user_id}, error='{str(e)}'") from e

			if created:
				logger.debug(f"Created new Encode record: encode={encode.id}, media={media_id}, language={language_id}, user={user_id}")
			else:
				logger.debug(f"Using existing Encode record: encode={encode.id}, media={media_id}, language={language_id}, user={user_id}")

			# Save the encoded file in DB
			with open(encoded_path, 'rb') as f:
				encode.encode_file.save(Path(encoded_path).name, File(f), save=False)
			logger.info(f"Encode file saved in DB: encode={encode.id}, task=encode_caption_task, path={encoded_path}, language={language_code}, media={media_id}, user={user_id}")

			try:
				is_valid, error_message, metadata = get_video_metadata(encoded_path)
			
				if is_valid:
					encode.status = Encode.Status.COMPLETE
					encode.metadata = metadata or {}
					encode.save(update_fields=['status', 'metadata'])
				else:
					logger.error(f"Invalid encoded video: path={encoded_path}, media={media_id}, user={user_id}, error='{error_message}'")
					
					media.status = Media.Status.FAILED
					media.last_error = error_message
					media.save(update_fields=['status', 'last_error'])
					logger.debug(f"Media status updated: status={media.status}, media={media_id}, user={user_id}")
					
					encode.status = Encode.Status.FAILED
					encode.last_error = error_message
					encode.save(update_fields=['status', 'last_error'])
					logger.debug(f"Encode status updated: status={encode.status}, media={media_id}, user={user_id}")
					raise RuntimeError(f"Invalid encoded video: path={encoded_path}, media={media_id}, user={user_id}, error='{error_message}'")

			except Exception as e:
				logger.error(f"Failed to get metadata from encoded video: path={encoded_file}, media={media_id}, user={user_id}")
				encode.status = Encode.Status.FAILED
				encode.last_error = error_message
				encode.save(update_fields=['status', 'last_error'])
				logger.debug(f"Encode status updated: status={encode.status}, media={media_id}, user={user_id}")
				media.status = Media.Status.FAILED
				media.save(update_fields=['status'])
				logger.debug(f"Media status updated: status={media.status}, media={media_id}, user={user_id}")
				raise RuntimeError(f"Failed to get metadata from encoded video: path={encoded_file}, media={media_id}, user={user_id}, error='{str(e)}'") from e

			# Delete the temporary SRT file
			# srt_path.unlink()
			# logger.debug(f"Temporary SRT file deleted: path={srt_path}, media={media_id}, user={user_id}")

			# Delete the temporary encoded file
			# encoded_path.unlink()
			# logger.debug(f"Temporary encoded file deleted: path={encoded_path}, media={media_id}, user={user_id}")

			media.status = Media.Status.READY
			media.save(update_fields=['status'])
			logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")

			logger.debug(f"Encoding runtime: start={format_ts(started_at)}, finished={format_ts(finished_at)}, runtime={runtime}s, task=encode_caption_task, path={encode_path}, media={media_id}, user={user_id}")
			logger.info(f"Encoding completed successfully: runtime={runtime}s, task=encode_caption_task, path={encode_path}, media={media_id}, user={user_id}")
			return encoded_path

	except Exception as e:
		logger.error(f"Encoding failed: task=encode_caption_task, path={encode_path}, media={media_id}, user={user_id}, error='{e}'")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.error(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
		raise RuntimeError(f"Encoding failed: task=encode_caption_task, path={encode_path}, media={media_id}, user={user_id}")


@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_subtitle_task(self, media_id, language_id, language_code, user_id):
	"""
	Add captions into video as subtitles.
	"""
	logger.debug(f"Starting task encode_subtitle_task: media={media_id}, language={language_code}, user={user_id}")
	return True


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 10})
def calculate_checksum_task(self, encode_id):
	"""Calculate SHA256 checksum for encode file and update checksum_sha256 field"""
	logger.debug(f"Starting checksum calculation: encode={encode_id}")

	try:
		encode = Encode.objects.get(pk=encode_id).select_related('owner', 'media')
		logger.debug(f"Encode record retrieved: encode{encode.id}, task=calculate_checksum_task, user={encode.owner.id}")
	except Encode.DoesNotExist:
		logger.error(f"Encode record not found: encode={encode_id}, task=calculate_checksum_task")
		raise

	# Get file path: prefer file_path (absolute path), fallback to media_file.path
	encode_file = None
	if encode.encode_file and encode.encode_file.exists():
		encode_file = encode.encode_file.path
	else:
		logger.error(f"No encode file found: encode={encode.id}, task=calculate_checksum_task, path={encode_file}, user={encode.owner.id}")
		raise ValueError(f"No encode file found: encode={encode.id}, task=calculate_checksum_task, path={encode_file}, user={encode.owner.id}")

	logger.debug(f"Calculating SHA256 checksum: encode={encode.id}, task=calculate_checksum_task, path={encode_file}, user={encode.owner.id}")
	try:
		checksum = ""
		cmd = ["sha256sum", encode_file]
		stdout = run_cmd(cmd)
		if stdout:
			checksum = stdout.split()[0]
			logger.debug(f"Encode checksum calculated: checksum={checksum}, task=calculate_checksum_task, encode={encode.id}, path={encode_file}, user={encode.owner.id}")
			encode.checksum_sha256 = checksum
			encode.save(update_fields=["checksum_sha256"])
			logger.debug(f"Encode checksum updated: checksum={checksum}, task=calculate_checksum_task, encode={encode.id}, path={encode_file}, user={encode.owner.id}")
			return checksum
		else:
			logger.error(f"No checksum calculated: encode={encode.id}, task=calculate_checksum_task, path={encode_file}, user={encode.owner.id}")
			raise Exception(f"No checksum calculated: encode={encode.id}, task=calculate_checksum_task, path={encode_file}, user={encode.owner.id}")
	except Exception as e:
		logger.exception(f"Error calculating checksum: encode{encode.id}, task=calculate_checksum_task, path={encode_file}, error='{e}'")
		encode.status = Encode.Status.FAILED
		encode.last_error = str(e)
		encode.save(update_fields=["last_error"])
		return None
