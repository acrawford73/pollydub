import os
import re
import shutil
import logging
from pathlib import Path

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from django.core.cache import cache
from django.core.files import File
from django.contrib.auth import get_user_model

from downloads.models import Download, DownloadPlatform
from files.models import Media, MediaFormat

from downloads.utils import determine_platform
from files.utils.ffmpeg import validate_video_file, validate_audio_file

import yt_dlp

logger = logging.getLogger('downloads')

User = get_user_model()

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)
CACHE_KEY_PROGRESS = 'download:{id}:progress'
CACHE_TTL = 86400


def _progress_hook_factory(download_id, download_obj):
	def progress_hook(d):
		if d.get('status') == 'finished':
			return
		downloaded = d.get('downloaded_bytes') or 0
		total = d.get('total_bytes')
		if total is None or total == 0:
			total = 1
		progress = min(100, int((downloaded / total) * 100))
		title = (d.get('info_dict') or {}).get('title') or ''
		data = {
			'bytes_downloaded': downloaded,
			'file_size': total,
			'progress': progress,
			'status': Download.Status.DOWNLOADING,
			'title': title[:512],
		}
		cache.set(CACHE_KEY_PROGRESS.format(id=download_id), data, CACHE_TTL)
		# Update DB periodically (every ~10% or on first update)
		try:
			prev = getattr(progress_hook, '_last_pct', -1)
			if progress - prev >= 10 or prev < 0:
				progress_hook._last_pct = progress
				download_obj.bytes_downloaded = downloaded
				download_obj.file_size = total
				if title:
					download_obj.title = title[:512]
				download_obj.save(update_fields=['bytes_downloaded', 'file_size', 'title', 'updated_at'])
		except Exception as e:
			logger.warning("Progress DB update failed: %s", e)

	return progress_hook


def _download_media_ytdlp(self, download_id, download_url, user_id, temp_dir):
	"""
	Download via yt-dlp, track progress in cache and DB.
	Returns (file_path, media_type, title, file_size, metadata dict) or raises.
	"""
	download = Download.objects.get(id=download_id, owner_id=user_id)
	# temp_dir = Path(temp_dir)
	# os.makedirs(temp_dir, exist_ok=True)
	outtmpl = os.path.join(str(temp_dir), '%(id)s.%(ext)s')
	hook = _progress_hook_factory(download_id, download)

	opts = {
		'outtmpl': outtmpl,
		'format': 'bestvideo+bestaudio/best',
		'progress_hooks': [hook],
		'quiet': True,
	}

	# Add cookie support to avoid bot detection
	# Priority: cookie file > browser cookies > none
	if hasattr(settings, 'YTDLP_COOKIE_FILE') and settings.YTDLP_COOKIE_FILE:
		cookie_file = Path(settings.YTDLP_COOKIE_FILE)
		if cookie_file.exists():
			opts['cookiefile'] = str(cookie_file)
			logger.info('Using cookie file: %s', cookie_file)
		else:
			logger.warning('Cookie file not found: %s', cookie_file)
	elif hasattr(settings, 'YTDLP_COOKIES_FROM_BROWSER') and settings.YTDLP_COOKIES_FROM_BROWSER:
		# Supported browsers: chrome, firefox, edge, opera, safari, brave, vivaldi
		browser = settings.YTDLP_COOKIES_FROM_BROWSER.lower()
		opts['cookiesfrombrowser'] = (browser,)
		logger.info('Using cookies from browser: %s', browser)

	result = {}

	def _finished_hook(d):
		if d.get('status') == 'finished':
			result['filename'] = d.get('filename')

	opts['progress_hooks'].append(_finished_hook)

	with yt_dlp.YoutubeDL(opts) as ydl:
		info = ydl.extract_info(download_url, download=True)
		if not info:
			raise ValueError('yt-dlp returned no info')

	path = result.get('filename')
	if not path or not os.path.isfile(path):
		# Fallback: single file in temp_dir
		files = list(Path(temp_dir).glob('*'))
		if not files:
			raise ValueError('yt-dlp did not produce a file')
		path = str(files[0])

	title = (info.get('title') or '').strip() or Path(path).stem
	title = re.sub(r'[^\w\s\-\.]', '', title)[:512] or 'download'
	ext = Path(path).suffix.lower()
	file_size = os.path.getsize(path)

	video_exts = [f.media_extension for f in MediaFormat.objects.filter(media_type=Media.MediaType.VIDEO)]
	is_video = ext in video_exts
	media_type = 'video' if is_video else 'audio'

	metadata = {
		'duration': info.get('duration'),
		'uploader': info.get('uploader'),
		'format_id': info.get('format_id'),
	}
	return Path(path), media_type, title, file_size, metadata


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 1, 'countdown': 10})
def download_task_ytdlp(self, download_id, user_id):
	download_id = str(download_id)
	user_id = int(user_id)

	download = Download.objects.get(id=download_id, owner_id=user_id)
	download_url = download.download_url

	platform = determine_platform(download_url)
	if platform is None:
		download.status = Download.Status.WARNING
		download.last_error = 'Platform not found'
		download.save(update_fields=['status', 'last_error'])

	download.status = Download.Status.DOWNLOADING
	download.save(update_fields=['status', 'updated_at'])

	cache.set(CACHE_KEY_PROGRESS.format(id=download_id), {
		'bytes_downloaded': 0,
		'file_size': 0,
		'progress': 0,
		'status': Download.Status.DOWNLOADING,
		'title': '',
	}, CACHE_TTL)

	temp_dir = BASE_MEDIA_ROOT / str(user_id) / 'downloads' / str(download_id)
	temp_dir.mkdir(parents=True, exist_ok=True)

	started = timezone.now()
	last_error = None
	media_record = None

	try:
		file_path, media_type, title, file_size, ydl_meta = _download_media_ytdlp(self,download_id, download_url, user_id, temp_dir)
		download.title = title
		download.bytes_downloaded = file_size
		download.file_size = file_size
		download.save(update_fields=['title', 'bytes_downloaded', 'file_size', 'updated_at'])

		# Validate
		if media_type == 'video':
			valid, err, meta = validate_video_file(file_path)
		else:
			valid, err, meta = validate_audio_file(file_path)

		if not valid:
			download.status = Download.Status.FAILED
			download.is_validated = False
			download.validation_error = err
			download.last_error = err
			download.save(update_fields=['status', 'is_validated', 'validation_error', 'last_error', 'updated_at'])
			try:
				file_path.unlink(missing_ok=True)
			except Exception:
				pass
			cache.delete(CACHE_KEY_PROGRESS.format(id=download_id))
			return

		metadata = meta or {}
		metadata.update(ydl_meta)

		# Move to final location
		final_dir = BASE_MEDIA_ROOT / str(user_id) / 'original'
		final_dir.mkdir(parents=True, exist_ok=True)
		ext = file_path.suffix
		safe_title = re.sub(r'[^\w\s\-\.]', '', title)[:200].strip() or 'download'
		fname = f'{safe_title}{ext}'
		final_path = final_dir / fname
		counter = 1
		while final_path.exists():
			final_path = final_dir / f'{safe_title}_{counter}{ext}'
			counter += 1

		shutil.move(str(file_path), str(final_path))

		with open(final_path, 'rb') as f:
			file_obj = File(f, name=final_path.name)
			media_record = Media.objects.create(
				owner_id=user_id,
				title=title,
				media_file=file_obj,
				file_name=final_path.name,
				file_path=str(final_path),
				file_size=file_size,
				media_type=media_type,
				metadata=metadata,
			)

		download.status = Download.Status.COMPLETED
		download.completed_at = timezone.now()
		download.runtime = round((download.completed_at - started).total_seconds(), 3)
		download.is_validated = True
		download.metadata = metadata
		download.media_type = media_type
		download.save(update_fields=[
			'status', 'completed_at', 'runtime', 'is_validated', 'metadata', 'media_type', 'updated_at'
		])

		cache.set(CACHE_KEY_PROGRESS.format(id=download_id), {
			'bytes_downloaded': file_size,
			'file_size': file_size,
			'progress': 100,
			'status': Download.Status.COMPLETED,
			'title': title,
		}, CACHE_TTL)
		logger.info('Download completed: download=%s, media=%s, user=%s', download_id, media_record.id, user_id)

	except Exception as e:
		last_error = str(e)
		logger.exception('Download failed: download=%s, user=%s, error=%s', download_id, user_id, e)
		download.status = Download.Status.FAILED
		download.last_error = last_error
		download.save(update_fields=['status', 'last_error', 'updated_at'])
		cache.set(CACHE_KEY_PROGRESS.format(id=download_id), {
			'status': Download.Status.FAILED,
			'error': last_error,
		}, CACHE_TTL)
		try:
			for p in Path(temp_dir).glob('*'):
				p.unlink(missing_ok=True)
		except Exception:
			pass
		raise
