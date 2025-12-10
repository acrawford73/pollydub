import os, json, subprocess, shlex
import logging
from django.conf import settings
from pathlib import Path
import tempfile

logger = logging.getLogger(__name__)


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


def extract_audio_to_wav(src_path, out_path, user_id):
	logger.debug(f"Extracting audio to WAV: from path={src_path}, to path={out_path}, user={user_id}")
	# Ideal for Whisper: WAV, PCM 16 bit, 16 kHz, Mono
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", src_path,
		"-ac", "1",
		"-ar", "16000",
		"-c:a", "pcm_s16le",
		"-vn",  # this is to remove video stream, ignored if audio only
		out_path,
	]
	try:
		run_cmd(cmd)
		logger.info(f"Successfully extracted audio: from path={src_path}, to path={out_path}, user={user_id}")
		return out_path
	except RuntimeError as e:
		logger.error(f"Failed to extract audio: from path={src_path}, to path={out_path}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Audio extraction failed: from path={src_path}, to path={out_path}, user={user_id}, error='{str(e)}'") from e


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
	ALLOWED_EXTENSIONS = {'.mp4', '.mov', '.qt', '.mkv'}
	ALLOWED_MIME_TYPES = {'video/mp4', 'video/quicktime', 'video/x-matroska', 'video/mp4v-es', 'video/x-m4v'}
	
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
			return False, f"File extension '{file_ext}' is not allowed. Allowed: MP4, MOV, QT, MKV", None
		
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
		
		# Get video codec information from primary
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

		logger.info(f"Video file validated successfully: path={file_path} (format={metadata['format_name']}, codec={metadata['video_codec']}, duration={metadata['duration']}s)")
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
	ALLOWED_EXTENSIONS = {'.mp3', '.m4a', '.wav', '.ogg', '.flac'}
	ALLOWED_MIME_TYPES = {'audio/mp3', 'audio/mpeg', 'audio/m4a', 'audio/wav', 'audio/ogg', 'audio/vorbis', 'audio/x-wav', 'audio/flac'}
	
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
			return False, f"File extension '{file_ext}' is not allowed. Allowed: MP3, M4A, WAV, OGG, FLAC", None
		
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
		
		logger.info(f"Audio file validated successfully: path={file_path}, (format={metadata['format_name']}, codec={metadata['audio_codec']}, size={metadata['size']} bytes, duration={metadata['duration']} sec.)")
		
		return True, None, metadata
		
	except Exception as e:
		logger.exception(f"Validation error: path={file_path}, error='{e}'")
		return False, f"Validation error: {str(e)}", None


def burn_srt_into_video(media_id, src_media_path, srt_file_path, encode_path, target_language, font_file=None):
	logger.debug(f"Burning captions into video: media={media_id}, from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path})")
	
	Path(os.path.dirname(encode_path)).mkdir(parents=True, exist_ok=True)
	
	language = Language.objects.get(code_iso_639_1=target_language).filter(enabled=True)
	if not language:
		logger.error(f"Target language not found or not enabled: language={target_language}")
		raise ValueError(f"Target language not found or not enabled: language={target_language}")
	
	logger.debug(f"Getting font for language: language={language}, font={language_font}")
	language_font = language.font_names.font_name
	if not language_font:
		logger.error(f"Font not found: language={language}, font={language_font}")
		raise ValueError(f"Font not found: language={language}")

	# Use subtitles filter with UTF-8 and embedded font for libass
	# On Linux, specify fontsdir so libass can find the font
	filter_expr = f"subtitles={shlex.quote(srt_file_path)}:charenc=UTF-8:force_style='FontName={language_font}'"
	env = os.environ.copy()
	env["FONTCONFIG_FILE"] = env.get("FONTCONFIG_FILE", "")

	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", src_media_path,
		"-vf", filter_expr,
		"-c:a", "copy",
		"-c:v", "libx264", "-preset", "medium", "-crf", "20",
		encode_path,
	]

	try:
		run_cmd(cmd, env=env)
	except RuntimeError as e:
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		logger.debug(f"Media status updated: status={media.status}, task=burn_srt_into_video, media={media_id}, error='{e}'")
		logger.error(f"Failed to burn captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path}, error='{e}'")
		raise RuntimeError(f"Captions burning failed: from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path}, error='{str(e)}'") from e

	# Create a new encode record and set status to COMPLETE
	encode, created = Encode.objects.get_or_create(media=media, target_language=target_language, defaults={"status": Encode.Status.COMPLETE, "owner": media.owner})
	if created:
		logger.debug(f"Created new Encode record: media={media.id}, target_language={target_language}, user={media.owner.id}")
	else:
		logger.debug(f"Using existing Encode: media={media.id}, target_language={target_language}, user={media.owner.id}")
		encode.status = Encode.Status.COMPLETE
		encode.save(update_fields=["status"])
		logger.debug(f"Encode status updated: status={encode.status}, media={media.id}, target_language={target_language}, user={media.owner.id}")

		media.status = Media.Status.READY
		media.save(update_fields=["status"])
		logger.debug(f"Media status updated: status={media.status}, task=burn_srt_into_video, media={media.id}, user={media.owner.id}")
		logger.info(f"Successfully burned captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path}")
		return out_path
	return out_path
