import os, json, subprocess, shlex
import logging
from django.conf import settings
from pathlib import Path
import tempfile

from files.models import Media, MediaFormat

logger = logging.getLogger('files')


def run_cmd(cmd, env=None):
	"""Run shell command; raise on error and return stdout.
	Args:
		cmd: Either a string command or a list of command arguments
		env: Optional environment variables dict
	"""
	# Handle both string and list commands
	if isinstance(cmd, str):
		args = shlex.split(cmd)
	else:
		args = cmd
	
	logger.debug(f"Running command: command='{' '.join(args) if isinstance(args, list) else args}'")
	proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
	if proc.returncode != 0:
		logger.error(f"Command failed: command='{cmd}'\nstdout: '{proc.stdout}'\nstderr: '{proc.stderr}'")
		raise RuntimeError(f"Command failed: command='{cmd}'\nstdout: '{proc.stdout}'\nstderr: '{proc.stderr}'")
	logger.debug(f"Command completed successfully: command='{cmd}'")
	return proc.stdout


def probe(path):
	logger.debug(f"FFMPEG probing video file: path={path}")
	cmd = [
		settings.FFPROBE_BIN, 
		"-v", "quiet", 
		"-print_format", "json", 
		"-show_format", "-show_streams", 
		path
	]
	try:
		out = run_cmd(cmd)
	except RuntimeError as e:
		logger.error(f"Failed to probe video: path={path}, error='{e}'")
		raise RuntimeError(f"Failed to probe video: path={path}, error='{str(e)}'") from e

	try:
		probe_data = json.loads(out)
		logger.debug(f"Successfully probed video: path={path}")
		return probe_data
	except json.JSONDecodeError as e:
		logger.error(f"Failed to parse ffprobe JSON output: path={path}, error='{e}'")
		raise RuntimeError(f"Failed to parse ffprobe JSON output: path={path}, error='{str(e)}'") from e


def ffprobe_duration(media_file: Path, media_id: str) -> float:
	"""Return duration in seconds (used for sanity checks)."""
	logger.debug(f"Getting duration: media={media_id}, path={media_file}")
	cmd = [
		"ffprobe",
		"-v", "error", "-show_entries", "format=duration",
		"-of", "default=noprint_wrappers=1:nokey=1",
		str(media_file),
	]
	try:
		out = run_cmd(cmd)
		duration = round(float(out.strip()), 3)
		logger.debug(f"Media duration={duration}, media={media_id}, path={media_file}")
		return duration
	except RuntimeError as e:
		logger.error(f"Failed to get duration: media={media_id}, path={media_file}, error='{e}'")
		raise RuntimeError(f"Failed to get duration: media={media_id}, path={media_file}, error='{str(e)}'") from e


def extract_audio_segment(src_path, out_path, duration):
	logger.debug(f"Extracting audio segment: from path={src_path}, to path={out_path}, duration={duration}")
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", src_path,
		"-t", str(duration),
		"-ac", "1",
		"-ar", "16000",
		"-c:a", "pcm_s16le",
		"-vn",
		out_path,
	]
	try:
		run_cmd(cmd)
		logger.info(f"Successfully extracted audio segment: from path={src_path}, to path={out_path}, duration={duration}")
		return out_path
	except RuntimeError as e:
		logger.error(f"Failed to extract audio segment: from path={src_path}, to path={out_path}, duration={duration}, error='{e}'")
		raise RuntimeError(f"Audio segment extraction failed: from path={src_path}, to path={out_path}, duration={duration}, error='{str(e)}'") from e


def find_audio_snr(src_path, media_id, user_id):
	logger.debug(f"Finding audio SNR: path={src_path}, media={media_id}, user={user_id}")
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", src_path,
		"-af", "volumedetect",
	]

	try:
		out = run_cmd(cmd)
		logger.debug(f"Audio SNR: {out}dB, path={src_path}, media={media_id}, user={user_id}")
		return out
	except RuntimeError as e:
		logger.error(f"Failed to find SNR: path={src_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to find SNR: path={src_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def apply_audio_noise_reduction(src_path, out_path, media_id, user_id):
	logger.debug(f"Applying noise reduction: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}")
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", src_path,
		"-af", "noisereduce=nr=0.005:nf=10:nm=0.01:aa=0.01",
		out_path,
	]
	
	try:
		run_cmd(cmd)
		logger.info(f"Successfully applied audio noise reduction: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}")
		return out_path
	except RuntimeError as e:
		logger.error(f"Failed to apply noise reduction on audio: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Noise reduction failed: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e
	except Exception as e:
		logger.error(f"Failed to apply noise reduction on audio: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Noise reduction failed: from path={src_path}, to path={out_path}, user={user_id}, error='{str(e)}'") from e


def extract_audio_to_wav(src_path, out_path, media_id, user_id):
	# Ideal for Whisper: WAV, PCM 16 bit, 16 kHz, Mono
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", src_path,
		"-ac", "1",
		"-ar", "16000",
		"-c:a", "pcm_s16le",
		"-vn",  # this is to remove video stream, ignored if audio only
		"-threads", str(settings.FFMPEG_THREADS),
		out_path,
	]
	try:
		run_cmd(cmd)
		logger.info(f"Successfully extracted audio: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}")
		return out_path
	except RuntimeError as e:
		logger.error(f"Failed to extract audio: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Audio extraction failed: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def get_video_metadata(file_path):
	logger.debug(f"Getting video metadata: path={file_path}")

	file_path = Path(file_path)

	try:
		# Check file exists and is readable
		if not file_path.exists():
			logger.error(f"File does not exist: path={file_path}")
			return False, "File does not exist", None

		if not os.access(str(file_path), os.R_OK):
			logger.error(f"File is not readable: path={file_path}")
			return False, "File is not readable", None

		# Use FFprobe to extract metadata
		try:
			probe_data = probe(str(file_path))
		except RuntimeError as e:
			logger.error(f"FFprobe validation failed: path={file_path}, error='{e}'")
			return False, f"FFprobe validation failed: {str(e)}", None
		except json.JSONDecodeError as e:
			logger.error(f"FFprobe returned invalid JSON: path={file_path}, error='{e}'")
			return False, "FFprobe returned invalid JSON. File may be corrupted.", None
		
		# Check if file has format information
		if 'format' not in probe_data:
			logger.error(f"Invalid video file, no format information: path={file_path}")
			return False, "Invalid video file, no format information.", None
		
		format_info = probe_data.get('format', {})
		format_name = format_info.get('format_name', '').lower()
		
		# Check if file has video streams
		streams = probe_data.get('streams', [])
		video_streams = [s for s in streams if s.get('codec_type') == 'video']
		
		if not video_streams:
			logger.error(f"File does not contain any video streams: path={file_path}")
			return False, "File does not contain any video streams", None
		
		# Get video codec information
		video_stream = video_streams[0]
		codec_name = video_stream.get('codec_name', '')
		codec_type = video_stream.get('codec_type', '')

		if codec_type != 'video':
			logger.error(f"Primary elementary stream does not contain video: path={file_path}")
			return False, "Primary elementary stream does not contain video", None

		# Extract metadata
		metadata = {
			'format_name': format_info.get('format_name', ''),
			'format_long_name': format_info.get('format_long_name', ''),
			'duration': float(format_info.get('duration', 0)),
			'size': int(format_info.get('size', 0)),
			'bit_rate': int(format_info.get('bit_rate', 0)),
			'video_codec': codec_name,
			'video_codec_long_name': video_stream.get('codec_long_name', ''),
			'width': int(video_stream.get('width', 0)),
			'height': int(video_stream.get('height', 0)),
			'has_audio': any(s.get('codec_type') == 'audio' for s in streams),
		}

		logger.info(f"Video file validated successfully: path={file_path}, format='{metadata['format_name']}', codec={metadata['video_codec']}, duration={metadata['duration']}s)")
		return True, None, metadata		
	
	except Exception as e:
		logger.exception(f"Validation error: path={file_path}, error='{e}'")
		return False, f"Validation error: {str(e)}", None


def validate_video_file(file_path):
	"""
	Validate that the file is a valid video file using FFprobe.
	Checks format, codec, and ensures it's actually a video file.
	Returns tuple: (is_valid, error_message, metadata)
	
	Following OWASP guidelines:
	- Verify file is actually a video file (not just extension)
	- Check file format
	- Verify codec information
	"""
	media_formats = MediaFormat.objects.filter(media_type=Media.MediaType.VIDEO)

	# validation with .ext
	allowed_video_extensions_ext = [format.media_extension for format in media_formats]
	ALLOWED_EXTENSIONS = allowed_video_extensions_ext
	
	# display with no ext
	allowed_video_extensions = [format.media_format for format in media_formats]
	allowed_video_extensions_str = ', '.join(allowed_video_extensions).upper()

	# ALLOWED_MIME_TYPES = {'video/mp4', 'video/quicktime', 'video/x-matroska', 'video/mp4v-es', 'video/x-m4v'}
	
	file_path = Path(file_path)

	try:
		logger.debug(f"Validating video: path={file_path}")
		# Check file exists and is readable
		if not file_path.exists():
			logger.error(f"File does not exist: path={file_path}")
			return False, "File does not exist", None
		
		if not os.access(str(file_path), os.R_OK):
			logger.error(f"File is not readable: path={file_path}")
			return False, "File is not readable", None
		
		# Get file extension
		file_ext = file_path.suffix.lower()
		if file_ext not in ALLOWED_EXTENSIONS:
			logger.warning(f"File extension '{file_ext}' is not allowed: path={file_path}")
			return False, f"File extension '{file_ext}' is not allowed. Allowed: {allowed_video_extensions_str}.", None
		
		# Use FFprobe to validate file format and extract metadata
		try:
			probe_data = probe(str(file_path))
		except RuntimeError as e:
			logger.error(f"FFprobe validation failed: path={file_path}, error='{e}'")
			return False, f"FFprobe validation failed: {str(e)}", None
		except json.JSONDecodeError as e:
			logger.error(f"FFprobe returned invalid JSON: path={file_path}, error='{e}'")
			return False, "FFprobe returned invalid JSON. File may be corrupted.", None
		
		# Check if file has format information
		if 'format' not in probe_data:
			logger.error(f"Invalid video file, no format information: path={file_path}")
			return False, "Invalid video file, no format information.", None
		
		format_info = probe_data.get('format', {})
		format_name = format_info.get('format_name', '').lower()
		
		# Check if it's a valid video format
		valid_formats = ['mp4', 'mov', 'quicktime', 'matroska', 'mkv']
		if not any(fmt in format_name for fmt in valid_formats):
			logger.error(f"Invalid video format detected: format={format_name}, path={file_path}")
			return False, f"Invalid video format detected: format={format_name}", None
		
		# Check if file has video streams
		streams = probe_data.get('streams', [])
		video_streams = [s for s in streams if s.get('codec_type') == 'video']
		
		if not video_streams:
			logger.error(f"File does not contain any video streams: path={file_path}")
			return False, "File does not contain any video streams", None
		
		# Get video codec information
		video_stream = video_streams[0]
		codec_name = video_stream.get('codec_name', '')
		codec_type = video_stream.get('codec_type', '')

		if codec_type != 'video':
			logger.error(f"Primary stream is not a video stream: path={file_path}")
			return False, "Primary stream is not a video stream", None

		# Extract metadata
		metadata = {
			'format_name': format_info.get('format_name', ''),
			'format_long_name': format_info.get('format_long_name', ''),
			'duration': float(format_info.get('duration', 0)),
			'size': int(format_info.get('size', 0)),
			'bit_rate': int(format_info.get('bit_rate', 0)),
			'video_codec': codec_name,
			'video_codec_long_name': video_stream.get('codec_long_name', ''),
			'width': int(video_stream.get('width', 0)),
			'height': int(video_stream.get('height', 0)),
			'has_audio': any(s.get('codec_type') == 'audio' for s in streams),
		}

		logger.info(f"Video file validated successfully: path={file_path}, format='{metadata['format_name']}', codec={metadata['video_codec']}, duration={metadata['duration']}s)")
		return True, None, metadata
		
	except Exception as e:
		logger.exception(f"Validation error: path={file_path}, error='{e}'")
		return False, f"Validation error: {str(e)}", None


def validate_audio_file(file_path):
	"""
	Validate that the file is a valid audio file using FFprobe.
	Checks format, codec, and ensures it's actually an audio file.
	Returns tuple: (is_valid, error_message, metadata)
	
	Following OWASP guidelines:
	- Verify file is actually an audio file (not just extension)
	- Check file format
	- Verify codec information
	"""
	media_formats = MediaFormat.objects.filter(media_type=Media.MediaType.AUDIO)

	# validation with .ext
	allowed_audio_extensions_ext = [format.media_extension for format in media_formats]
	ALLOWED_EXTENSIONS = allowed_audio_extensions_ext
	
	# display with no ext
	allowed_audio_extensions = [format.media_format for format in media_formats]
	allowed_audio_extensions_str = ', '.join(allowed_audio_extensions).upper()

	# ALLOWED_MIME_TYPES = {'audio/mp3', 'audio/mpeg', 'audio/m4a', 'audio/wav', 'audio/ogg', 'audio/vorbis', 'audio/x-wav', 'audio/flac'}
	
	file_path = Path(file_path)

	try:
		logger.debug(f"Validating audio: path={file_path}")
		# Check file exists and is readable
		if not file_path.exists():
			logger.error(f"File does not exist: path={file_path}")
			return False, "File does not exist", None
		
		if not os.access(str(file_path), os.R_OK):
			logger.error(f"File is not readable: path={file_path}")
			return False, "File is not readable", None
		
		# Get file extension
		file_ext = file_path.suffix.lower()
		if file_ext not in ALLOWED_EXTENSIONS:
			logger.warning(f"File extension '{file_ext}' is not allowed: path={file_path}")
			return False, f"File extension '{file_ext}' is not allowed. Allowed: {allowed_audio_extensions_str}.", None
		
		# Use FFprobe to validate file format and extract metadata
		try:
			probe_data = probe(str(file_path))
		except RuntimeError as e:
			logger.error(f"FFprobe validation failed: path={file_path}, error='{e}'")
			return False, f"FFprobe validation failed: {str(e)}", None
		except json.JSONDecodeError as e:
			logger.error(f"FFprobe returned invalid JSON: path={file_path}, error='{e}'")
			return False, "FFprobe returned invalid JSON. File may be corrupted.", None
		
		# Check if file has format information
		if 'format' not in probe_data:
			logger.error(f"Invalid audio file, no format information: path={file_path}")
			return False, "Invalid audio file, no format information.", None
		
		format_info = probe_data.get('format', {})
		format_name = format_info.get('format_name', '').lower()
		
		# Check if it's a valid audio format
		valid_formats = ['mp3', 'm4a', 'wav', 'wave', 'ogg', 'vorbis', 'flac']
		if not any(fmt in format_name for fmt in valid_formats):
			logger.error(f"Invalid audio format detected: format={format_name}, path={file_path}")
			return False, f"Invalid audio format detected: format={format_name}", None
		
		# Check if file has audio streams
		streams = probe_data.get('streams', [])
		audio_streams = [s for s in streams if s.get('codec_type') == 'audio']
		
		if not audio_streams:
			logger.error(f"File does not contain any audio streams: path={file_path}")
			return False, "File does not contain any audio streams", None
		
		# Get audio codec information
		audio_stream = audio_streams[0]
		codec_name = audio_stream.get('codec_name', '')
		codec_type = audio_stream.get('codec_type', '')
		
		if codec_type != 'audio':
			logger.error(f"Primary stream is not an audio stream: path={file_path}")
			return False, "Primary stream is not an audio stream", None
		
		# Extract metadata
		metadata = {
			'format_name': format_info.get('format_name', ''),
			'format_long_name': format_info.get('format_long_name', ''),
			'duration': float(format_info.get('duration', 0)),
			'size': int(format_info.get('size', 0)),
			'bit_rate': int(format_info.get('bit_rate', 0)),
			'audio_codec': codec_name,
			'audio_codec_long_name': audio_stream.get('codec_long_name', ''),
			#'has_audio': any(s.get('codec_type') == 'audio' for s in streams),
		}
		
		logger.info(f"Audio file validated successfully: path={file_path}, format={metadata['format_name']}', codec={metadata['audio_codec']}, size={metadata['size']} bytes, duration={metadata['duration']} sec.)")
		
		return True, None, metadata
		
	except Exception as e:
		logger.exception(f"Validation error: path={file_path}, error='{e}'")
		return False, f"Validation error: {str(e)}", None
