import os
import json
import logging
import shlex
import subprocess
from pathlib import Path

from django.conf import settings

from dubs.models import Dub, DubPlaylist
from languages.models import Language

from files.utils.ffmpeg import run_cmd, probe

logger = logging.getLogger('encodes')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)


# FFmpeg H.264 Video Encoding Guide
# https://trac.ffmpeg.org/wiki/Encode/H.264


# ------------------------------------------------------------
# Encode video with Subtitles only.
# ------------------------------------------------------------

def encode_hardsub(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_font, font_style, font_size):
	"""
	Burns subtitles into video, rendered using FFmpeg.
	Args:
		media_id: Media ID (logs only)
		user_id: User ID (logs only)
		src_media_path: Original media_file path
		srt_path: Temporary SRT file path
		encode_path: Final output encode_file path
		language_code: Target language code
		language_font: Font name
		font_style: Font style name (e.g. Bold, Regular)
		font_size: Subtitle font size in points
	Returns: Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	srt_path = srt_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not srt_path.exists():
		error_msg = f"SRT file not found: path={srt_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Use subtitles filter with UTF-8 encoding
	# Escape the path properly for ffmpeg filter: colons need to be escaped as \:
	# Backslashes need to be escaped as \\, and the path should be in single quotes
	srt_path_escaped = (str(srt_path).replace('\\', '\\\\').replace(':', '\\:'))

	font_name = f"{language_font} {font_style}".strip() if font_style else language_font

	# BackColour=&H80000000 is 50% transparent black (ASS format &HAABBGGRR).
	filter_expr = (
		"subtitles="
		f"'{srt_path_escaped}':"
		"charenc=UTF-8:"
		"force_style="
		f"'FontName={font_name},"
		f"FontSize={font_size},"
		"PrimaryColour=&H00FFFFFF,"
		"BackColour=&H80000000,"
		"BorderStyle=4,"  # filled background box (also works for multi-line SRT)
		"Outline=0,"  # not used in box mode
		"Shadow=0,"
		"Alignment=2'"
	)
		# No box around the subtitles
		# "OutlineColour=&H00000000,"
		# "BorderStyle=1,"
		# "Outline=1,"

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
		error_msg = f"FFmpeg Hardsub encoding failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


def encode_softsub(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_name_native):
	"""
	Insert captions into video as subtitle program stream. 
	Returns: Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	srt_path = srt_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not srt_path.exists():
		error_msg = f"SRT file not found: path={srt_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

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
		error_msg = f"FFmpeg SoftSub encoding failed: from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


def encode_multisub(media_id, user_id, src_media_path, encode_path, subtitle_inputs):
	"""
	Insert multiple captions into video as subtitle streams.
	Parameter 'subtitle_inputs' accepts a list of tuples, each containing an SRT file path and language object.
	Use before calling this function:
	subtitle_inputs = list(zip(srt_paths, languages))
	Example: subtitle_inputs = list(zip(['path/to/srt1.srt', 'path/to/srt2.srt'], [language.object(name, code), language.object(name, code)]))
	Returns: Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	src_path = source_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not subtitle_inputs:
		error_msg = f"No subtitle_inputs provided: media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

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
			error_msg = f"SRT file not found: path={srt_path}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)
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
		error_msg = f"FFmpeg MultiSub encoding failed: from path={src_path}, to path={output_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


# ------------------------------------------------------------
# Encode video with Subtitles and Dubbed Audio.
# Three dub types:
# 1. 'Voiceover' - attenuate original language volume, merge dub audio with media audio stream.
# 2. 'Replace' - replace audio stream with dub audio.
# 3. 'Track' - insert dubbed audio into secondary audio program stream(s).
# ------------------------------------------------------------

# ! WORK-IN-PROGRESS !

# Prepare Dubbed Audio, Voiceover

def dub_voiceover(media_id, user_id, src_media_path, dubbed_audio_path, encode_path):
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
		error_msg = f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


def dub_audio(media_id, user_id, src_media_path, dubbed_audio_path, encode_path):
	return False


# Prepare Dubbed Audio, Audio Replace

def dub_replace(media_id, user_id, src_media_path, dubbed_audio_path, encode_path):
	"""
	METHOD 2: Replace - replace audio with dub audio.
	Replace the original audio stream with the dubbed audio stream.
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	dubbed_audio_path = dubbed_audio_path if isinstance(dubbed_audio_path, Path) else Path(dubbed_audio_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	
	src_path = source_path.resolve()
	dubbed_audio_path = dubbed_audio_path.resolve()
	output_path = output_path.resolve()
	
	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not dubbed_audio_path.exists():
		error_msg = f"Dubbed audio file not found: path={dubbed_audio_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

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
		error_msg = f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


# Prepare Dubbed Audio, Insert Audio Tracks(s)

def dub_tracks(media_id, user_id, src_media_path, dubbed_audio_path, encode_path):
	"""
	METHOD 3: Insert Tracks - add audio tracks(s) with dubbed audio.
	Insert dubbed audio into secondary audio stream(s).
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	dubbed_audio_path = dubbed_audio_path if isinstance(dubbed_audio_path, Path) else Path(dubbed_audio_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	
	src_path = source_path.resolve()
	dubbed_audio_path = dubbed_audio_path.resolve()
	output_path = output_path.resolve()
	
	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not dubbed_audio_path.exists():
		error_msg = f"Dubbed audio file not found: path={dubbed_audio_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	cmd = [
		settings.FFMPEG_BIN, '-y',
		'-i', str(src_path),
		'-i', str(dubbed_audio_path),
	]

	# Stream mappings
	cmd.extend([
		'-map', '0:v',  # copy video
		'-map', '1:0',  # dubbed audio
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
		error_msg = f"FFmpeg Dubbed Audio encoding failed: from path={src_path}, to path={output_path}, dubbed_audio_path={dubbed_audio_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


# These functions take the dubbed audio already prepared - dubs.Dub.dub_file or dubs.Dub.dub_file_voiceover

def encode_hardsub_dub(media_id, user_id, dub_id, dub_type, dub_playlist, src_media_path, srt_path, encode_path, language_code, language_font, font_style, font_size):
	""" Encode video with hardsub subtitles and dubbed audio. """

	# not needed if consistently delivering a Path object.
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	srt_path = srt_path.resolve()
	output_path = output_path.resolve()
	#

	# Verify these paths before the function call.
	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not srt_path.exists():
		error_msg = f"SRT file not found: path={srt_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Use subtitles filter with UTF-8 encoding
	# Escape the path properly for ffmpeg filter: colons need to be escaped as \:
	# Backslashes need to be escaped as \\, and the path should be in single quotes
	srt_path_escaped = (str(srt_path).replace('\\', '\\\\').replace(':', '\\:'))

	font_name = f"{language_font} {font_style}".strip() if font_style else language_font

	filter_expr = (
		"subtitles="
		f"'{srt_path_escaped}':"
		"charenc=UTF-8:"
		"force_style="
		f"'FontName={font_name},"
		f"FontSize={font_size},"
		"PrimaryColour=&H00FFFFFF,"
		"BackColour=&H80000000,"
		"BorderStyle=4,"  # filled background box (also works for multi-line SRT)
		"Outline=0,"  # not used in box mode
		"Shadow=0,"
		"Alignment=2'"
	)

	ffmpeg_threads = settings.FFMPEG_THREADS  # str

	# Prepare the dubbed audio based on dub_type
	if dub_type == Dub.DubType.VOICEOVER:
		dub_voiceover(media_id, user_id, src_media_path, dub_playlist, encode_path)
	elif dub_type == Dub.DubType.REPLACE:
		dub_replace(media_id, user_id, src_media_path, dub_playlist, encode_path)
	elif dub_type == Dub.DubType.TRACKS:
		dub_tracks(media_id, user_id, src_media_path, dub_playlist, encode_path)
	else:
		error_msg = f"Invalid dub type: dub_type={dub_type}, dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		logger.info(f"FFmpeg Encode with Dub skipped: dub_type={dub_type}, dub={dub_id}, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg)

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
		logger.info(f"FFmpeg Hardsub with encoding with Dub successful: dub_type={dub_type}, language={language_code}, from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		error_msg = f"FFmpeg Hardsub encoding with Dub failed: dub_type={dub_type}, language={language_code}, from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


def encode_softsub_dub(media_id, user_id, dub_id, dub_type, dub_playlist, src_media_path, srt_path, encode_path, language_code, language_name_native):
	"""
	Encode video with softsub subtitles and dubbed audio.
	Insert captions into video as subtitle program stream. 
	Returns: Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	srt_path = srt_path if isinstance(srt_path, Path) else Path(srt_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)

	src_path = source_path.resolve()
	srt_path = srt_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not srt_path.exists():
		error_msg = f"SRT file not found: path={srt_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Prepare the dubbed audio based on dub_type
	if dub_type == Dub.DubType.VOICEOVER:
		dub_voiceover(media_id, user_id, src_media_path, dub_playlist, encode_path)
	elif dub_type == Dub.DubType.REPLACE:
		dub_replace(media_id, user_id, src_media_path, dub_playlist, encode_path)
	elif dub_type == Dub.DubType.TRACKS:
		dub_tracks(media_id, user_id, src_media_path, dub_playlist, encode_path)
	else:
		error_msg = f"Invalid dub type: dub_type={dub_type}, dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		logger.info(f"FFmpeg Encode with Dub skipped: dub_type={dub_type}, dub={dub_id}, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg)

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
		logger.info(f"FFmpeg SoftSub encoding with Dub successful: dub_type={dub_type}, language={language_code}, from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		error_msg = f"FFmpeg SoftSub encoding with Dub failed: dub_type={dub_type}, language={language_code}, from path={src_path}, to path={output_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


def encode_multisub_dub(media_id, user_id, dub_id, dub_type, dub_playlist_inputs, src_media_path, srt_path, encode_path, subtitle_inputs):
	"""
	Encode video with multiple subtitles and multiple dubbed audio streams.
	Insert multiple captions into video as subtitle streams.
	Parameter 'subtitle_inputs' accepts a list of tuples, each containing an SRT file path and language object.
	Use before calling this function:
	subtitle_inputs = list(zip(srt_paths, languages))
	Example: subtitle_inputs = list(zip(['path/to/srt1.srt', 'path/to/srt2.srt'], [language.object(name, code), language.object(name, code)]))
	Returns: Path to the encoded media file
	"""
	source_path = src_media_path if isinstance(src_media_path, Path) else Path(src_media_path)
	output_path = encode_path if isinstance(encode_path, Path) else Path(encode_path)
	src_path = source_path.resolve()
	output_path = output_path.resolve()

	if not src_path.exists():
		error_msg = f"Original media file not found: path={src_path}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	if not subtitle_inputs:
		error_msg = f"No subtitle_inputs provided: media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# TODO: multiple dubbed audio files
	# Prepare the dubbed audio based on dub_type
	if dub_type == Dub.DubType.VOICEOVER:
		dub_voiceover(media_id, user_id, src_media_path, dub_playlist, encode_path)
	elif dub_type == Dub.DubType.REPLACE:
		dub_replace(media_id, user_id, src_media_path, dub_playlist, encode_path)
	elif dub_type == Dub.DubType.TRACKS:
		dub_tracks(media_id, user_id, src_media_path, dub_playlist, encode_path)
	else:
		error_msg = f"Invalid dub type: dub_type={dub_type}, dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		logger.info(f"FFmpeg Encode with Dub skipped: dub_type={dub_type}, dub={dub_id}, media={media_id}, user={user_id}")
		raise RuntimeError(error_msg)
	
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
			error_msg = f"SRT file not found: path={srt_path}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)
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
			logger.info(f"FFmpeg MultiSub encoding with Dub successful: dub_type={dub_type}, language={language.language_code.upper()}, from path={src_path}, to path={output_path}, media={media_id}, user={user_id}")
		return output_path
	except RuntimeError as e:
		error_msg = f"FFmpeg MultiSub encoding with Dub failed: dub_type={dub_type}, language={language.language_code.upper()}, from path={src_path}, to path={output_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


# Get Video Metadata from Encoded Video File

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
