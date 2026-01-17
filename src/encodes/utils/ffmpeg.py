import os
import json
import subprocess
import shlex
import logging
from pathlib import Path

from django.conf import settings

from files.utils.ffmpeg import run_cmd

logger = logging.getLogger(__name__)


# FFmpeg H.264 Video Encoding Guide
# https://trac.ffmpeg.org/wiki/Encode/H.264


def burn_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_font):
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
		"FontSize=26,"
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
		'-crf', '23', 			# constant rate factor (default)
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


def insert_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_name):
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
		#'-c:v', 'libx264',
		#'-preset', 'medium',
		#'-crf', '18',
		'-c:a', 'copy',		# copy audio
		'-c:s', 'mov_text',	# subtitles codec

		# Subtitle metadata
		'-metadata:s:s:0', f'language={language_code}',
		'-metadata:s:s:0', f'title={language_name}',
		'-disposition:s:0', 'default',

		# Performance
		'-threads', '4',
		str(output_path),
	]

	try:
		run_cmd(cmd)
		logger.info(f"FFmpeg: Subtitle insertion successful: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		logger.error(f"FFmpeg: Subtitle insertion failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg: Subtitle insertion failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e


def insert_multi_srt_into_video(media_id, user_id, src_media_path, srt_paths, encode_path, languages):
	"""
	Insert multiple captions into video as subtitle streams.
	Source languages must be a dictionary.
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		raise RuntimeError(f"Original media file not found: {src_path}")

	# Input Media & SRT
	cmd = [
		settings.FFMPEG_BIN, 
		'-y',
		'-i', str(src_path),
	]

	for srt in srt_paths:
		srt_path = srt if isinstance(srt, Path) else Path(srt)
		srt_path = srt_path.resolve()
		if not srt_path.exists():
			raise RuntimeError(f"SRT file not found: {srt_path}")
		cmd.append('-i', str(srt_path),)

	# Stream mappings
	cmd.append(
		'-map', '0:v:0', # copy video
		'-map', '0:a?',  # copy audio if present
	)

	count = 1
	for language in languages:
		cmd.append('-map', f'{count}:0',)
		count += 1
	
	# Codecs
	cmd.append(
		'-c:v', 'copy',
		'-c:a', 'copy',
		'-c:s', 'mov_text',
	)

	# Subtitle Metadata
	count = 0
	for language in languages:
		cmd.append(
			f'-metadata:s:s:{count}', f'language={language.code}',
			f'-metadata:s:s:{count}', f'title={language.name}',
		)
		count += 1

	# Set default subtitle for player
	cmd.append(
		'-disposition:s:0', 'default',
	)

	# Performance
	cmd.append(
		'-threads', '4', 
		str(output_path),
	)

	try:
		run_cmd(cmd)
		for language in languages:
			logger.info(f"FFmpeg: Subtitle insertion successful: from path={src_path}, to path={output_path}, language={language.code}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		for language in languages:
			logger.error(f"FFmpeg: Subtitle insertion failed: from path={src_path}, to path={output_path}, language={language.code}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"FFmpeg: Subtitle insertion failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e
