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
	
	# Convert paths to absolute Path objects and then to strings
	srt_path_abs = str(Path(srt_path).resolve())
	
	# Handle source and output paths - they might already be absolute
	if os.path.isabs(src_media_path):
		source_path = src_media_path
	else:
		source_path = os.path.join(settings.MEDIA_ROOT, src_media_path)
	
	if os.path.isabs(encode_path):
		output_path = encode_path
	else:
		output_path = os.path.join(settings.MEDIA_ROOT, encode_path)
	
	# Ensure paths are absolute
	source_path = str(Path(source_path).resolve())
	output_path = str(Path(output_path).resolve())
	
	# Verify SRT file exists
	if not os.path.exists(srt_path_abs):
		raise RuntimeError(f"SRT file not found: {srt_path_abs}")
	
	# Use subtitles filter with UTF-8 encoding
	# Escape the path properly for ffmpeg filter: colons need to be escaped as \:
	# Backslashes need to be escaped as \\, and the path should be in single quotes
	srt_path_escaped = srt_path_abs.replace('\\', '\\\\').replace(':', '\\:')
	filter_expr = f"subtitles='{srt_path_escaped}':charenc=UTF-8:force_style='FontName={language_font},FontSize=24,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=1,Shadow=0,Alignment=2'"

	cmd = [
		settings.FFMPEG_BIN, 
		'-y', 					# always overwrite output file
		'-i', source_path,		# source original media file
		'-vf', filter_expr, 	# video filter expression, with font info
		'-c:a', 'copy', 		# copy audio stream
		'-c:v', 'libx264', 		# encode video stream
		'-preset', 'medium', 	# safe default encoding speed and quality tradeoff
		'-crf', '18', 			# constant rate factor, don't want any loss from original video
		'-threads', '8',		# number of threads to run
		output_path,			# output encode file path
	]

	try:
		run_cmd(cmd)
		logger.info(f"Successfully burned captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		# return the relative path
		print();print(str(Path(output_path).relative_to(settings.MEDIA_ROOT)));print()
		return str(Path(output_path).relative_to(settings.MEDIA_ROOT))
	except RuntimeError as e:
		logger.error(f"Failed to burn captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Captions burning failed: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def insert_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code):
	""" Insert captions into video as subtitle stream. """
	logger.debug(f"FFmpeg: Inserting captions into encoded video as subtitles: media={media_id}, media_file={src_media_path}, encode_file={encode_path}, srt_path={srt_path}, user={user_id})")
	
	# Convert paths to absolute Path objects and then to strings
	srt_path_abs = str(Path(srt_path).resolve())
	
	# Handle source and output paths - they might already be absolute
	if os.path.isabs(src_media_path):
		source_path = src_media_path
	else:
		source_path = os.path.join(settings.MEDIA_ROOT, src_media_path)
	
	if os.path.isabs(encode_path):
		output_path = encode_path
	else:
		output_path = os.path.join(settings.MEDIA_ROOT, encode_path)
	
	# Ensure paths are absolute
	source_path = str(Path(source_path).resolve())
	output_path = str(Path(output_path).resolve())
	
	# Verify SRT file exists
	if not os.path.exists(srt_path_abs):
		raise RuntimeError(f"SRT file not found: {srt_path_abs}")
	
	cmd = [
		settings.FFMPEG_BIN, 
		'-y',

		# Inputs
		'-i', source_path,
		'-i', srt_path_abs,

		# Stream mapping
		'-map', '0:v:0',
		'-map', '0:a?',
		'-map', '1:0',

		# Codecs
		#'-c:v', 'libx264',
		'-c:v', 'copy',
		#'-preset', 'medium',
		#'-crf', '18',
		'-c:a', 'copy',
		'-c:s', 'mov_text',

		# Subtitle metadata
		'-metadata:s:s:0', f'language={language_code}',

		# Performance
		'-threads', '8',
		output_path,
	]

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg: Successfully inserted subtitles into encoded video: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return str(Path(output_path).relative_to(settings.MEDIA_ROOT))
	except RuntimeError as e:
		logger.error(f"FFmpeg: Subtitles insertion into encoded video failed: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg: Subtitles insertion into encoded video failed: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e
