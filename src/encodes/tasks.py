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
from transcriptions.models import Transcription
from translations.models import Translation

from files.utils.ffmpeg import burn_srt_into_video

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


#@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 1, "countdown": 10})
@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_burnedin_task(self, media_id, lang_code, user_id):
	start_time = timezone.now()
	logger.debug(f"Starting task encode_burnedin_task: media={media_id}, language={lang_code}, user={user_id}")
	try:
		media = Media.objects.get(pk=media_id)
		lang = Language.objects.get(code=lang_code)
		logger.debug(f"Media record retrieved: media={media_id}, language={lang_code}, user={user_id}")
		
		try:
			if lang_code == "en":
				cap = Transcription.objects.get(media=media, language="en", original_language=Transcription.OriginalLanguage.ORIGINAL_EN)
			else:
				cap = Transcription.objects.get(media=media, language=lang, original_language=Transcription.OriginalLanguage.TRANSLATION)
			logger.debug(f"Transcription found: media={media_id}, language={lang_code}, user={user_id}")
		except Transcription.DoesNotExist:
			logger.error(f"Transcription not found: media={media_id}, language={lang_code}, user={user_id}")
			raise RuntimeError("Transcription not found for requested language.")
		
		enc, created = Encode.objects.get_or_create(media=media, target_language=lang, defaults={"status": Encode.Status.PENDING, "owner": media.owner})
		if created:
			logger.info(f"Created new Encode record: media={media_id}, language={lang_code}, user={user_id}")
		else:
			logger.debug(f"Using existing Encode: media={media_id}, language={lang_code}, user={user_id}")
		
		enc.status = Encode.Status.ENCODING
		enc.save(update_fields=["status"])
		logger.debug(f"Encode status updated: status={enc.status}, media={media_id}, language={lang_code}, user={user_id}")
		
		# Save encoded video in user's video folder
		encode_dir = os.path.join(settings.MEDIA_ROOT, str(user_id), 'encodes')
		encode_file = str(media_id) + '_' + lang_code + '.mp4'
		encode_path = os.path.join(encode_dir, encode_file)
		encode_path = Path(encode_path)
		
		# Get source path: prefer file_path (absolute path), fallback to original_video_file.path
		if media.file_path and os.path.exists(media.file_path):
			src_media_path = media.file_path
		elif media.media_file and os.path.exists(media.media_file.path):
			src_media_path = media.media_file.path
		else:
			raise ValueError(f"No video file found: media={media_id}, path={media.file_path}, user={user_id}")
		
		# Get SRT file path from the saved transcription or translationfile
		if lang_code == "en":
			captions_dir = os.path.join(settings.MEDIA_ROOT, str(user_id), 'transcriptions')
			captions_path = Path(captions_dir)
			srt_file_path = captions_path / f"{media.id}_en.srt"
		else:
			captions_dir = os.path.join(settings.MEDIA_ROOT, str(user_id), 'translations')
			captions_path = Path(captions_dir)
			srt_file_path = captions_path / f"{media.id}_{lang_code}.srt"
		
		logger.debug(f"Burning subtitles into video: media={media_id}, from path={src_media_path}, to path={encode_path}, language={lang_code}, srt={srt_file_path}, user={user_id}")
		try:
			burn_srt_into_video(str(media_id), str(src_media_path), str(srt_file_path), str(encode_path), lang_code, None)
			with open(encode_path, "rb") as f:
				enc.output_file.save(encode_path.name, File(f), save=False)
			enc.status = Encode.Status.COMPLETE
			enc.save(update_fields=["encoded_file", "status"])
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
		logger.exception(f"Error in task encode_burnedin_task: media={media_id}, language={lang_code}, user={user_id}, error='{e}'")
		raise
