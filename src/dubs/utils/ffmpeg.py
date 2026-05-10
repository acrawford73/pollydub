import os, json, subprocess, shlex
import logging
from django.conf import settings
from pathlib import Path
import tempfile

from files.utils.ffmpeg import run_cmd

from dubs.models import Voice

from kokoro_onnx import Kokoro

logger = logging.getLogger('dubs')


def generate_dub_audio_file(media_id, user_id, media_path, temp_dub_path, voice_name_kokoro):
	""" Generate the dub audio file. """
	# Get the voice
	try:
		voice = Voice.objects.get(voice_name_kokoro=voice_name_kokoro, enabled=True)
	except Voice.DoesNotExist:
		logger.error(f"Voice not found: voice_name_kokoro={voice_name_kokoro}, media={media_id}, user={user_id}")
		raise RuntimeError(f"Voice not found: voice_name_kokoro={voice_name_kokoro}, media={media_id}, user={user_id}")

	# get the metadata from the media file, check the audio bitrate
	try:
		is_valid, error_message, metadata = validate_audio_file(media_path)
	except Exception as e:
		logger.error(f"Failed to get metadata from media file: path={media_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to get metadata from media file: path={media_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

	# get the audio bitrate
	audio_bitrate = metadata['bit_rate']
	if audio_bitrate < 128000:
		logger.warning(f"Audio bitrate is too low: bitrate={audio_bitrate}, media={media_id}, user={user_id}")

	# Generate the dub audio file with ffmpeg
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", media_path,
		"-vn",
		"-c:a", "libmp3lame",
		"-b:a", str(audio_bitrate / 1000) + "k",
		temp_dub_path,
	]

	try:
		run_cmd(cmd)
		logger.info(f"Successfully generated dub audio file: from path={media_path}, to path={temp_dub_path}, media={media_id}, user={user_id}")
		return temp_dub_path
	except RuntimeError as e:
		logger.error(f"Failed to generate dub audio file: from path={media_path}, to path={temp_dub_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to generate dub audio file: from path={media_path}, to path={temp_dub_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

