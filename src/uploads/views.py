import os
import json
import math
import logging
import re
import shutil
import uuid
from pathlib import Path

from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.core.cache import caches
from django.conf import settings
from django.core.files import File

from files.models import Media, MediaFormat
from .models import ChunkedUpload

from files.tasks import extract_audio_task, calculate_checksum_task

from transcriptions.tasks import transcribe_captions_task

from files.utils.ffmpeg import validate_video_file, validate_audio_file

logger = logging.getLogger('uploads')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)


# ============================================================================
# Chunked Upload Views - For Large Video File Uploads (up to 4GB)
# Implements pause/resume/cancel functionality following OWASP guidelines
# ============================================================================

class ChunkedUploadPageView(LoginRequiredMixin, TemplateView):
	"""
	Upload page with chunked upload UI.
	"""
	template_name = 'uploads/chunked_upload.html'
	
	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['max_file_size'] = 4 * 1024 * 1024 * 1024  # 4GB

		media_formats = MediaFormat.objects.all()

		# For display in UI
		# mp4 not .mp4
		ctx['allowed_video_extensions'] = allowed_video_extensions = [format.media_format for format in media_formats if format.media_type == Media.MediaType.VIDEO]
		ctx['allowed_audio_extensions'] = allowed_audio_extensions = [format.media_format for format in media_formats if format.media_type == Media.MediaType.AUDIO]
		# ctx['allowed_extensions'] = allowed_video_extensions + allowed_audio_extensions
		ctx['allowed_video_extensions_str'] = ', '.join(allowed_video_extensions)
		ctx['allowed_audio_extensions_str'] = ', '.join(allowed_audio_extensions)
		ctx['allowed_extensions'] = ','.join(allowed_video_extensions) + ',' + ','.join(allowed_audio_extensions)

		# For validation lists in javascript
		# .mp4 not mp4
		ctx['allowed_video_extensions_ext'] = allowed_video_extensions_ext = [format.media_extension for format in media_formats if format.media_type == Media.MediaType.VIDEO]
		ctx['allowed_audio_extensions_ext'] = allowed_audio_extensions_ext = [format.media_extension for format in media_formats if format.media_type == Media.MediaType.AUDIO]
		# ctx['allowed_extensions_ext'] = allowed_video_extensions_ext + allowed_audio_extensions_ext
		ctx['allowed_extensions_ext'] = ','.join(allowed_video_extensions_ext) + ',' + ','.join(allowed_audio_extensions_ext)

		# ctx['allowed_video_extensions'] = ['mp4', 'mov', 'qt', 'mkv']
		# ctx['allowed_audio_extensions'] = ['mp3', 'm4a', 'wav', 'ogg', 'flac']

		ctx['page_title'] = 'Upload Media'
		return ctx


class ChunkedUploadInitView(LoginRequiredMixin, View):
	"""
	Initialize a new chunked upload session.
	Returns upload_id and chunk configuration.
	"""
	
	def post(self, request):
		user_id = str(request.user.id)
		try:
			data = json.loads(request.body)
			file_name = data.get('file_name', '').strip()
			file_size = int(data.get('file_size', 0))
			file_type = data.get('file_type', '')
			chunk_size = int(data.get('chunk_size', 5242880))  # Default 5MB
			
			logger.debug(f"Initializing chunked upload: file='{file_name}', size={file_size}, chunk_size={chunk_size}, user={user_id}")
			
			# OWASP: Validate file name
			if not file_name:
				logger.warning(f"Upload initialization failed, filename is required: user={user_id}")
				return JsonResponse({'error': 'File name is required'}, status=400)
			
			# OWASP: Validate file size
			MAX_FILE_SIZE = settings.DATA_UPLOAD_MAX_MEMORY_SIZE
			if file_size <= 0 or file_size > MAX_FILE_SIZE:
				logger.warning(f"Upload initialization failed, invalid file size: size={file_size}, max={MAX_FILE_SIZE}, user={user_id}")
				return JsonResponse({'error': f'File size must be between 1 and {MAX_FILE_SIZE} bytes'}, status=400)
			
			# OWASP: Validate file extension
			file_ext = os.path.splitext(file_name)[1].lower()

			# Pull these from DB or cache instead of hardcoding
			media_formats = MediaFormat.objects.all()
			# Use use media_extension (.mp4 not mp4)
			ALLOWED_VIDEO_EXTENSIONS = {format.media_extension for format in media_formats if format.media_type == Media.MediaType.VIDEO}
			ALLOWED_AUDIO_EXTENSIONS = {format.media_extension for format in media_formats if format.media_type == Media.MediaType.AUDIO}
			ALLOWED_EXTENSIONS = ALLOWED_VIDEO_EXTENSIONS | ALLOWED_AUDIO_EXTENSIONS

			allowed_video = [format.media_format for format in media_formats if format.media_type == Media.MediaType.VIDEO]
			media_formats_video_str = ', '.join(allowed_video).upper()

			allowed_audio = [format.media_format for format in media_formats if format.media_type == Media.MediaType.AUDIO]
			media_formats_audio_str = ', '.join(allowed_audio).upper()

			# ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.mov', '.qt', '.mkv'}
			# ALLOWED_AUDIO_EXTENSIONS = {'.mp3', '.m4a', '.wav', '.ogg', '.flac'}
			# ALLOWED_EXTENSIONS = ALLOWED_VIDEO_EXTENSIONS | ALLOWED_AUDIO_EXTENSIONS

			if file_ext not in ALLOWED_EXTENSIONS:
				logger.warning(f"Upload initialization failed, invalid extension: extension={file_ext}, user={user_id}")
				return JsonResponse({'error': f'File extension={file_ext} is not allowed. Allowed video: {media_formats_video_str}. Allowed audio: {media_formats_audio_str}.'}, status=400)
			
			# Title is the file name, until the user changes it in the UI
			title = os.path.splitext(file_name)[0]
			title = re.sub(r'^[^a-zA-Z0-9 -]+', '', title)

			safe_filename = os.path.basename(file_name)			
			# Sanitize file name (OWASP: prevent path traversal)
			# Remove special characters from the beginning of the filename
			safe_filename = re.sub(r'^[^a-zA-Z0-9]+', '', safe_filename)
			safe_filename = ''.join(c for c in safe_filename if c.isalnum() or c in '._-')
			
			# Calculate total chunks
			total_chunks = math.ceil(file_size / chunk_size)
			
			# Create upload session
			upload_session = ChunkedUpload.objects.create(
				owner=request.user,
				title=title,
				file_name=safe_filename,
				file_size=file_size,
				file_type=file_type,
				file_extension=file_ext,
				chunk_size=chunk_size,
				total_chunks=total_chunks,
				status=ChunkedUpload.Status.INITIATED,
			)
			
			# Create temporary upload directory
			upload_dir = BASE_MEDIA_ROOT / 'uploads' / str(upload_session.id)
			upload_dir.mkdir(parents=True, exist_ok=True)
			logger.debug(f"Temporary upload directory created: path={upload_dir}, upload_id={upload_session.id}, user={user_id}")
			
			temp_file_path = upload_dir / safe_filename
			upload_session.temp_file_path = str(temp_file_path)
			upload_session.save()
			logger.debug(f"Temporary upload file: path={temp_file_path}, upload_id={upload_session.id}, user={user_id}")
			logger.info(f"Chunked upload initialized: path={temp_file_path}, total_chunks={total_chunks}, upload_id={upload_session.id}, user={user_id}")
			
			return JsonResponse({
				'upload_id': str(upload_session.id),
				'chunk_size': chunk_size,
				'total_chunks': total_chunks,
				'status': upload_session.status,
			})
			
		except (ValueError, KeyError) as e:
			logger.error(f"Invalid request data in ChunkedUploadInitView: upload_id={upload_id}, user={user_id}, error='{e}'")
			return JsonResponse({'error': f'Invalid request data: {str(e)}'}, status=400)
		except Exception as e:
			logger.exception(f"Server error in ChunkedUploadInitView: upload_id={upload_id}, user={user_id}, error='{e}'")
			return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


class ChunkedUploadView(LoginRequiredMixin, View):
	"""
	Upload a single chunk of the file.
	Supports resume functionality by checking uploaded bytes.
	"""
	
	def post(self, request, upload_id):
		user_id = str(request.user.id)
		# Validate upload_id is a valid UUID
		try:
			uuid_check = upload_id
			uuid.UUID(str(uuid_check))
		except (ValueError, TypeError):
			logger.warning(f"Invalid upload_id format in ChunkedUploadView: user={user_id}")
			return JsonResponse({'error': 'Invalid upload_id format'}, status=400)
		
		try:
			upload_session = get_object_or_404(ChunkedUpload, id=upload_id, owner=request.user)
			
			# Check if upload is already completed or cancelled
			if upload_session.status == ChunkedUpload.Status.COMPLETED:
				logger.warning(f"Upload chunk rejected: upload already completed, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Upload already completed'}, status=400)
			
			if upload_session.status == ChunkedUpload.Status.CANCELLED:
				logger.warning(f"Upload chunk rejected: upload was cancelled, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Upload was already cancelled'}, status=400)
			
			# Get chunk data
			chunk_number = int(request.POST.get('chunk_number', 0))
			chunk_data = request.FILES.get('chunk')
			
			if not chunk_data:
				logger.warning(f"Upload chunk failed: chunk data is required, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Chunk data is required'}, status=400)
			
			# Validate chunk number
			if chunk_number < 0 or chunk_number >= upload_session.total_chunks:
				logger.warning(f"Upload chunk failed: invalid chunk_number={chunk_number}, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Invalid chunk number'}, status=400)
			
			# Calculate expected position for this chunk
			expected_position = chunk_number * upload_session.chunk_size
			
			# Open file in append mode (supports resume)
			# Creates file from temp_file_path in ChunkedUploadInitView
			temp_file_path = Path(upload_session.temp_file_path)
			if not temp_file_path.parent.exists():
				temp_file_path.mkdir(parents=True, exist_ok=True)
				logger.debug(f"Temporary upload directory with file created: path={temp_file_path}, upload_id={upload_id}, user={user_id}")
			
			logger.debug(f"Appending chunk to file: path={temp_file_path}, expected_position={expected_position}, chunk_number={chunk_number}, upload_id={upload_id}, user={user_id}")
			
			# Write chunk to file at the correct position
			# Use 'r+b' mode to allow seeking and writing at specific positions
			# Create file if it doesn't exist, otherwise open for read/write
			mode = 'r+b' if temp_file_path.exists() else 'wb'
			chunk_bytes_written = 0
			with Path(temp_file_path).open(mode) as f:
				# Seek to the correct position (for resume support)
				f.seek(expected_position)
				# Write chunk data
				for chunk in chunk_data.chunks():
					bytes_written = f.write(chunk)
					chunk_bytes_written += bytes_written
				# Only flush periodically (every 5 chunks) or on last chunk
				# This reduces I/O overhead significantly
				is_last_chunk = (chunk_number == upload_session.total_chunks - 1)
				should_flush = (chunk_number % 5 == 0 or is_last_chunk)
				if should_flush:
					#f.flush()  # Ensure data is written to OS buffer
					# Only force disk sync on last chunk (os.fsync is very slow)
					if is_last_chunk:
						os.fsync(f.fileno())  # Force write to disk only on completion

			# Calculate bytes uploaded (track in memory instead of filesystem call)
			# Get cached progress or calculate from chunk position
			uploads_cache = caches['uploads']
			cache_key = f"chunked_upload:{upload_id}:progress"
			cached_progress = uploads_cache.get(cache_key, {})
			previous_bytes = cached_progress.get('bytes_uploaded', 0)
			# Calculate new bytes uploaded (position + chunk size, capped at file_size)
			bytes_uploaded = min(expected_position + chunk_bytes_written, upload_session.file_size)
			# Ensure we don't go backwards (for resume scenarios)
			bytes_uploaded = max(bytes_uploaded, previous_bytes)
			uploaded_chunks = max(upload_session.uploaded_chunks, chunk_number + 1)
			
			# Only update database periodically (every 25 chunks or on first/last chunk)
			# This reduces DB writes from ~800 to ~32 for a 4GB file (was ~80 with every 10)
			# For smaller files, still update on first and last chunk
			should_update_db = (chunk_number == 0 or 
								chunk_number % 25 == 0 or 
								chunk_number == upload_session.total_chunks - 1)
			
			if should_update_db:
				# Update database (infrequent writes)
				upload_session.status = ChunkedUpload.Status.UPLOADING
				upload_session.uploaded_chunks = uploaded_chunks
				upload_session.bytes_uploaded = bytes_uploaded
				upload_session.save(update_fields=['status', 'uploaded_chunks', 'bytes_uploaded', 'updated_at'])
				logger.debug(f"Upload status updated: status={upload_session.status}, uploaded_chunks={uploaded_chunks}, bytes_uploaded={bytes_uploaded}, upload_id={upload_id}, user={user_id}")
			else:
				# Just update status if this is the first chunk
				if chunk_number == 0:
					upload_session.status = ChunkedUpload.Status.UPLOADING
					upload_session.save(update_fields=['status', 'updated_at'])
					logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
			
			# Calculate progress percentage
			progress = int((bytes_uploaded / upload_session.file_size) * 100) if upload_session.file_size > 0 else 0
			
			# Store progress in Redis (fast, no DB hit)
			# Using dedicated 'uploads' cache (separate Redis database)
			# Key: chunked_upload:{upload_id}:progress
			# TTL: 24 hours (uploads should complete much faster)
			uploads_cache.set(cache_key, {
				'bytes_uploaded': bytes_uploaded,
				'uploaded_chunks': uploaded_chunks,
				'last_chunk': chunk_number,
				'updated_at': timezone.now().isoformat(),
				'progress': progress,
			}, timeout=86400)  # keep for 24 hours, until updated or cleaned
			logger.debug(f"Upload progress cached: bytes_uploaded={bytes_uploaded}, uploaded_chunks={uploaded_chunks}, progress={progress}%, upload_id={upload_id}, user={user_id}")

			# Log progress for every 10% or on last chunk (Example: 15 chunks, 0-14)
			if progress % 10 == 0 or chunk_number == upload_session.total_chunks - 1:
				logger.debug(f"Upload progress: progress={progress}%, chunk={uploaded_chunks}/{upload_session.total_chunks}, upload_id={upload_id}, user={user_id}")
			
			return JsonResponse({
				'chunk_number': chunk_number,
				'bytes_uploaded': bytes_uploaded,
				'progress': progress,
				'status': upload_session.status,
			})
			
		except (ValueError, KeyError) as e:
			logger.error(f"Invalid request data in ChunkedUploadView: upload_id={upload_id}, user={user_id}, error='{e}'")
			return JsonResponse({'error': f'Invalid request data: {str(e)}'}, status=400)
		except Exception as e:
			logger.exception(f"Server error in ChunkedUploadView: upload_id={upload_id}, user={user_id}, error='{e}'")
			return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


class ChunkedUploadStatusView(LoginRequiredMixin, View):
	"""
	Get the status of an upload session.
	Used for resume functionality.
	"""
	
	def get(self, request, upload_id):
		user_id = str(request.user.id)
		# Validate upload_id is a valid UUID
		try:
			uuid_check = upload_id
			uuid.UUID(str(uuid_check))
		except (ValueError, TypeError):
			logger.warning(f"Invalid upload_id format in ChunkedUploadStatusView: user={user_id}")
			return JsonResponse({'error': 'Invalid upload_id format'}, status=400)
		
		try:
			# Try to get progress from Redis first (fast)
			# Using dedicated 'uploads' cache (separate Redis database)
			uploads_cache = caches['uploads']
			cache_key = f"chunked_upload:{upload_id}:progress"
			progress_data = uploads_cache.get(cache_key)
			
			if progress_data:
				# Use cached progress data
				logger.debug(f"Upload progress retrieved from cache: {progress_data}, upload_id={upload_id}, user={user_id}")
				bytes_uploaded = progress_data.get('bytes_uploaded', 0)
				uploaded_chunks = progress_data.get('uploaded_chunks', 0)
				progress = progress_data.get('progress', 0)
			else:
				upload_session = get_object_or_404(ChunkedUpload, id=upload_id, owner=request.user)
				# Fallback: get actual file size and use DB data
				logger.debug(f"Upload progress not found in cache, using fallback: upload_id={upload_id}, user={user_id}")
				bytes_uploaded = 0

				temp_file_path = Path(upload_session.temp_file_path)
				if temp_file_path.exists():
					bytes_uploaded = temp_file_path.stat().st_size
				uploaded_chunks = upload_session.uploaded_chunks
				
				# Calculate progress
				progress = int((bytes_uploaded / upload_session.file_size) * 100) if upload_session.file_size > 0 else 0

				# Cache it for future requests
				progress_data = {
					'progress': progress,
					'bytes_uploaded': bytes_uploaded,
					'uploaded_chunks': uploaded_chunks,
					'last_chunk': uploaded_chunks - 1,
					'updated_at': timezone.now().isoformat(),
				}
				uploads_cache.set(cache_key, progress_data, timeout=86400)
				logger.debug(f"Upload progress cache updated: bytes_uploaded={bytes_uploaded}, uploaded_chunks={uploaded_chunks}, last_chunk={uploaded_chunks - 1}, upload_id={upload_id}, user={user_id}")
				
			return JsonResponse({
				'upload_id': str(upload_session.id),
				'file_name': str(upload_session.file_name),
				'file_size': upload_session.file_size,
				'bytes_uploaded': bytes_uploaded,
				'uploaded_chunks': uploaded_chunks,
				'total_chunks': upload_session.total_chunks,
				'progress': progress,
				'status': upload_session.status,
				'chunk_size': upload_session.chunk_size,
			})
			
		except Exception as e:
			logger.exception(f"Server error in ChunkedUploadStatusView: upload_id={upload_id}, user={user_id}, error='{e}'")
			return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


class ChunkedUploadCompleteView(LoginRequiredMixin, View):
	"""
	Complete the upload process:
	1. Verify file size matches expected size
	2. Validate video file using FFprobe
	3. Move file to final destination (MEDIA_ROOT + {user_id}/)
	4. Create Video or Audio record based on file extension
	"""
	
	def dispatch(self, request, *args, **kwargs):
		"""Override dispatch to log all requests to this view"""
		logger.debug(f"ChunkedUploadCompleteView dispatch: method={request.method}, path={request.path}, user={request.user.id if request.user.is_authenticated else 'anonymous'}, upload_id={kwargs.get('upload_id', 'N/A')}")
		return super().dispatch(request, *args, **kwargs)
	
	def post(self, request, upload_id):
		user_id = str(request.user.id)

		# Validate upload_id is a valid UUID
		try:
			uuid_check = upload_id
			uuid.UUID(str(uuid_check))
		except (ValueError, TypeError):
			logger.warning(f"Invalid upload_id format in ChunkedUploadCompleteView: user={user_id}")
			return JsonResponse({'error': 'Invalid upload_id format'}, status=400)
		
		logger.debug(f"ChunkedUploadCompleteView POST received: upload_id={upload_id}, path={request.path}, user={user_id}")
		try:
			logger.debug(f"Completing chunked upload: upload_id={upload_id}, user={user_id}")
			upload_session = get_object_or_404(ChunkedUpload, id=upload_id, owner=request.user)
			
			if upload_session.status == ChunkedUpload.Status.COMPLETED:
				logger.warning(f"Upload complete rejected: already completed, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Upload already completed'}, status=400)
				
			if upload_session.status == ChunkedUpload.Status.CANCELLED:
				logger.warning(f"Upload complete rejected: was cancelled, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Upload was already cancelled'}, status=400)
			
			temp_file_path = Path(upload_session.temp_file_path)
			
			# Verify file exists
			if not temp_file_path.exists():
				logger.error(f"Upload complete failed: file not found, path={temp_file_path}, upload_id={upload_id}, user={user_id}")
				upload_session.status = ChunkedUpload.Status.FAILED
				upload_session.save()
				logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Uploaded file not found'}, status=404)
			
			# Verify file size ? should be done on input check instead of here
			actual_size = temp_file_path.stat().st_size
			if actual_size != upload_session.file_size:
				logger.error(f"Upload complete failed: file size mismatch, expected size={upload_session.file_size}, got size={actual_size}, upload_id={upload_id}, user={user_id}")
				upload_session.status = ChunkedUpload.Status.FAILED
				upload_session.validation_error = f'File size mismatch: expected size={upload_session.file_size}, got size={actual_size}, upload_id={upload_id}, user={user_id}'
				upload_session.save()
				logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': f'File size mismatch: expected size={upload_session.file_size}, got size={actual_size}'}, status=400)
			
			# Determine media type from extension
			file_ext = upload_session.file_extension.lower()

			media_formats = MediaFormat.objects.filter(media_type=Media.MediaType.VIDEO)
			# Use use media_extension (.mp4 not mp4)
			ALLOWED_VIDEO_EXTENSIONS = [format.media_extension for format in media_formats]
			is_video = file_ext in ALLOWED_VIDEO_EXTENSIONS

			# ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.mov', '.qt', '.mkv'}
			# ALLOWED_AUDIO_EXTENSIONS = {'.mp3', '.m4a', '.wav', '.ogg', '.flac'}
			# is_video = file_ext in ALLOWED_VIDEO_EXTENSIONS
			# is_audio = file_ext in ALLOWED_AUDIO_EXTENSIONS

			# Validate file using FFprobe (OWASP: validate file content)
			# Get media metadata
			if is_video:
				logger.debug(f"Validating uploaded video file: path={temp_file_path}, upload_id={upload_id}, user={user_id}")
				is_valid, error_message, metadata = validate_video_file(temp_file_path)
				media_type = 'video'
			else:
				logger.debug(f"Validating uploaded audio file: path={temp_file_path}, upload_id={upload_id}, user={user_id}")
				is_valid, error_message, metadata = validate_audio_file(temp_file_path)
				media_type = 'audio'
			
			if not is_valid:
				logger.error(f"Upload complete failed, {media_type} validation failed: error='{error_message}', upload_id={upload_id}, user={user_id}")
				upload_session.status = ChunkedUpload.Status.FAILED
				upload_session.validation_error = error_message
				upload_session.save()
				logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
				# Delete invalid file
				try:
					temp_file_path.unlink(missing_ok=True)
					logger.debug(f"Deleted invalid {media_type} file: path={temp_file_path}, upload_id={upload_id}, user={user_id}")
				except Exception as e:
					logger.warning(f"Failed to delete invalid {media_type} file: path={temp_file_path}, user={user_id}, error='{e}'")
				return JsonResponse({'error': f'{media_type.capitalize()} file validation failed: {error_message}'}, status=400)
			
			upload_session.is_validated = True
			upload_session.metadata = metadata or {}
			logger.info(f"{media_type.capitalize()} file validation successful: path={temp_file_path}, metadata={metadata}, upload_id={upload_id}, user={user_id}")
			
			# Move file to final destination
			final_dir = BASE_MEDIA_ROOT / str(request.user.id) / 'original'
			final_dir.mkdir(parents=True, exist_ok=True)	
			logger.debug(f"Destination directory created: path={final_dir}, upload_id={upload_id}, user={user_id}")
			final_file_path = final_dir / upload_session.file_name
			
			# Handle file name conflicts: If already exists, add a counter value to the file name.
			if final_file_path.exists():
				base_name = final_file_path.stem
				ext = final_file_path.suffix
				counter = 1

				while final_file_path.exists():
					final_file_path = final_dir / f"{base_name}_{counter}{ext}"
					counter += 1
				logger.warning(f"File name conflict resolved: file={upload_session.file_name}, path={final_file_path}, upload_id={upload_id}, user={user_id}")

			# Move file to final location
			logger.debug(f"Moving {media_type} file: from={temp_file_path}, to={final_file_path}, upload_id={upload_id}, user={user_id}")
			try:
				shutil.move(temp_file_path, str(final_file_path))
				logger.debug(f"{media_type.capitalize()} file moved: from={temp_file_path}, to={final_file_path}, upload_id={upload_id}, user={user_id}")
			except Exception as e:
				# captures traceback, permissions, disk full, cross-device errors, etc.
				logger.exception(f"Failed to move {media_type} file: from={temp_file_path}, to={final_file_path}, upload_id={upload_id}, user={user_id}")
				upload_session.status = ChunkedUpload.Status.FAILED
				upload_session.validation_error = f'Failed to move {media_type} file to final location: {str(e)}'
				upload_session.save()
				return JsonResponse({'error': f'Failed to move {media_type} file to final location: {str(e)}'}, status=500)

			# shutil.move(temp_file_path, final_file_path)
			# if os.path.exists(final_file_path):
			# 	logger.debug(f"{media_type.capitalize()} file moved: from={temp_file_path}, to={final_file_path}, upload_id={upload_id}, user={user_id}")
			# else:
			# 	logger.error(f"Failed to move {media_type} file: from={temp_file_path}, to={final_file_path}, upload_id={upload_id}, user={user_id}")
			# 	upload_session.status = ChunkedUpload.Status.FAILED
			# 	upload_session.save()
			# 	return JsonResponse({'error': 'Failed to move file to final location'}, status=500)
			
			# Create Media record first to get the media_id
			# We'll use a temporary name, then rename the file after we have the ID
			with open(final_file_path, 'rb') as f:
				file_obj = File(f, name=upload_session.file_name)
				
				# Create Media record
				try:
					media_record = Media.objects.create(
						owner=request.user,
						title=upload_session.title,
						media_file=file_obj,
						file_name=str(final_file_path).split('/')[-1],
						file_path=str(final_file_path),
						file_size=upload_session.file_size,
						media_type=media_type,
						metadata=upload_session.metadata,
					)
					media_id = media_record.id
				except Exception as e:
					f.close()
					logger.exception(f"Failed to create Media record: upload_id={upload_id}, user={user_id}, error='{e}'")
					upload_session.status = ChunkedUpload.Status.FAILED
					upload_session.validation_error = f'Failed to create Media record: {str(e)}'
					upload_session.save()
					return JsonResponse({'error': f'Failed to create Media record: {str(e)}'}, status=500)

			logger.debug(f"Media record created: media={media_id}, upload_id={upload_id}, user={user_id}")

			# File handle is now closed, safe to rename
			# Rename final_file_path/file_name to media_record.id.ext
			# also strip out extra dots from the file extension
			new_file = str(media_id) + '.' + file_ext.lstrip('.')
			new_file_path = final_dir / new_file
			
			# ???
			# # Check if file still exists at final_file_path (Django might have moved it)
			# # If Django's FileField moved the file, check where it actually is
			# actual_file_path = str(final_file_path)
			# if is_video and media_record.media_file:
			# 	# Django might have moved the file, check the FileField's path
			# 	filefield_path = media_record.media_file.path if hasattr(media_record.media_file, 'path') else None
			# 	if filefield_path and os.path.exists(filefield_path) and filefield_path != str(final_file_path):
			# 		actual_file_path = filefield_path
			# 		logger.debug(f"FileField moved file to: {actual_file_path}, upload_id={upload_id}, user={user_id}")
			# elif not is_video and media_record.media_file:
			# 	# Django might have moved the file, check the FileField's path
			# 	filefield_path = media_record.media_file.path if hasattr(media_record.media_file, 'path') else None
			# 	if filefield_path and os.path.exists(filefield_path) and filefield_path != str(final_file_path):
			# 		actual_file_path = filefield_path
			# 		logger.debug(f"FileField moved file to: {actual_file_path}, upload_id={upload_id}, user={user_id}")
			
			# # Only rename if the file exists and is different from the target name
			# if os.path.exists(actual_file_path) and actual_file_path != str(new_file_path):
			# 	try:
			# 		os.rename(actual_file_path, str(new_file_path))
			# 		logger.debug(f"{media_type.capitalize()} file renamed: from={actual_file_path}, to={new_file_path}, upload_id={upload_id}, user={user_id}")
			# 		final_file_path = str(new_file_path)
			# 	except Exception as e:
			# 		logger.error(f"Failed to rename {media_type} file: from={actual_file_path}, to={new_file_path}, upload_id={upload_id}, user={user_id}, error='{e}'")
			# 		# Continue with actual path if rename fails
			# 		final_file_path = str(actual_file_path)
			# 		new_file_path = actual_file_path
			# else:
			# 	# File already has the correct name or doesn't exist
			# 	final_file_path = str(actual_file_path) if os.path.exists(actual_file_path) else str(final_file_path)
			# 	new_file_path = str(final_file_path)
			
			# Update media record with new file path and file name
			media_record.file_path = str(new_file_path)
			media_record.file_name = str(new_file_path).split('/')[-1]
			media_record.save(update_fields=['file_path', 'file_name'])
			logger.debug(f"Media record updated: media={media_id}, file_path={new_file_path}, file_name={os.path.basename(new_file_path)}, upload_id={upload_id}, user={user_id}")

			# Update upload session
			upload_session.status = ChunkedUpload.Status.COMPLETED
			upload_session.final_file_path = str(final_file_path)
			upload_session.completed_at = timezone.now()
			upload_session.bytes_uploaded = upload_session.file_size
			upload_session.uploaded_chunks = upload_session.total_chunks
			upload_session.save()
			logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
			
			# Clean up Redis cache (dedicated uploads cache)
			uploads_cache = caches['uploads']
			cache_key = f"chunked_upload:{upload_id}:progress"
			uploads_cache.delete(cache_key)
			logger.debug(f"Upload progress cache cleaned: cache_key={cache_key}, upload_id={upload_id}, user={user_id}")
			
			# Clean up temporary upload directory
			temp_dir = temp_file_path.parent
			try:
				if temp_dir.exists():
					shutil.rmtree(temp_dir)
					logger.debug(f"Temporary upload directory removed: path={temp_dir}, upload_id={upload_id}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to remove temporary upload directory: path={temp_dir}, upload_id={upload_id}, user={user_id}, error='{e}'")
			
			# COMPLETED UPLOAD!!!
			logger.info(f"Upload completed successfully: path={final_file_path}, upload_id={upload_id}, media={media_id}, user={user_id}")
			
			response_data = {
				'message': 'Upload completed successfully.',
				'upload_id': str(upload_session.id),
				'file_path': str(final_file_path),
				'media_id': str(media_id),
				'media_type': media_type,
			}

			#response_data['media_id'] = str(media_id)

			# TODO - send this to a chained task instead
			# Trigger media processing (audio extraction + transcription)

			# Update the checksum of the media file
			calculate_checksum_task.delay(media_id)
			logger.debug(f"Checksum calculation task queued: media={media_id}, path={final_file_path}, upload_id={upload_id}, user={user_id}")

			## Process the first few media pipeline tasks in a single task
			# Extract audio from media file
			# Detect the original language
			from celery import chain
			chain(extract_audio_task.s(media_id, user_id), transcribe_captions_task.si(media_id, user_id)).delay()
			# logger.debug(f"Media chained tasks queued: media={media_id}, user={user_id}")
			logger.debug(f"Transcription chained task queued: media={media_id}, user={user_id}")

			return JsonResponse(response_data)
		except Exception as e:
			logger.exception(f"Server error in ChunkedUploadCompleteView: upload_id={upload_id}, user={user_id}, error='{e}'")
			try:
				upload_session.status = ChunkedUpload.Status.FAILED
				upload_session.save()
				logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
			except:
				pass
			return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)


class ChunkedUploadCancelView(LoginRequiredMixin, View):
	"""
	Cancel an upload and delete the incomplete file.
	OWASP: Clean up incomplete uploads to prevent storage exhaustion.
	"""
	
	def post(self, request, upload_id):
		user_id = str(request.user.id)
		
		# try:
		# 	uuid_check = upload_id
		# 	uuid.UUID(str(uuid_check))
		# except (ValueError, TypeError):
		# 	logger.warning(f"Invalid upload_id format in ChunkedUploadCancelView: user={user_id}")
		# 	return JsonResponse({'error': 'Invalid upload_id format'}, status=400)
		
		logger.debug(f"Cancelling chunked upload: upload_id={upload_id}, user={user_id}")
		try:
			upload_session = get_object_or_404(ChunkedUpload, id=upload_id, owner=request.user)
			
			if upload_session.status == ChunkedUpload.Status.COMPLETED:
				logger.warning(f"Upload cancel rejected: already completed, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Cannot cancel, already completed upload.'}, status=400)

			if upload_session.status == ChunkedUpload.Status.CANCELLED:
				logger.warning(f"Upload cancel rejected: upload was cancelled, upload_id={upload_id}, user={user_id}")
				return JsonResponse({'error': 'Upload was already cancelled.'}, status=400)

			# Delete incomplete file
			temp_file_path = Path(upload_session.temp_file_path)
			if temp_file_path.exists():
				try:
					temp_file_path.unlink(missing_ok=True)
					logger.debug(f"Deleted incomplete upload file: path={temp_file_path}, upload_id={upload_id}, user={user_id}")
				except Exception as e:
					logger.warning(f"Failed to delete incomplete upload file: path={temp_file_path}, upload_id={upload_id}, user={user_id}, error='{e}'")
			
			# Clean up temporary directory
			temp_dir = temp_file_path.parent
			try: 
				if temp_dir.exists():
					shutil.rmtree(temp_dir)
					logger.debug(f"Temporary upload directory removed: path={temp_dir}, upload_id={upload_id}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to remove temporary upload directory: path={temp_dir}, upload_id={upload_id}, user={user_id}, error='{e}'")
			
			# Update status
			upload_session.status = ChunkedUpload.Status.CANCELLED
			upload_session.save()
			logger.debug(f"Upload status updated: status={upload_session.status}, upload_id={upload_id}, user={user_id}")
			
			# Clean up Redis cache (dedicated uploads cache)
			uploads_cache = caches['uploads']
			cache_key = f"chunked_upload:{upload_id}:progress"
			uploads_cache.delete(cache_key)
			logger.debug(f"Upload progress cache cleaned: cache_key={cache_key}, upload_id={upload_id}, user={user_id}")

			logger.info(f"Upload cancelled successfully: upload_id={upload_id}, user={user_id}")
			
			return JsonResponse({
				'message': 'Upload cancelled successfully',
				'upload_id': str(upload_session.id),
			})
			
		except Exception as e:
			logger.exception(f"Server error in ChunkedUploadCancelView: upload_id={upload_id}, user={user_id}, error='{e}'")
			return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)
