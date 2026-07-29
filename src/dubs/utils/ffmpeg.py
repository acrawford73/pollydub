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

KOKORO_SAMPLE_RATE = settings.KOKORO_SAMPLE_RATE


def verify_dubbed_audio_files_exist(media_id, user_id, dub_id, playlist):
	"""
	Verify the existence of all audio files in the dub playlist.
	Returns: True if all audio files exist, False otherwise.
	"""
	dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub_id)
	for audio in playlist:
		audio_file = dub_media_path / audio.dub_file
		if not audio_file.exists():
			logger.error(f"Dubbed audio WAV file missing: path={audio_file}, dub={dub_id}, media={media_id}, user={user_id}")
			return False
		logger.debug(f"Dubbed source audio WAV file found: path={audio_file}, dub={dub_id}, media={media_id}, user={user_id}")
	logger.info(f"Dubbed source audio WAV files verified successfully: found {len(playlist)} files, dub={dub_id}, media={media_id}, user={user_id}")
	return True


# ------------------------------------------------------------
# These functions stitch the dubbed audio WAV files into the audio of the original audio file.
# Uses dubs.DubPlaylist as the timeline template.
# These are called by encodes.utils.ffmpeg when the user selects a dub for encoding.
# The audio files are prepared when the user generates a dubbed encode, 
#   so that disk space is preserved until a dubbed encode is created.
# ------------------------------------------------------------


def create_dub_audio(media_id, user_id, dub_id, dub_type, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub audio file, based on the context purpose.
	Dub types: 'preview', 'voiceover', 'replace', 'track'
	Changed to context-based for code reuse.
	Grabs the dub audio files from the DubPlaylist.
	Database: dubs.Dub.dub_file_preview
	Returns: dub_out_path
	"""
	# Make sure the dub record exists first
	try:
		dub = Dub.objects.get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Does this dub file already exist? If so, abort the task.
	if dub_type == 'preview':
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.mp3"
	else:
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.wav"
	if dub_out_path.exists():
		logger.info(f"Dub file already exists, skipping task: context={context}, path={dub_out_path}, dub={dub.id}, media={media_id}, user={user_id}")
		return dub.id

	dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
	dub_media_path.mkdir(parents=True, exist_ok=True)

	# Get the related dub playlist
	dub_playlist = DubPlaylist.objects.filter(dub=dub).order_by('idx')
	if not dub_playlist:
		error_msg = f"No dub playlist found: dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.debug(f"Dub playlist found: dub={dub.id}, media={media_id}, user={user_id}")

	# Build a list of dictionaries from the dub playlist query result
	dub_playlist_list = [
		{
			"idx": item.idx,
			"start_time": item.start_time,
			"dub_file": item.dub_file,
		}
		for item in dub_playlist
	]

	# Verify the existence of all audio files in the playlist
	if not verify_dubbed_audio_files_exist(media_id, user_id, dub_id, dub_playlist_list):
		error_msg = f"Dubbed audio WAV files verification failed: dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.info(f"Dubbed audio WAV files found: {len(dub_playlist_list)}, dub={dub.id}, media={media_id}, user={user_id}")

	# Silent base track spans the translation timeline (first segment start through final segment end).
	try:
		translation = Translation.objects.get(
			media=dub.media,
			target_language=dub.target_language,
			status=Translation.Status.COMPLETE,
		)
	except Translation.DoesNotExist:
		error_msg = f"Translation not found: target_language={target_language_code}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	segment_bounds = TranslationSegment.objects.filter(translation=translation).aggregate(
		min_start=Min('start'),
		max_end=Max('end'),
	)
	translation_start = segment_bounds['min_start']
	translation_end = segment_bounds['max_end']
	if translation_start is None or translation_end is None:
		error_msg = f"Translation segments not found: translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# --------------------------------------------------------------------------------
	# Generate the respective dubbed audio file based on the Dub type
	# This audio file substitutes the source media's audio with the dubbed audio.
	# --------------------------------------------------------------------------------
	
	# Previews are MP3 format; others are WAV format.
	if dub_type == 'PREVIEW':
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.mp3"
	else:
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.wav"

	# Create the silent base WAV file.
	silent_duration = round(float(translation_end) - float(translation_start), 3)
	if silent_duration <= 0:
		error_msg = f"Invalid translation duration: start={translation_start}, end={translation_end}, translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	logger.debug(f"Silent base WAV file duration: duration={silent_duration}s, translation_start={translation_start}, translation_end={translation_end}, dub={dub.id}, media={media_id}, user={user_id}")

	silent_wav_path = dub_media_path / 'silent.wav'
	try:
		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'lavfi',  # virtual filter source from libavfilter input layer
			'-i', f'anullsrc=r={KOKORO_SAMPLE_RATE}:cl=mono',  # null audio source
			'-t', str(silent_duration),
			'-ac', '1',
			'-ar', str(KOKORO_SAMPLE_RATE),
			'-c:a', 'pcm_s24le',
			'-threads', str(settings.FFMPEG_THREADS),
			str(silent_wav_path),
		]
		run_cmd(cmd)
		logger.debug(f"Silent base WAV file created: path={silent_wav_path}, duration={silent_duration}s, translation_start={translation_start}, translation_end={translation_end}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error_msg = f"Failed to create silent base WAV: path={silent_wav_path}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e

	# Merge the dubbed audio with the source audio file.
	try:
		if dub_type == Dub.DubType.VOICEOVER:
			media = Media.objects.get(pk=media_id).only('audio_file_dub')
			audio_file_dub_path = media.audio_file_dub.path
			cmd = [settings.FFMPEG_BIN, '-y', '-i', str(audio_file_dub_path)]
		else:
			cmd = [settings.FFMPEG_BIN, '-y', '-i', str(silent_wav_path)]

		for item in dub_playlist_list:
			cmd.extend(['-i', str(dub_media_path / item['dub_file'])])

		filter_parts = []
		mix_labels = ['[0:a]']
		for i, item in enumerate(dub_playlist_list):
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
		
		# Previews are MP3, others are WAV.
		if dub_type == 'PREVIEW':
			cmd.extend([
				'-filter_complex', ';'.join(filter_parts),
				'-map', '[out]',
				'-ac', '1',
				'-ar', str(KOKORO_SAMPLE_RATE),
				'-c:a', 'libmp3lame',
				'-b:a', '128k',
				'-threads', str(settings.FFMPEG_THREADS),
				str(dub_out_path),
			])
		else:
			cmd.extend([
				'-filter_complex', ';'.join(filter_parts),
				'-map', '[out]',
				'-ac', '1',
				'-ar', str(KOKORO_SAMPLE_RATE),
				'-c:a', 'pcm_s24le',
				'-threads', str(settings.FFMPEG_THREADS),
				str(dub_out_path),
			])
		
		run_cmd(cmd)

		if dub_type == Dub.DubType.VOICEOVER:
			logger.info(f"Voiceover dubbed audio file created successfully: dub_type={dub_type}, path={dub_out_path}, files={len(dub_playlist_list)}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}")
		elif dub_type == 'PREVIEW':
			logger.info(f"Preview dubbed audio file created successfully: dub_type={dub_type}, path={dub_out_path}, files={len(dub_playlist_list)}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}")
		else:
			logger.info(f"Replace or Track dubbed audio file created successfully: dub_type={dub_type}, path={dub_out_path}, files={len(dub_playlist_list)}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}")
		return dub_out_path

	except RuntimeError as e:
		error_msg = f"Failed to combine dubbed audio with source audio file: dub_type={dub_type}, path={dub_out_path}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e



################################################################################
# deprecated now - all handled in create_dub_audio()
################################################################################

def create_dub_preview(media_id, user_id, dub_id, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub preview audio file.
	Grabs the dub audio files from the DubPlaylist.
	Database: dubs.Dub.dub_file_preview
	Returns: dub_out_path
	"""
	# Make sure the dub record exists first
	try:
		dub = Dub.objects.get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	dub_media_path = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub.id)
	dub_media_path.mkdir(parents=True, exist_ok=True)

	# Get the related dub playlist
	dub_playlist = DubPlaylist.objects.filter(dub=dub).order_by('idx')
	if not dub_playlist:
		error_msg = f"No dub playlist found: dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.debug(f"Dub playlist found: dub={dub.id}, media={media_id}, user={user_id}")

	# Build a list of dictionaries from the dub playlist query result
	dub_playlist_list = [
		{
			"idx": item.idx,
			"start_time": item.start_time,
			"dub_file": item.dub_file,
		}
		for item in dub_playlist
	]

	# Verify the existence of all audio files in the playlist
	if not verify_dubbed_audio_files_exist(media_id, user_id, dub_id, dub_playlist_list):
		error_msg = f"Dubbed audio WAV files verification failed: dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)
	else:
		logger.info(f"Dubbed audio WAV files found: {len(dub_playlist_list)}, dub={dub.id}, media={media_id}, user={user_id}")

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

	# Create the silent base WAV file.
	silent_duration = round(float(translation_end) - float(translation_start), 3)
	if silent_duration <= 0:
		error_msg = f"Invalid translation duration: start={translation_start}, end={translation_end}, translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	silent_wav_path = dub_media_path / 'silent.wav'
	try:
		cmd = [
			settings.FFMPEG_BIN, '-y',
			'-f', 'lavfi',  # virtual filter source from libavfilter input layer
			'-i', f'anullsrc=r={KOKORO_SAMPLE_RATE}:cl=mono',  # null audio source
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

	# Merge the dubbed audio into the silent base WAV file.
	dub_out_path = dub_media_path / f"{media_id}_{target_language_code}_{voice_name_kokoro}.mp3"

	try:
		cmd = [settings.FFMPEG_BIN, '-y', '-i', str(silent_wav_path)]
		for item in dub_playlist_list:
			cmd.extend(['-i', str(dub_media_path / item['dub_file'])])

		filter_parts = []
		mix_labels = ['[0:a]']
		for i, item in enumerate(dub_playlist_list):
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
			'-c:a', 'libmp3lame',
			'-b:a', '128k',
			'-threads', str(settings.FFMPEG_THREADS),
			str(dub_out_path),
		])
		run_cmd(cmd)
		logger.info(f"Preview dubbed audio file created successfully: path={dub_out_path}, files={len(dub_playlist_list)}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}")
		return dub_out_path
	
	except RuntimeError as e:
		error_msg = f"Failed to combine dubbed audio with silent audio file: path={dub_out_path}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e


def create_dub_voiceover(media_id, user_id, dub_id, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub voiceover audio file.
	Grabs the dub audio files from the DubPlaylist.
	Database: dubs.Dub.dub_file_voiceover
	Returns: dub_path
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
			'-c:a', 'pcm_s24le',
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
			'-c:a', 'pcm_s24le',
			str(dub_wav_path),
		])
		run_cmd(cmd)
		logger.info(f"Combined dub audio WAV created: path={dub_wav_path}, clips={len(dub_audio_list)}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error = f"Failed to stitch dub audio into silent base WAV: path={dub_wav_path}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e

	return dub_wav_path


def create_dub_audio(media_id, user_id, dub_id, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub audio file. 'Replace' and 'Track' dub types use this same function.
	This audio file is for 'replace' and 'track' dub types.
	Grabs the dub audio files from the DubPlaylist.
	Database: dubs.Dub.dub_file
	Returns: dub_path
	"""
	DUB_MEDIA_PATH = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'dubs' / str(dub_id)
	DUB_MEDIA_PATH.mkdir(parents=True, exist_ok=True)
	dub_voiceover_filename = f"{dub_id}_rt.wav"

	# Make sure the dub record exists first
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
			'-ar', str(KOKORO_SAMPLE_RATE),
			'-c:a', 'pcm_s24le',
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
			'-c:a', 'pcm_s24le',
			str(dub_wav_path),
		])
		run_cmd(cmd)
		logger.info(f"Combined dub audio WAV created: path={dub_wav_path}, clips={len(dub_audio_list)}, dub={dub.id}, media={media_id}, user={user_id}")
	except RuntimeError as e:
		error = f"Failed to stitch dub audio into silent base WAV: path={dub_wav_path}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error)
		raise RuntimeError(error) from e

	return dub_path
