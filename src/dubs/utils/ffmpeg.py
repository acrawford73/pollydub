import logging
import tempfile
from pathlib import Path

from django.conf import settings

from files.utils.ffmpeg import run_cmd, validate_audio_file

logger = logging.getLogger('dubs')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



def create_dub_audio_file_preview(media_id, user_id, target_language_code, dub_files_temp, voice_name_kokoro):
	"""
	Generates the preview dub audio file for media_detail_tabs > dubs page.
	This function saves the preview dub audio file to the /var/tmp/... folder.
	Returns: dub_path_preview
	"""
	# Get the original bit rate from the media file metadata
	# Media metadata needs to be updated to include video and audio bitrates separately
	# audio_bitrate = int(metadata.get('bit_rate', 0))
	# if audio_bitrate < 64000:
	# 	logger.warning(f"Audio bitrate is too low for dubbing: bitrate={audio_bitrate}, media={media_id}, user={user_id}")

	dub_dir_temp = Path(dub_files_temp)
	wav_files = sorted(dub_dir_temp.glob('*.wav'), key=lambda p: int(p.stem))
	if not wav_files:
		error = f"No dub wav files found: path={dub_dir_temp}, media={media_id}, user={user_id}"
		logger.error(error)
		raise RuntimeError(error)

	# Final location of the generated dub audio wav file in media_files/media{user}/dubs
	# dub_dir = BASE_MEDIA_ROOT / str(user_id) / 'dubs'
	dub_dir = dub_dir_temp
	dub_dir.mkdir(parents=True, exist_ok=True)

	dub_file_preview = f"{media_id}_{target_language_code}_{voice_name_kokoro}.mp3"
	dub_path_preview = dub_dir / f"{dub_file_preview}"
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
			settings.FFMPEG_BIN, '-y',
			'-f', 'concat', '-safe', '0',
			'-i', str(concat_list_path),
			'-c:a', 'libmp3lame', 
			'-b:a', '128k', 
			str(dub_path_preview),
		]
	
		run_cmd(cmd)
	
		return str(dub_path_preview)
	
	except RuntimeError as e:
		error = f"Failed to create preview dub audio MP3file: path={dub_path_preview}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e
	finally:
		if concat_list_path is not None and concat_list_path.exists():
			concat_list_path.unlink(missing_ok=True)


# Deprecated: only saving dub preview MP3
def create_dub_audio_files(media_id, user_id, target_language_code, dub_dir_temp, metadata, voice_name_kokoro):
	"""
	Generates the dub audio file used for inserting into the original video.
	Matches the original audio bitrate from the media file metadata.
	Also create a preview dub file in mp3 format.
	Returns: dub_path, dub_path_preview
	"""

	# Get the original bit rate from the media file metadata
	# Media metadata needs to be updated to include video and audio bitrates separately
	# audio_bitrate = int(metadata.get('bit_rate', 0))
	# if audio_bitrate < 64000:
	# 	logger.warning(f"Audio bitrate is too low for dubbing: bitrate={audio_bitrate}, media={media_id}, user={user_id}")

	dub_dir_temp = Path(dub_dir_temp)
	wav_files = sorted(dub_dir_temp.glob('*.wav'), key=lambda p: int(p.stem))
	if not wav_files:
		error = f"No dub wav files found: path={dub_dir_temp}, media={media_id}, user={user_id}"
		logger.error(error)
		raise RuntimeError(error)

	# Location of the generated dub audio wav file in media_files/media
	dub_dir = BASE_MEDIA_ROOT / str(user_id) / 'dubs'
	dub_dir.mkdir(parents=True, exist_ok=True)

	dub_file = f"{media_id}_{target_language_code}_{voice_name_kokoro}.wav"
	dub_file_preview = f"{media_id}_{target_language_code}_{voice_name_kokoro}.mp3"

	dub_path = dub_dir / f"{dub_file}"
	dub_path_preview = dub_dir / f"{dub_file_preview}"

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
			settings.FFMPEG_BIN, '-y',
			'-f', 'concat', '-safe', '0',
			'-i', str(concat_list_path),
			'-c:a', 'libmp3lame', 
			'-b:a', '128k', 
			str(dub_path_preview),
		]
		run_cmd(cmd)

		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'concat', '-safe', '0',
			'-i', str(concat_list_path),
			'-c:a', 'pcm_s16le', 
			str(dub_path),
		]
		run_cmd(cmd)

		return str(dub_path), str(dub_path_preview)
	except RuntimeError as e:
		error = f"Failed to create dub audio files: path={dub_path}, path_preview={dub_path_preview}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e
	finally:
		if concat_list_path is not None and concat_list_path.exists():
			concat_list_path.unlink(missing_ok=True)
