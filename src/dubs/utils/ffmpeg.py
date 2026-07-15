import json
import logging
import tempfile
from pathlib import Path

from django.conf import settings
from django.db.models import Max, Min

from dubs.models import Dub, DubPlaylist
from files.models import Media
from translations.models import Translation, TranslationSegment

from files.utils.ffmpeg import run_cmd, validate_audio_file

logger = logging.getLogger('dubs')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)

KOKORO_SAMPLE_RATE = 24000

    
# def extract_audio_original_wav(src_path, out_path, media_id, user_id):
# 	"""
# 	This method is used for dubbed audio generation
# 	24-bit, same sample rate, same channels
# 	Use only Center,Left,Right channels for spoken audio in 5.1/7.1 surround. Add dub to center channel.
# 	Returns: out_path
# 	"""
# 	cmd = [
# 		settings.FFMPEG_BIN, "-y",
# 		"-i", src_path,
# 		"-vn",
# 		"-c:a", "pcm_s24le",
# 		"-threads", str(settings.FFMPEG_THREADS),
# 		out_path,
# 	]

# 	try:
# 		run_cmd(cmd)
# 		logger.info(f"Successfully extracted original audio for dubbing: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}")
# 		return out_path
# 	except RuntimeError as e:
# 		error_msg = f"Failed to extract original audio for dubbing: from path={src_path}, to path={out_path}, media={media_id}, user={user_id}, error='{e}'"
# 		logger.error(error_msg)
# 		raise RuntimeError(error_msg) from e


# ------------------------------------------------------------
# These functions stitch the dubbed audio WAV files into the audio of the original media file.
# Uses dubs.DubPlaylist as a timeline template.
# These are called by encodes.utils.ffmpeg
# ------------------------------------------------------------

def dub_voiceover(media_id, user_id, dub_id, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub voiceover audio file for 'encode_caption_dub_task'.
	Grabs the dub audio files from the DubPlaylist.
	Returns: dub_voiceover_path
	"""
	DUB_MEDIA_PATH = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs'
	DUB_MEDIA_PATH.mkdir(parents=True, exist_ok=True)
	dub_voiceover_filename = f"{dub_id}_voiceover.wav"

	# Make sure the dub record exists
	try:
		dub = Dub.objects.get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	dub_media = Path(dub_media_path)

	# Get the related dub playlist
	dub_playlist = DubPlaylist.objects.filter(dub=dub).order_by('idx')
	if not dub_playlist:
		error_msg = f"No dub playlist found: dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.debug(f"Dub playlist found: dub={dub.id}, media={media_id}, user={user_id}")

	# Build a list of dictionaries from the dub playlist query result
	dub_audio_list = [
		{
			"idx": item.idx,
			"start_time": item.start_time,
			"dub_file": item.dub_file,
		}
		for item in dub_playlist
	]

	# Silent base track spans the translation timeline (first segment start through final segment end).
	try:
		translation = Translation.objects.get(
			media=dub.media,
			target_language=dub.target_language,
			status=Translation.Status.COMPLETE,
		)
	except Translation.DoesNotExist:
		error_msg = f"Translation not found: target_language={translation.target_language.language_code}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	segment_bounds = TranslationSegment.objects.filter(translation=translation).aggregate(min_start=Min('start'), max_end=Max('end'))

	translation_start = segment_bounds['min_start']
	translation_end = segment_bounds['max_end']
	if translation_start is None or translation_end is None:
		error_msg = f"No translation segments found: translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	silent_duration = round(float(translation_end) - float(translation_start), 3)
	if silent_duration <= 0:
		error_msg = f"Invalid translation duration: start={translation_start}, end={translation_end}, translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	silent_wav_path = dub_media / "_silent_base.wav"
	try:
		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'lavfi',
			'-i', f'anullsrc=r={KOKORO_SAMPLE_RATE}:cl=mono',
			'-t', str(silent_duration),
			'-c:a', 'pcm_s16le',
			str(silent_wav_path),
		]
		run_cmd(cmd)
		logger.debug(f"Silent base WAV file created: path={silent_wav_path}, duration={silent_duration}s, translation_start={translation_start}, translation_end={translation_end}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error = f"Failed to create silent base WAV: path={silent_wav_path}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e

	dub_media.mkdir(parents=True, exist_ok=True)
	dub_wav_path = dub_media / f"{media_id}_{target_language_code}_{voice_name_kokoro}.wav"

	try:
		cmd = [settings.FFMPEG_BIN, '-y', '-i', str(silent_wav_path)]
		for item in dub_audio_list:
			cmd.extend(['-i', str(dub_media / item['dub_file'])])

		filter_parts = []
		mix_labels = ['[0:a]']
		for i, item in enumerate(dub_audio_list):
			input_idx = i + 1
			offset_sec = round(float(item['start_time']) - float(translation_start), 3)
			if offset_sec < 0:
				error = f"Dub playlist start_time precedes translation start: idx={item['idx']}, start_time={item['start_time']}, translation_start={translation_start}, dub={dub.id}, media={media_id}, user={user_id}"
				logger.error(error)
				raise RuntimeError(error)
			delay_ms = int(round(offset_sec * 1000))
			label = f'd{i}'
			filter_parts.append(f'[{input_idx}:a]adelay={delay_ms}|{delay_ms}[{label}]')
			mix_labels.append(f'[{label}]')
			logger.debug(f"Dub audio stitch offset: idx={item['idx']}, start_time={item['start_time']}, offset_sec={offset_sec}, delay_ms={delay_ms}, dub={dub.id}, media={media_id}, user={user_id}")

		mix_input_count = len(mix_labels)
		filter_parts.append(
			f'{"".join(mix_labels)}amix=inputs={mix_input_count}:duration=longest:dropout_transition=0:normalize=0[out]'
		)
		cmd.extend([
			'-filter_complex', ';'.join(filter_parts),
			'-map', '[out]',
			'-ar', str(KOKORO_SAMPLE_RATE),
			'-c:a', 'pcm_s16le',
			str(dub_wav_path),
		])
		run_cmd(cmd)
		logger.info(f"Combined dub audio WAV created: path={dub_wav_path}, clips={len(dub_audio_list)}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error = f"Failed to stitch dub audio into silent base WAV: path={dub_wav_path}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e

	return dub_wav_path


# Replace and Track methods can use the same function

def dub_replace(media_id, user_id, dub_id, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub replace audio file for 'encode_caption_dub_task'.
	Grabs the dub audio files from the DubPlaylist.
	Returns: dub_path
	"""

	# Make sure the dub record exists
	try:
		dub = Dub.objects.get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	return dub.id


def dub_track(media_id, user_id, dub_id, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub tracks audio file for 'encode_caption_dub_task'.
	Grabs the dub audio files from the DubPlaylist.
	Returns: dub_wav_path
	"""

	# Make sure the dub record exists
	try:
		dub = Dub.objects.get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	
	return dub.id


# ------------------------------------------------------------
# Dubbed audio files from the DubPlaylist.
# ------------------------------------------------------------

def create_dub_audio_from_dub_playlist(media_id, user_id, dub_id, target_language_code, voice_name_kokoro):
	"""
	Generates the dub audio preview file (MP3) from the DubPlaylist.
	Returns: dub_out_path
	"""
	# Make sure the dub record exists
	try:
		dub = Dub.objects.get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# dub_media_path = Path(dub_media_path)
	dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)

	# Get the related dub playlist
	dub_playlist = DubPlaylist.objects.filter(dub=dub).order_by('idx')
	if not dub_playlist:
		error_msg = f"No dub playlist found: dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.debug(f"Dub playlist found: dub={dub.id}, media={media_id}, user={user_id}")

	# Build a list of dictionaries from the dub playlist query result
	dub_audio_list = [
		{
			"idx": item.idx,
			"start_time": item.start_time,
			"dub_file": item.dub_file,
		}
		for item in dub_playlist
	]

	# Verify the existence of all audio files in the playlist
	missing = 0
	for item in dub_audio_list:
		dub_audio_file = dub_media_path / item["dub_file"]
		if not dub_audio_file.exists():
			logger.debug(f"Dub audio file missing: path={dub_audio_file}, dub={dub.id}, media={media_id}, user={user_id}")
			missing += 1
		else:
			logger.debug(f"Dub audio file found: idx={item['idx']}, path={dub_audio_file}, start_time={item['start_time']}, dub={dub.id}, media={media_id}, user={user_id}")
	if missing > 0:
		error_msg = f"Dub audio files missing: {missing}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.info(f"Dub audio files found: {len(dub_audio_list)}, dub={dub.id}, media={media_id}, user={user_id}")

	# Silent base track spans the translation timeline (first segment start through final segment end).
	try:
		translation = Translation.objects.get(
			media=dub.media,
			target_language=dub.target_language,
			status=Translation.Status.COMPLETE,
		)
	except Translation.DoesNotExist:
		error_msg = f"Translation not found: dub={dub.id}, media={media_id}, user={user_id}, target_language={target_language_code}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	segment_bounds = TranslationSegment.objects.filter(translation=translation).aggregate(
		min_start=Min('start'),
		max_end=Max('end'),
	)
	translation_start = segment_bounds['min_start']
	translation_end = segment_bounds['max_end']
	if translation_start is None or translation_end is None:
		error_msg = f"No translation segments found: translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	silent_duration = round(float(translation_end) - float(translation_start), 3)
	if silent_duration <= 0:
		error_msg = f"Invalid translation duration: start={translation_start}, end={translation_end}, translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	silent_wav_path = dub_media_path / "_silent_base.wav"
	try:
		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'lavfi',
			'-i', f'anullsrc=r={KOKORO_SAMPLE_RATE}:cl=mono',
			'-t', str(silent_duration),
			'-c:a', 'pcm_s24le',
			str(silent_wav_path),
		]
		run_cmd(cmd)
		logger.debug(f"Silent base WAV file created: path={silent_wav_path}, duration={silent_duration}s, translation_start={translation_start}, translation_end={translation_end}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error_msg = f"Failed to create silent base WAV: path={silent_wav_path}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e

	### Merge the dubbed audio into the silent base WAV file.
	
	dub_media_path.mkdir(parents=True, exist_ok=True)
	dub_out_path = dub_media_path / f"{media_id}_{target_language_code}_{voice_name_kokoro}.wav"

	try:
		cmd = [settings.FFMPEG_BIN, '-y', '-i', str(silent_wav_path)]
		for item in dub_audio_list:
			cmd.extend(['-i', str(dub_media_path / item['dub_file'])])

		filter_parts = []
		mix_labels = ['[0:a]']
		for i, item in enumerate(dub_audio_list):
			input_idx = i + 1
			offset_sec = round(float(item['start_time']) - float(translation_start), 3)
			if offset_sec < 0:
				error_msg = f"Dub playlist start_time precedes translation start: idx={item['idx']}, start_time={item['start_time']}, translation_start={translation_start}, dub={dub.id}, media={media_id}, user={user_id}"
				logger.error(error_msg)
				raise RuntimeError(error_msg)
			delay_ms = int(round(offset_sec * 1000))
			label = f'd{i}'
			filter_parts.append(f'[{input_idx}:a]adelay={delay_ms}|{delay_ms}[{label}]')
			mix_labels.append(f'[{label}]')
			logger.debug(f"Dub audio stitch offset: idx={item['idx']}, start_time={item['start_time']}, offset_sec={offset_sec}, delay_ms={delay_ms}, dub={dub.id}, media={media_id}, user={user_id}")

		mix_input_count = len(mix_labels)
		filter_parts.append(
			f'{"".join(mix_labels)}amix=inputs={mix_input_count}:duration=longest:dropout_transition=0:normalize=0[out]'
		)
		cmd.extend([
			'-filter_complex', ';'.join(filter_parts),
			'-map', '[out]',
			'-ar', str(KOKORO_SAMPLE_RATE),
			# '-c:a', 'pcm_s24le',
			'-c:a', 'libmp3lame', 
			'-b:a', '128k',
			'-threads', str(settings.FFMPEG_THREADS),
			str(dub_out_path),
		])
		run_cmd(cmd)
		logger.info(f"Combined dub audio file created: path={dub_out_path}, clips={len(dub_audio_list)}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error_msg = f"Failed to stitch dub audio into silent audio file: path={dub_out_path}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e

	return dub_out_path


# Deprecated
def create_dub_audio_file(media_id, user_id, target_language_code, dub_files_temp, voice_name_kokoro):
	"""
	Generates the dub audio file the three dubbing methods.
	This function saves the dub audio file to the user's audio folder.
	Returns: dub_path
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

	# Final location of the generated dub audio wav file
	# dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs'
	dub_dir = dub_dir_temp
	dub_dir.mkdir(parents=True, exist_ok=True)

	dub_file = f"{media_id}_{target_language_code}_{voice_name_kokoro}.aac"
	dub_path = dub_dir / f"{dub_file}"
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
			'-c:a', 'aac', 
			'-b:a', '128k', 
			'-af', 'loudnorm',
			'-threads', str(settings.FFMPEG_THREADS),
			str(dub_path),
		]
	
		run_cmd(cmd)
	
		return str(dub_path)
	
	except RuntimeError as e:
		error = f"Failed to create dub audio file: path={dub_path}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e
	finally:
		if concat_list_path is not None and concat_list_path.exists():
			concat_list_path.unlink(missing_ok=True)


# Deprecated
def create_dub_audio_file_preview(media_id, user_id, target_language_code, dub_files_temp, voice_name_kokoro):
	"""
	Generates the preview dub audio file for media_detail > dubs page.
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

	# Final location of the generated dub audio wav file
	# dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs'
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
			'-af', 'loudnorm',
			'-threads', str(settings.FFMPEG_THREADS),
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


# Deprecated
def create_dub_audio_files(media_id, user_id, target_language_code, dub_dir_temp, voice_name_kokoro):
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
	dub_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs'
	dub_dir.mkdir(parents=True, exist_ok=True)

	dub_file = f"{media_id}_{target_language_code}_{voice_name_kokoro}.aac"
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

		# Dub MP3 Preview
		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'concat', '-safe', '0',
			'-i', str(concat_list_path),
			'-c:a', 'libmp3lame', 
			'-b:a', '128k', 
			'-af', 'loudnorm',
			'-threads', str(settings.FFMPEG_THREADS),
			str(dub_path_preview),
		]
		run_cmd(cmd)

		# Dub AAC
		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'concat', '-safe', '0',
			'-i', str(concat_list_path),
			'-c:a', 'aac', 
			'-b:a', '128k',
			'-threads', str(settings.FFMPEG_THREADS),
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
