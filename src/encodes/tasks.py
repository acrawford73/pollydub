import os
import uuid
import datetime
import logging
import io
import tempfile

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

logger = logging.getLogger('encodes')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



# All tasks use these retry parameters
class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


def create_srt_stringio(segments):
	"""
	Create SRT content in memory using StringIO.
	Args:
		segments: Queryset or iterator of segments with 'idx', 'start', 'end', 'text' fields
	Returns:
		io.StringIO object containing SRT-formatted content
	"""
	srt_io = io.StringIO()
	for segment in segments:
		srt_io.write(f"{segment['idx']}\n")
		srt_io.write(f"{format_ts(segment['start'])} --> {format_ts(segment['end'])}\n")
		srt_io.write(f"{segment['text']}\n\n")
	srt_io.seek(0)  # Reset to beginning for reading
	return srt_io


# @shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 1, "countdown": 10})
@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_caption_task(self, media_id, stt_type, caption_type, multi):
	""" Add captions by burning into the video stream. """
	try:
		media = Media.objects.get(pk=media_id)
	except Media.DoesNotExist:
		logger.error(f"Media not found: media={media_id}, task=encode_caption_task")
		raise RuntimeError("Media not found for requested ID.")

	# for logs
	media_id = media.id
	user_id = media.owner.id

	# Ignore if already running an encode on this media
	encode = Encode.objects.filter(media=media.id, stt_type=stt_type, caption_type=caption_type).only('id', 'status').first()
	if encode:
		if encode.status != Encode.Status.COMPLETE and media.status == Media.Status.ENCODING:
			logger.warning(f"Encode already in progress, skipping request: status={encode.status}, encode={encode.id}, media={media_id}, user={user_id}")
			return None

	logger.debug(f"Starting task encode_caption_task: caption_type={caption_type}, stt_type={stt_type}, media={media_id}, user={user_id}")

	if stt_type == Encode.SttType.TRANSCRIPTION:
		try:
			transcription = Transcription.objects.select_related('owner', 'original_language__font').get(media=media)
			segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx').values('idx', 'start', 'end', 'text')
			language = transcription.original_language
			language_code = language.language_code
			logger.debug(f"Transcription found: transcription={transcription.id}, media={media_id}, language={language_code}, user={user_id}")
		except Transcription.DoesNotExist:
			logger.error(f"Transcription not found: media={media_id}, user={user_id}")
			raise RuntimeError("Transcription not found for requested language.")
	else:
		try:
			translation = Translation.objects.select_related('owner', 'target_language__font').get(media=media)
			segments = TranslationSegment.objects.filter(translation=translation).order_by('idx').values('idx', 'start', 'end', 'text')
			language = translation.target_language
			language_code = language.language_code
			logger.debug(f"Translation found: translation={translation.id}, media={media_id}, language={language_code}, user={user_id}")
		except Translation.DoesNotExist:
			logger.error(f"Translation not found: media={media_id}, user={user_id}")
			raise RuntimeError("Translation not found for requested language.")

	media.status = Media.Status.ENCODING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, media={media_id}, language={language_code}, user={user_id}")

	# Save encoded video in user's video folder
	encode_dir = BASE_MEDIA_ROOT / str(user_id) / 'encodes'
	encode_dir.mkdir(parents=True, exist_ok=True)

	cap_type = 'hs' if caption_type == Encode.CaptionType.HARDSUB else 'ss'
	tr_type = 'tc' if stt_type == Encode.SttType.TRANSCRIPTION else 'tl'

	# Get the file extension from the source media
	src_media_ext = Path(media.media_file.path).suffix
	src_media_ext = src_media_ext.lower()

	# HardSub videos MUST be transcoded to MP4 format for caption burning
	# SoftSub videos retain the original file extension
	if caption_type == Encode.CaptionType.HARDSUB:
		src_media_ext = '.mp4'

	encode_file = f"{media.id}_{language_code}_{cap_type}_{tr_type}{src_media_ext}"

	encode_path = encode_dir / encode_file

	# Source media absolute path
	src_media_path = Path(media.media_file.path).resolve()

	# Check if same Encode record exists already and delete old video file before creating new video
	try:
		old_encode = Encode.objects.get(
			media=media,
			owner=media.owner,
			target_language=language,
			stt_type=stt_type,
			caption_type=caption_type
		)
		# Delete old video encode_file if it exists
		if old_encode.encode_file:
			try:
				old_encode_file_path = Path(old_encode.encode_file.path)
				if old_encode_file_path.exists():
					old_encode_file_path.unlink()
					logger.debug(f"Deleted old encode file: path={old_encode_file_path}, encode={old_encode.id}, media={media_id}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to delete old encode file: encode={old_encode.id}, media={media_id}, user={user_id}, error='{e}'")
	except Encode.DoesNotExist:
		pass  # No existing record, nothing to delete

	# Create SRT content in memory using StringIO
	srt_stringio = None
	try:
		srt_stringio = create_srt_stringio(segments)
		logger.debug(f"SRT content created in memory: media={media_id}, language={language_code}, user={user_id}")
		
		# Write SRT content to temporary file in /tmp (auto-deletes when context exits)
		with tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=True, suffix='.srt', dir='/tmp') as temp_srt_file:
			# Write StringIO content to temporary file
			temp_srt_file.write(srt_stringio.getvalue())
			temp_srt_file.flush()  # Ensure content is written before ffmpeg reads it
			temp_srt_path = temp_srt_file.name
			
			logger.debug(f"Temporary SRT file created in /tmp: path={temp_srt_path}, language={language_code}, media={media_id}, user={user_id}")
			
			# Close StringIO to free memory
			srt_stringio.close()
			srt_stringio = None
			
			started_at = timezone.now()
			
			if caption_type == Encode.CaptionType.HARDSUB:
				logger.debug(f"Burning captions into video: media={media_id}, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={temp_srt_path}, user={user_id}")
				encoded_abs_path = ffmpeg.burn_srt_into_video(media.id, user_id, src_media_path, temp_srt_path, str(encode_path), language_code, language.font.font_name)
			else:
				logger.debug(f"Inserting subtitles into video: media={media_id}, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={temp_srt_path}, user={user_id}")		
				encoded_abs_path = ffmpeg.insert_srt_into_video(media.id, user_id, src_media_path, temp_srt_path, str(encode_path), language_code, language.language_name_native)
			
			# Temp file auto-deletes when context manager exits
			logger.debug(f"Temporary SRT file will auto-delete: path={temp_srt_path}, media={media_id}, user={user_id}")
		
		# Process encoding results after temp file is deleted
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)
		
		try:
			# Create or update encode record!
			# The unique constraint allows same media+target_language with different stt_type or caption_type
			# If a record exists, it will be overwritten/updated instead of failing
			encode, created = Encode.objects.update_or_create(
			media=media,
			target_language=language,
			stt_type=stt_type,
			caption_type=caption_type,
			defaults={
				'owner': media.owner,
				'started_at': started_at,
				'finished_at': finished_at,
				'runtime': runtime,
			}
			)
			if created:
				logger.debug(f"Created new Encode record: encode={encode.id}, media={media_id}, language={language_code}, stt_type={stt_type}, caption_type={caption_type}, user={user_id}")
			else:
				logger.debug(f"Updated existing Encode record: encode={encode.id}, media={media_id}, language={language_code}, stt_type={stt_type}, caption_type={caption_type}, user={user_id}")

			# Convert absolute to relative path for saving to DB
			# encoded_rel_path = Path(encoded_abs_path).relative_to(BASE_MEDIA_ROOT)
			
			# encoded_filename = Path(encoded_abs_path).name
			encoded_filename = encode_path.name
			
			# Save the encoded file in DB
			with open(encoded_abs_path, 'rb') as f:
				encode.encode_file.save(encoded_filename, File(f), save=False) # saves to file system
				encode.save(update_fields=['encode_file']) # saves to DB

			try:
				# Use absolute path for metadata check
				is_valid, error_message, metadata = get_video_metadata(encoded_abs_path)
				
				if is_valid:
					encode.status = Encode.Status.COMPLETE
					encode.metadata = metadata or {}
					encode.save(update_fields=['status', 'metadata'])
					logger.debug(f"Encode status updated: status={encode.status}, encode={encode.id}, task=encode_caption_task, language={language_code}, media={media_id}, user={user_id}")
					logger.debug(f"Encode file saved in DB: encode={encode.id}, task=encode_caption_task, path={encoded_abs_path}, language={language_code}, media={media_id}, user={user_id}")

					media.status = Media.Status.READY
					media.save(update_fields=['status'])
					logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
				else:
					logger.error(f"Invalid encoded video: path={encoded_abs_path}, media={media_id}, user={user_id}, error='{error_message}'")
					
					media.status = Media.Status.FAILED
					media.last_error = error_message
					media.save(update_fields=['status', 'last_error'])
					logger.debug(f"Media status updated: status={media.status}, media={media_id}, user={user_id}")
					
					encode.status = Encode.Status.FAILED
					encode.last_error = error_message
					encode.save(update_fields=['status', 'last_error'])
					logger.debug(f"Encode status updated: status={encode.status}, media={media_id}, user={user_id}")
					raise RuntimeError(f"Invalid encoded video: path={encoded_abs_path}, media={media_id}, user={user_id}, error='{error_message}'")

			except Exception as e:
				logger.error(f"Failed to get metadata from encoded video: path={encode_path}, media={media_id}, user={user_id}")
				encode.status = Encode.Status.FAILED
				encode.last_error = str(e)
				encode.save(update_fields=['status', 'last_error'])
				logger.debug(f"Encode status updated: status={encode.status}, media={media_id}, user={user_id}")
				media.status = Media.Status.FAILED
				media.save(update_fields=['status'])
				logger.debug(f"Media status updated: status={media.status}, media={media_id}, user={user_id}")
				raise RuntimeError(f"Failed to get metadata from encoded video: path={encode_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

			# Delete the temporary encoded file, the file created prior to saving to DB
			encoded_abs_path.unlink()
			logger.debug(f"Temporary encoded file deleted: path={encoded_abs_path}, media={media_id}, user={user_id}")

			logger.info(f"Encoding completed successfully: runtime={runtime}s, task=encode_caption_task, path={encoded_abs_path}, media={media_id}, user={user_id}")
			return encode.id

		except Exception as e:
			logger.error(f"Error processing encoding results: media={media_id}, language={language_code}, user={user_id}, error='{e}'")
			media.status = Media.Status.FAILED
			media.last_error = str(e)
			media.save(update_fields=['status', 'last_error'])
			logger.error(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
			raise RuntimeError(f"Error processing encoding results: media={media_id}, language={language_code}, user={user_id}, error='{str(e)}'") from e

	except Exception as e:
		logger.error(f"Error creating temporary SRT file or encoding failed: media={media_id}, language={language_code}, user={user_id}, error='{e}'")
		if srt_stringio:
			srt_stringio.close()
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.error(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
		raise RuntimeError(f"Encoding failed: task=encode_caption_task, path={encode_path}, media={media_id}, user={user_id}")


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 2, "countdown": 10})
def calculate_checksum_task(self, encode_id):
	"""Calculate SHA256 checksum for encode file and update checksum_sha256 field"""
	try:
		encode = Encode.objects.select_related('owner', 'media').get(pk=encode_id)
		logger.debug(f"Starting checksum calculation: encode={encode.id}")
		logger.debug(f"Encode record retrieved: encode{encode.id}, task=calculate_checksum_task, user={encode.owner.id}")
	except Encode.DoesNotExist:
		logger.error(f"Encode record not found: encode={encode_id}, task=calculate_checksum_task")
		raise

	# Get file path: check if encode_file field has a value and the file exists
	encode_file = None
	if encode.encode_file and encode.encode_file.name:
		# Check if file exists on storage
		if os.path.exists(encode.encode_file.path):
			encode_file = encode.encode_file.path
		else:
			logger.error(f"Encode file not found on disk: encode={encode.id}, path={encode.encode_file.path}, user={encode.owner.id}")
			raise ValueError(f"Encode file not found on disk: encode={encode.id}, path={encode.encode_file.path}, user={encode.owner.id}")
	else:
		logger.error(f"No encode file found: encode={encode.id}, task=calculate_checksum_task, user={encode.owner.id}")
		raise ValueError(f"No encode file found: encode={encode.id}, task=calculate_checksum_task, user={encode.owner.id}")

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
