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
		audio_file = dub_media_path / audio['dub_file']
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

# ------------------------------------------------------------
# Three dub types:
# 1. 'Voiceover' - attenuate original language volume, merge dub audio with media audio stream.
# 2. 'Replace' - replace audio stream with dub audio.
# 3. 'Track' - insert dubbed audio into secondary audio program stream(s).
# ------------------------------------------------------------

def create_dub_audio(media_id, user_id, dub_id, dub_type, target_language_code, dub_media_path, voice_name_kokoro):
	"""
	Prepares the dub audio file, based on the context purpose.
	Dub types: 'preview', 'voiceover', 'replace', 'track'
	Changed to dub_type based for code reuse.
	Grabs the dub audio files from the DubPlaylist.
	Database: dubs.Dub.dub_file_preview
	Returns: dub_out_path
	"""

	# TODO: Examine record existence check overuse
	# It exists because dub_id is already passed to it.

	# Make sure the dub record exists first
	try:
		dub = Dub.objects.select_related('media', 'target_language', 'voice').get(pk=dub_id)
		logger.debug(f"Dub record found: dub={dub.id}, media={media_id}, user={user_id}")
	except Dub.DoesNotExist:
		error_msg = f"Dub record not found: dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Does this dub file already exist? If so, abort the task.
	if dub_type == 'Preview':
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.mp3"
	else:
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.wav"
	if dub_out_path.exists():
		logger.info(f"Dub file already exists, skipping task: dub_type={dub_type}, path={dub_out_path}, dub={dub.id}, media={media_id}, user={user_id}")
		return dub_out_path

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
			'idx': item.idx,
			'start_time': item.start_time,
			'dub_file': item.dub_file,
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

	# Track spans the translation timeline (first segment start through final segment end).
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
	
	# Previews are MP3 format; all others are WAV format.
	if dub_type == 'Preview':
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.mp3"
	else:
		dub_out_path = dub_media_path / f"{dub_id}_{target_language_code}_{voice_name_kokoro}.wav"

	# Only Preview, Replace, and Track types need a silent WAV file.
	if dub_type != Dub.DubType.VOICEOVER:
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
			logger.debug(f"Silent WAV file created: path={silent_wav_path}, duration={silent_duration}s, translation_start={translation_start}, translation_end={translation_end}, dub={dub.id}, media={media_id}, user={user_id}")
		except RuntimeError as e:
			error_msg = f"Failed to create silent WAV: path={silent_wav_path}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
			logger.error(error_msg)
			raise RuntimeError(error_msg) from e

	# Merge the dubbed audio with the source audio file.
	try:
		if dub_type == Dub.DubType.VOICEOVER:
			audio_file_dub_path = Path(dub.media.audio_file_dub.path)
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
		filter_parts.append(f'{"".join(mix_labels)}amix=inputs={mix_input_count}:duration=longest:dropout_transition=0:normalize=0[out]')

		# Previews are MP3, others are WAV.

		# These two commands are the same except for format. Visually better written this way.
		if dub_type == 'Preview':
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

		# cmd.extend([
		# 	'-filter_complex', ';'.join(filter_parts),
		# 	'-map', '[out]',
		# 	'-ac', '1',
		# 	'-ar', str(KOKORO_SAMPLE_RATE),
		# ])

		# if dub_type == 'Preview':
		# 	cmd.extend([
		# 		'-c:a', 'libmp3lame',
		# 		'-b:a', '128k',
		# 	])
		# else:
		# 	cmd.extend([
		# 		'-c:a', 'pcm_s24le',
		# 	])
		
		# cmd.extend([
		# 	'-threads', str(settings.FFMPEG_THREADS),
		# 	str(dub_out_path),
		# ])
		
		run_cmd(cmd)

		if dub_type == 'Preview':
			logger.info(f"Preview dubbed audio file created successfully: dub_type={dub_type}, path={dub_out_path}, files={len(dub_playlist_list)}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}")
		elif dub_type == Dub.DubType.VOICEOVER:
			logger.info(f"Voiceover dubbed audio file created successfully: dub_type={dub_type}, path={dub_out_path}, files={len(dub_playlist_list)}, dub={dub.id}, media={media_id}, user={user_id}")
		else:
			logger.info(f"Replace or Track dubbed audio file created successfully: dub_type={dub_type}, path={dub_out_path}, files={len(dub_playlist_list)}, duration={silent_duration}s, dub={dub.id}, media={media_id}, user={user_id}")
		
		if dub_type != Dub.DubType.VOICEOVER:
			silent_wav_path.unlink(missing_ok=True)
		
		return dub_out_path

	except RuntimeError as e:
		error_msg = f"Failed to combine dubbed audio with source audio file: dub_type={dub_type}, path={dub_out_path}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e
