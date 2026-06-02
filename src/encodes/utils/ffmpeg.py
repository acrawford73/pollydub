import os
import json
import subprocess
import shlex
import logging
from pathlib import Path

from django.conf import settings

from files.utils.ffmpeg import run_cmd, probe

from files.models import Media
from dubs.models import Dub
from encodes.models import Encode
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation

logger = logging.getLogger('encodes')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)


# ------------------------------------------------------------
# Encode Subtitles
# ------------------------------------------------------------

# FFmpeg H.264 Video Encoding Guide
# https://trac.ffmpeg.org/wiki/Encode/H.264


def encode_hardsub(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_font):
	"""
	Burns captions into video file using FFmpeg.
	Args:
		media_id: Media ID (logs only)
		user_id: User ID (logs only)
		src_media_path: Original media_file path
		srt_path: Temporary SRT file path
		encode_path: Final output encode_file path
		language_code: Target language code
		language_font: Font and style
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	srt_path = srt_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}")

	if not srt_path.exists():
		raise RuntimeError(f"SRT file not found: {srt_path}")

	# Use subtitles filter with UTF-8 encoding
	# Escape the path properly for ffmpeg filter: colons need to be escaped as \:
	# Backslashes need to be escaped as \\, and the path should be in single quotes
	srt_path_escaped = (str(srt_path).replace('\\', '\\\\').replace(':', '\\:'))

	filter_expr = (
		"subtitles="
		f"'{srt_path_escaped}':"
		"charenc=UTF-8:"
		"force_style="
		f"'FontName={language_font},"
		"FontSize=24,"
		"PrimaryColour=&HFFFFFF&,"
		"OutlineColour=&H000000&,"
		"BorderStyle=1,"
		"Outline=1,"
		"Shadow=0,"
		"Alignment=2'"
	)

	ffmpeg_threads = settings.FFMPEG_THREADS  # str

	cmd = [
		settings.FFMPEG_BIN, 
		'-y', 					# always overwrite output file
		'-i', str(src_path),	# source original media file
		'-vf', filter_expr, 	# video filter expression, with font info
		'-c:a', 'copy', 		# copy audio stream
		'-c:v', 'libx264', 		# encode video stream H.264
		'-x264-params', f'threads={ffmpeg_threads}',	# number of threads to run
		'-preset', 'medium', 	# safe default encoding speed and quality tradeoff
		'-crf', '23', 			# constant rate factor (default)
		str(output_path),		# output encode file path
	]

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg Hardsub encoding successful: language={language_code}, from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg Hardsub encoding failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg Hardsub encoding failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def encode_softsub(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_name_native):
	""" Insert captions into video as subtitle stream. """
	
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	srt_path = srt_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}")

	if not srt_path.exists():
		raise RuntimeError(f"SRT file not found: {srt_path}")

	cmd = [
		settings.FFMPEG_BIN, 
		'-y',

		# Inputs
		'-i', str(src_path),
		'-i', str(srt_path),

		# Stream mapping
		'-map', '0:v:0',	# Video
		'-map', '0:a?',		# Audio if present
		'-map', '1:0',		# Subtitles

		# Codecs
		'-c:v', 'copy',		# copy video
		'-c:a', 'copy',		# copy audio
	]

	# Subtitles codec
	output_ext = Path(output_path).suffix.lower()
	if output_ext == '.mkv':
		cmd.extend(['-c:s', 'srt',])
	else:
		cmd.extend(['-c:s', 'mov_text',])

	cmd.extend([
		'-metadata:s:s:0', f'language={language_code.lower()}',
		'-metadata:s:s:0', f'title={language_name_native}',
		'-disposition:s:0', 'default',

		# Performance
		'-threads', '2',
		str(output_path),
	])

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg SoftSub encoding successful: language={language_code}, from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg SoftSub encoding failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg SoftSub encoding failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def encode_multisub(media_id, user_id, src_media_path, encode_path, subtitle_inputs):
	"""
	Insert multiple captions into video as subtitle streams.
	Parameter 'subtitle_inputs' accepts a list of tuples, each containing an SRT file path and language object.
	Use before calling this function:
	subtitle_inputs = list(zip(srt_paths, languages))
	Example: subtitle_inputs = list(zip(['path/to/srt1.srt', 'path/to/srt2.srt'], [language.object(name, code), language.object(name, code)]))
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	src_path = source_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}")

	if not subtitle_inputs:
		raise RuntimeError("No subtitle_inputs provided")

	# Input Media & SRT
	cmd = [
		settings.FFMPEG_BIN, 
		'-y',
		'-i', str(src_path),
	]

	for srt_path, language in subtitle_inputs:
		srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
		srt_path = srt_path.resolve()
		if not srt_path.exists():
			raise RuntimeError(f"SRT file not found: {srt_path}")
		cmd.extend(['-i', str(srt_path)])
	
	# Stream mappings
	cmd.extend([
		'-map', '0:v:0', # copy video
		'-map', '0:a?',  # copy audio if present
	])

	for i, _ in enumerate(subtitle_inputs):
		cmd.extend(['-map', f'{i + 1}:0'])

	# Codecs
	cmd.extend([
		'-c:v', 'copy',
		'-c:a', 'copy',
	])

	output_ext = Path(output_path).suffix.lower()
	if output_ext == '.mkv':
		cmd.extend(['-c:s', 'srt',])
	else:
		cmd.extend(['-c:s', 'mov_text',])

	# Subtitle Metadata
	for i, (_, language) in enumerate(subtitle_inputs):
		cmd.extend([
			f'-metadata:s:s:{i}', f'language={language.language_code.lower()}',
			f'-metadata:s:s:{i}', f'title={language.language_name_native}',
		])

	# Set default subtitle for player
	cmd.extend(['-disposition:s:0', 'default',])

	# Performance
	cmd.extend(['-threads', '2'])

	# Final Output
	cmd.extend([str(output_path)])

	try:
		run_cmd(cmd)
		for _, language in subtitle_inputs:
			logger.info(f"FFmpeg MultiSub encoding successful: language={language.language_code.upper()}, from path={src_path}, to path={output_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg MultiSub encoding failed: from path={src_path}, to path={output_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg MultiSub encoding failed: from path={src_path}, to path={output_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


# ------------------------------------------------------------
# Encoding with 'Dubbed Audio'
# Three options:
# 1. Voiceover - attenuate original language volume, merge dub audio with media audio stream. (Documentaries)
# 2. Dub - replace audio stream with dub audio.
# 3. Stream - insert dubbed audio into secondary audio stream(s).
# ------------------------------------------------------------

# ------------------------------------------------------------
# Encode Dubbed Audio as Voiceover
# ------------------------------------------------------------

def encode_dub_voiceover(media_id, user_id, src_media_path, dubbed_audio_path, encode_path):
	"""
	METHOD 1: Voiceover - attenuate original language volume, merge dub audio with media audio stream. (Documentaries)
	Encode the dubbed audio into the original media file.
	Args:
		media_id: Media ID
		user_id: User ID
		src_media_path: Original media file path
		dubbed_audio_path: Dubbed audio file path
		encode_path: Final output encode file path
	Returns:
		Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	dubbed_audio_path = dubbed_audio_path if isinstance(dubbed_audio_path, Path) else Path(dubbed_audio_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	
	src_path = source_path.resolve()
	dubbed_audio_path = dubbed_audio_path.resolve()
	output_path = output_path.resolve()
	
	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}, media={media_id}, user={user_id}")

	if not dubbed_audio_path.exists():
		raise RuntimeError(f"Dubbed audio file not found: {dubbed_audio_path}, media={media_id}, user={user_id}")

	cmd = [
		settings.FFMPEG_BIN, '-y',
		'-i', str(src_path),
		'-i', str(dubbed_audio_path),
	]

	# Stream mappings
	cmd.extend([
		'-map', '0:v', # copy video
		'-map', '0:a?',  # copy audio if present
		'-map', '1:0',   # dubbed audio
	])

	# Codecs AAC audio
	cmd.extend([
		'-c:v', 'copy',
		'-c:a', 'aac',
		'-b:a', '128k',
		'-af', 'loudnorm',
	])

	# Final Output
	cmd.extend([str(output_path)])

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg Dubbed Audio encoding successful: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


# ------------------------------------------------------------
# Encode Dubbed Audio as Replacement
# ------------------------------------------------------------

def encode_dub_replace(media_id, user_id, src_media_path, dubbed_audio_path, encode_path):
	"""
	METHOD 2: Replace - replace audio stream with dub audio.
	Replace the original audio stream wit	h the dubbed audio stream.
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	dubbed_audio_path = dubbed_audio_path if isinstance(dubbed_audio_path, Path) else Path(dubbed_audio_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	
	src_path = source_path.resolve()
	dubbed_audio_path = dubbed_audio_path.resolve()
	output_path = output_path.resolve()
	
	if not src_path.exists():
		logger.error(f"Original media file not found: path={src_path}, media={media_id}, user={user_id}")
		raise RuntimeError(f"Original media file not found: path={src_path}, media={media_id}, user={user_id}")

	if not dubbed_audio_path.exists():
		logger.error(f"Dubbed audio file not found: path={dubbed_audio_path}, media={media_id}, user={user_id}")
		raise RuntimeError(f"Dubbed audio file not found: path={dubbed_audio_path}, media={media_id}, user={user_id}")

	cmd = [
		settings.FFMPEG_BIN, '-y',
		'-i', str(src_path),
		'-i', str(dubbed_audio_path),
	]

	# Stream mappings
	cmd.extend([
		'-map', '0:v', # copy video
		'-map', '1:0',   # dubbed audio
	])

	# Codecs AAC audio
	cmd.extend([
		'-c:v', 'copy',
		'-c:a', 'aac',
		'-b:a', '128k',
		'-af', 'loudnorm',
	])

	# Final Output
	cmd.extend([str(output_path)])

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg Dubbed Audio encoding successful: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


# ------------------------------------------------------------
# Encode Subtitle and Dubbed Audio
# ------------------------------------------------------------

def encode_subtitle_and_dub(media_id, user_id, src_media_path, subtitles_path, dubbed_audio_path, encode_path):
	"""
	Encode the subtitles and dubbed audio into the original media file.
	Args:
		media_id: Media ID
		user_id: User ID
		src_media_path: Original media file path
		subtitles_path: Subtitles file path
		dubbed_audio_path: Dubbed audio file path
		encode_path: Final output encode file path
	Returns:
		Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	subtitles_path = subtitles_path if isinstance(subtitles_path, Path) else Path(subtitles_path)
	dubbed_audio_path = dubbed_audio_path if isinstance(dubbed_audio_path, Path) else Path(dubbed_audio_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	subtitles_path = subtitles_path.resolve()
	dubbed_audio_path = dubbed_audio_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}, media={media_id}, user={user_id}")

	if not subtitles_path.exists():
		raise RuntimeError(f"Subtitles file not found: {subtitles_path}, media={media_id}, user={user_id}")

	if not dubbed_audio_path.exists():
		raise RuntimeError(f"Dubbed audio file not found: {dubbed_audio_path}, media={media_id}, user={user_id}")

	cmd = [
		settings.FFMPEG_BIN, '-y',
		'-i', str(src_path),
		'-i', str(subtitles_path),
		'-i', str(dubbed_audio_path),
	]

	# Stream mappings
	cmd.extend([
		'-map', '0:v', # copy video
		'-map', '0:a?',  # copy audio if present
		'-map', '1:0',   # subtitles
		'-map', '2:0',   # dubbed audio
	])

	# Codecs AAC Audio
	cmd.extend([
		'-c:v', 'copy',
		'-c:a', 'aac',
		'-b:a', '128k',
		'-c:s', 'mov_text',
		'-af', 'loudnorm',
	])

	# Final Output
	cmd.extend([str(output_path)])

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg Subtitles and Dubbed Audio encoding successful: from path={src_path}, to path={output_path}, subtitles_path={subtitles_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg Subtitles and Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, subtitles_path={subtitles_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg Subtitles and Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, subtitles_path={subtitles_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


# ------------------------------------------------------------
# Encode Multiple Subtitles and Dubbed Audios
# ------------------------------------------------------------

def encode_subtitles_and_dubs_multiple(media_id, user_id, src_media_path, subtitles_paths, dubbed_audio_paths, encode_path):
	"""
	Encode the multiple subtitles and dubbed audio into the original media file.
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	subtitles_paths = subtitles_paths if isinstance(subtitles_paths, list) else [Path(subtitles_path) for subtitles_path in subtitles_paths]
	dubbed_audio_path = dubbed_audio_path if isinstance(dubbed_audio_path, Path) else Path(dubbed_audio_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	for subtitles_path in subtitles_paths:
		subtitles_path = subtitles_path.resolve()
		if not subtitles_path.exists():
			raise RuntimeError(f"Subtitles file not found: {subtitles_path}, media={media_id}, user={user_id}")

	dubbed_audio_path = dubbed_audio_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}, media={media_id}, user={user_id}")

	if not dubbed_audio_path.exists():
		raise RuntimeError(f"Dubbed audio file not found: {dubbed_audio_path}, media={media_id}, user={user_id}")

	cmd = [
		settings.FFMPEG_BIN, '-y',
		'-i', str(src_path),
	]
	
	for subtitles_path in subtitles_paths:
		cmd.extend(['-i', str(subtitles_path)])

	# Stream mappings
	cmd.extend([
		'-map', '0:v',	# copy video
		'-map', '0:a?',	# copy audio if present
	])

	for dubbed_audio_path in dubbed_audio_paths:
		cmd.extend(['-i', str(dubbed_audio_path)])

	# Codecs
	cmd.extend([
		'-c:v', 'copy',
		'-c:a', 'aac',
		'-b:a', '128k',
		'-c:s', 'mov_text',
		'-af', 'loudnorm',
	])

	# Final Output
	cmd.extend([str(output_path)])

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg Subtitles and Dubbed Audio encoding successful: from path={src_path}, to path={output_path}, subtitles_paths={subtitles_paths}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg Subtitles and Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, subtitles_paths={subtitles_paths}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg Subtitles and Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, subtitles_paths={subtitles_paths}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


# ------------------------------------------------------------
# Get Video Metadata from Encoded Video File
# ------------------------------------------------------------

def get_video_metadata(file_path):
	""" 
	Extract metadata from a encoded video file using FFprobe.
	This metadata is saved to the Encode model.
	Returns tuple: (is_valid, error_message, metadata) 
	"""
	logger.debug(f"Extracting video metadata from encoded file: path={file_path}")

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
			logger.error(f"FFprobe extraction failed: path={file_path}, error='{e}'")
			return False, f"FFprobe extraction failed: {str(e)}", None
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

		logger.info(f"Video file metadata extracted successfully: path={file_path}, format='{metadata['format_name']}', codec={metadata['video_codec']}, duration={metadata['duration']}s)")
		return True, None, metadata		
	
	except Exception as e:
		logger.exception(f"Video file metadata extraction error: path={file_path}, error='{e}'")
		return False, f"Video file metadata extraction error: {str(e)}", None


# this isn't needed because 'files.utils.ffmpeg.validate_audio_file' already does this
def get_audio_metadata(file_path):
	""" 
	Extract metadata from a encoded audio file using FFprobe.
	This metadata is saved to the Encode model.
	Returns tuple: (is_valid, error_message, metadata) 
	"""
	logger.debug(f"Extracting audio metadata from encoded file: path={file_path}")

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
			logger.error(f"FFprobe extraction failed: path={file_path}, error='{e}'")
			return False, f"FFprobe extraction failed: {str(e)}", None
		except json.JSONDecodeError as e:
			logger.error(f"FFprobe returned invalid JSON: path={file_path}, error='{e}'")
			return False, "FFprobe returned invalid JSON. File may be corrupted.", None
		
		# Check if file has format information
		if 'format' not in probe_data:
			logger.error(f"Invalid audio file, no format information: path={file_path}")
			return False, "Invalid audio file, no format information.", None
		
		format_info = probe_data.get('format', {})
		format_name = format_info.get('format_name', '').lower()
		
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
			logger.error(f"Primary elementary stream does not contain audio: path={file_path}")
			return False, "Primary elementary stream does not contain audio", None

		# Extract metadata
		metadata = {
			'format_name': format_info.get('format_name', ''),
			'format_long_name': format_info.get('format_long_name', ''),
			'duration': float(format_info.get('duration', 0)),
			'size': int(format_info.get('size', 0)),
			'bit_rate': int(format_info.get('bit_rate', 0)),
			'audio_codec': codec_name,
			'audio_codec_long_name': audio_stream.get('codec_long_name', ''),
		}

		logger.info(f"Audio file metadata extracted successfully: path={file_path}, format='{metadata['format_name']}', codec={metadata['audio_codec']}, duration={metadata['duration']}s)")
		return True, None, metadata		
	
	except Exception as e:
		logger.exception(f"Audio file metadata extraction error: path={file_path}, error='{e}'")
		return False, f"Audio file metadata extraction error: {str(e)}", None
