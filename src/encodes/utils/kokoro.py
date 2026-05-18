import logging

from kokoro import KPipeline
import soundfile as sf
import torch

# make sure torch is cpu only and 2 cores only
torch.set_num_threads(2)
torch.set_num_interop_threads(2)
torch.set_grad_enabled(False)

logger = logging.getLogger('dubs')

# Kokoro model codes:
# US 'a' => American English
# GB 'b' => British English
# ES 'e' => Spanish es
# FR 'f' => French fr-fr
# IN 'h' => Hindi hi
# IT 'i' => Italian it
# JP 'j' => Japanese: pip install misaki[ja]
# BR 'p' => Brazilian Portuguese pt-br
# CN 'z' => Mandarin Chinese: pip install misaki[zh]


def generate_dub(media_id, user_id, temp_dub_path, target_language_id, target_language_code):
	""" 
	Generate the dub audio file using Kokoro TTS. 
	Creates wav files in the temporary directory and combines them into a single mp3 file.
	"""
	
	# Get the Voice model language
	voice_language = Voice.objects.get(language=target_language_id, enabled=True)

	if voice_language.language_code == target_language_code:
		lang_code = target_language_code
	else:
		logger.error(f"Unsupported dubbing language: language={target_language_code}, task=dub_task, media={media_id}, user={user_id}")
		raise RuntimeError(f"Unsupported dubbing language: language={target_language_code}, task=dub_task, media={media_id}, user={user_id}")
	
	if voice_language.language_code == 'en':
		lang_code = 'a'
	elif voice_language.language_code == 'en':
		lang_code = 'b'
	elif voice_language.language_code == 'es':
		lang_code = 'e'
	elif voice_language.language_code == 'fr':
		lang_code = 'f'
	elif voice_language.language_code == 'hi':
		lang_code = 'h'
	elif voice_language.language_code == 'it':
		lang_code = 'i'
	elif voice_language.language_code == 'ja':
		lang_code = 'j'
	elif voice_language.language_code == 'pb':
		lang_code = 'p'
	elif voice_language.language_code == 'zh':
		lang_code = 'z'
	else:
		logger.error(f"Unsupported dubbing language: language={target_language_code}, task=dub_task, media={media_id}, user={user_id}")
		raise RuntimeError(f"Unsupported dubbing language: language={target_language_code}, task=dub_task, media={media_id}, user={user_id}")

	pipeline = KPipeline(lang_code=lang_code)

	# get segments based on stt_type and combine into separate sentences.
	if stt_type = 'tc':
		sentences = TranscriptionSegment.objects.filter(media=media.id).order_by('idx')
	elif stt_type = 'tl':
		sentences = TranslationSegment.objects.filter(media=media.id).order_by('idx')
	dub_text = "\n".join([segment.text or "" for segment in segments])
	dub_text = segments_text.replace("\n", " ")

	dub_dir_temp = Path('/var/tmp') / str(user_id) / 'dubs' / str(media_id)
	dub_dir = BASE_MEDIA_ROOT / str(user_id) / 'dubs' / str(media_id)
	dub_dir.mkdir(parents=True, exist_ok=True)
	dub_file = f"{media.id}_{target_language_code}_dub"
	dub_path = dub_dir / f"{dub_file} + ".mp3"

	# Save the wav files in the temporary directory
	kokoro_sample_rate = 24000
	with tempfile.TemporaryDirectory(delete=True, prefix=dub_file):
		generator = pipeline(dub_text, voice=voice_name_kokoro, speed=1, split_pattern=r'\n+')
		for i, (gs, ps, audio) in enumerate(generator):
			logger.debug(f"Kokoro: {i}, gs={gs}, ps={ps}")
			sf.write(str(dub_dir_temp / f'{i}.wav'), audio, kokoro_sample_rate)

	# get the originalaudio bitrate of the media file
	# audio_bitrate = get_audio_bitrate(media.media_file.path)

	# combine all the temporary wav files into a single mp3 file
	# use the same original bitrate of the media file
	cmd = [
		settings.FFMPEG_BIN, "-y",
		"-i", "concat:" + str(dub_dir_temp) + "/*.wav",
		"-c:a", "libmp3lame",
		"-b:a", "128k",
		dub_path,
	]
	try:
		run_cmd(cmd)
		logger.debug(f"Successfully combined temporary wav files into a single audio file: path={dub_path}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.error(f"Failed to combine temporary wav files into a single audio file: path={dub_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to combine temporary wav files into a single audio file: path={dub_path}, media={media_id}, user={user_id}, error='{e}'") from e

	# save the dub audio file to the media object
	with open(dub_path, 'rb') as f:
		media.dub_file.save(dub_file, ContentFile(f.read()), save=False)
		media.save(update_fields=['dub_file'])
	logger.info(f"Dub audio file saved: path={dub_path}, language={target_language_code}, media={media_id}, user={user_id}")

	# Delete the temporary folder of wav files
	cleanup_dub_temp_files(dub_dir_temp)

	return dub_path
