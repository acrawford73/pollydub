import os, json, subprocess, shlex
import logging
from django.conf import settings
from pathlib import Path
import tempfile

from files.models import Media

from files.utils.ffmpeg import run_cmd, validate_audio_file

logger = logging.getLogger('dubs')


def create_dub_audio_file(media_id, user_id, media_path, dub_dir_temp):
	"""
	Generates the dub audio file.
	Validates the original audio file, checks the audio bitrate.
	Matches the original audio bitrate for the dub audio file.
	"""

	# get the metadata from the original media file, check the audio bitrate
	try:
		is_valid, error_message, metadata = validate_audio_file(media_path)
		if not is_valid:
			logger.error(f"Invalid audio file source: path={media_path}, media={media_id}, user={user_id}, error='{error_message}'")
			raise RuntimeError(f"Invalid audio file source: path={media_path}, media={media_id}, user={user_id}, error='{error_message}'")
	except Exception as e:
		logger.error(f"Failed to get metadata from media file: path={media_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to get metadata from media file: path={media_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

	audio_bitrate = metadata['bit_rate']
	if audio_bitrate < 64000:
		logger.warning(f"Audio bitrate is too low for dubbing: bitrate={audio_bitrate}, media={media_id}, user={user_id}")

	# Create the dub audio file with ffmpeg
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", media_path,
		"-vn",
		"-c:a", "libmp3lame",
		"-b:a", str(audio_bitrate / 1000) + "k",
		dub_dir_temp,
	]

	try:
		run_cmd(cmd)
		logger.info(f"Successfully created dub audio file: from path={media_path}, to path={dub_dir_temp}, media={media_id}, user={user_id}")
		return temp_dub_path
	except RuntimeError as e:
		logger.error(f"Failed to create dub audio file: from path={media_path}, to path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to create dub audio file: from path={media_path}, to path={dub_dir_temp}, media={media_id}, user={user_id}, error='{str(e)}'") from e
