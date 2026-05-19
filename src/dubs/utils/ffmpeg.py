import logging
import tempfile
from pathlib import Path

from django.conf import settings

from files.utils.ffmpeg import run_cmd, validate_audio_file

logger = logging.getLogger('dubs')


def create_dub_audio_file(media_id, user_id, audio_file_path, dub_dir_temp):
	"""
	Generates the dub audio file.
	Validates the original audio file, checks the audio bitrate.
	Matches the original audio bitrate for the dub audio file.
	"""
	try:
		is_valid, error_message, metadata = validate_audio_file(audio_file_path)
		if not is_valid:
			logger.error(f"Invalid audio file source: path={audio_file_path}, media={media_id}, user={user_id}, error='{error_message}'")
			raise RuntimeError(f"Invalid audio file source: path={audio_file_path}, media={media_id}, user={user_id}, error='{error_message}'")
	except Exception as e:
		logger.error(f"Failed to get metadata from media file: path={audio_file_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to get metadata from media file: path={audio_file_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

	audio_bitrate = metadata['bit_rate']
	if audio_bitrate < 64000:
		logger.warning(f"Audio bitrate is too low for dubbing: bitrate={audio_bitrate}, media={media_id}, user={user_id}")

	dub_dir_temp = Path(dub_dir_temp)
	wav_files = sorted(dub_dir_temp.glob("*.wav"), key=lambda p: int(p.stem))
	if not wav_files:
		logger.error(f"No dub wav files found: path={dub_dir_temp}, media={media_id}, user={user_id}")
		raise RuntimeError(f"No dub wav files found: path={dub_dir_temp}, media={media_id}, user={user_id}")

	output_mp3 = dub_dir_temp / f"{media_id}.mp3"
	concat_list_path = None

	try:
		with tempfile.NamedTemporaryFile(
			mode='w',
			suffix='.txt',
			dir=dub_dir_temp,
			delete=False,
		) as concat_file:
			concat_list_path = Path(concat_file.name)
			for wav_path in wav_files:
				path = wav_path.resolve().as_posix()
				concat_file.write(f"file '{path}'\n")

		cmd = [
			settings.FFMPEG_BIN, "-y",
			"-f", "concat", "-safe", "0",
			"-i", str(concat_list_path),
			"-c:a", "libmp3lame",
			"-b:a", f"{audio_bitrate // 1000}k",
			str(output_mp3),
		]
		run_cmd(cmd)
		logger.info(f"Successfully created dub audio file: from path={audio_file_path}, to path={output_mp3}, media={media_id}, user={user_id}")
		return str(output_mp3)
	except RuntimeError as e:
		logger.error(f"Failed to create dub audio file: from path={audio_file_path}, to path={output_mp3}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to create dub audio file: from path={audio_file_path}, to path={output_mp3}, media={media_id}, user={user_id}, error='{str(e)}'") from e
	finally:
		if concat_list_path is not None and concat_list_path.exists():
			concat_list_path.unlink(missing_ok=True)
