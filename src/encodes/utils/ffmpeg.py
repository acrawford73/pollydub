import os, json, subprocess, shlex
import logging
from django.conf import settings
from django.core.files import File
from pathlib import Path
import tempfile

from files.utils.ffmpeg import run_cmd
from languages.models import Language, Font, FontMap
from encodes.models import Encode
from files.models import Media
from django.contrib.auth import get_user_model

User = get_user_model()

logger = logging.getLogger(__name__)



def burn_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_font):
	"""
	Burns captions into video file using FFmpeg.
	Args:
		media_id: Media ID (logs only)
		user_id: User ID (logs only)
		src_media_path: media_file path
		srt_path: temporary SRT file path
		encode_path: final output encode_file path
		language_code: Target language code
		language_font: Font name
	"""
	logger.debug(f"Burning captions into video: media={media_id}, media_file={src_media_path}, encode_file={encode_path}, srt_path={srt_path})")

	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = Path(src_media_path).resolve()
	srt_path = Path(srt_path).resolve()
	output_path = Path(encode_path).resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}")

	if not srt_path.exists():
		raise RuntimeError(f"SRT file not found: {srt_path}")
	
	# Use subtitles filter with UTF-8 encoding
	# Escape the path properly for ffmpeg filter: colons need to be escaped as \:
	# Backslashes need to be escaped as \\, and the path should be in single quotes
	srt_escaped = (str(srt_path).replace('\\', '\\\\').replace(':', '\\:'))

	filter_expr = (
		"subtitles="
		f"'{srt_escaped}':"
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

	cmd = [
		settings.FFMPEG_BIN, 
		'-y', 					# always overwrite output file
		'-i', str(src_path),	# source original media file
		'-vf', filter_expr, 	# video filter expression, with font info
		'-c:a', 'copy', 		# copy audio stream
		'-c:v', 'libx264', 		# encode video stream
		'-preset', 'medium', 	# safe default encoding speed and quality tradeoff
		'-crf', '18', 			# constant rate factor, don't want any loss from original video
		'-threads', '8',		# number of threads to run
		str(output_path),		# output encode file path
	]

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg: Caption burning successful: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg: Caption burning failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg: Caption burning failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def insert_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code):
	""" Insert captions into video as subtitle stream. """
	logger.debug(f"FFmpeg: Inserting captions into encoded video as subtitles: media={media_id}, media_file={src_path}, encode_file={output_path}, srt_path={srt_path}, user={user_id})")
	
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
		#'-c:v', 'libx264',
		'-c:v', 'copy',
		#'-preset', 'medium',
		#'-crf', '18',
		'-c:a', 'copy',
		'-c:s', 'mov_text',

		# Subtitle metadata
		'-metadata:s:s:0', f'language={language_code}',
		'-disposition:s:0', 'default',

		# Performance
		'-threads', '8',
		str(output_path),
	]

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg: Subtitle insertion successful: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg: Subtitle insertion failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg: Subtitle insertion failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e
