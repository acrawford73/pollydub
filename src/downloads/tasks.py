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

from files.models import Media

from files.utils.ffmpeg import run_cmd, ffprobe_duration, extract_audio_to_wav

# import yt-dlp

logger = logging.getLogger(__name__)

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 1, 'countdown': 10})
def download_task_ytdlp(self, download_url, user_id):





	return media_id
