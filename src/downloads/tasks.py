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

from downloads.models import Download, Platform
from files.models import Media

from files.utils.ffmpeg import run_cmd, ffprobe_duration, extract_audio_to_wav

import yt_dlp as ytdlp

logger = logging.getLogger('downloads')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 1, 'countdown': 10})
def download_task_ytdlp(self, download_url, user_id):

	# Initiate download record
	try:
		download = Download.objects.create(download_url=download_url, owner=User.objects.get(id=user_id))
		logger.debug("Download record created: download=%s, url=%s, user=%s", download.id, download_url, user_id)
		download.save()
	except Exception as e:
		logger.error("Download record creation failed: url=%s, user=%s, error=%s", download_url, user_id, e)
		raise ValueError(f"Download record creation failed: url={download_url}, user={user_id}, error={e}")

	# Determine with platform the media is being downloaded from
	platform = determine_platform(download_url)

	# If the platform is not found, try it anyway...
	if platform is None:
		logger.error("Platform not found: url=%s", download_url)
		download.status = Download.Status.WARNING
		download.last_error = "Platform not found"
		download.save(update_fields=['status', 'last_error'])
	
	# Download media using yt-dlp
	download.status = Download.Status.DOWNLOADING
	download.save(update_fields=['status'])
	logger.debug("Download record status updated: status=%s, download=%s", download.status, download.id)

	try:
		started_at = timezone.now()
		media_file, media_type = download_media_ytdlp(download_url, platform)
		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

		download.media_file = media.file
		download.media_type = media.type

		# Use ffprobe to get metadata as dict
		metadata = ffprobe_metadata(media.file)
		download.metadata = media.metadata

		download.status = Download.Status.COMPLETED
		download.started_at = started_at
		download.finished_at = finished_at
		download.runtime = runtime
		download.save(update_fields=['status', 'media_file', 'media_type', 'metadata', 'started_at', 'finished_at', 'runtime'])
		logger.debug("Download record status updated: status=%s, download=%s", download.status, download.id)
		logger.info("Download media saved to Media model: media=%s, download=%s", media.id, download.id)
		logger.info("Download completed: download=%s, url=%s, user=%s", download.id, download_url, user_id)
	except Exception as e:
		# Update download record with error
		download.status = Download.Status.FAILED
		download.last_error = str(e)
		download.save(update_fields=['status', 'last_error'])
		logger.error("Download failed: download=%s, url=%s, user=%s, error=%s", download.id, download_url, user_id, e)
		raise
