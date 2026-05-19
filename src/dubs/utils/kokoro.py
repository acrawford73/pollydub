import logging
import shutil
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile

from files.models import Media
from languages.models import Language
from transcriptions.models import TranscriptionSegment
from translations.models import TranslationSegment
from dubs.models import Voice

from files.utils.ffmpeg import run_cmd
from dubs.utils.ffmpeg import create_dub_audio_file

from kokoro import KPipeline
import soundfile as sf
import torch

# make sure torch is cpu only and 2 cores only
torch.set_num_threads(2)
torch.set_num_interop_threads(2)
torch.set_grad_enabled(False)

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

logger = logging.getLogger('dubs')

KOKORO_MODELS_PATH = Path(settings.KOKORO_MODELS_PATH)


def cleanup_dub_temp_folder(dub_dir_temp, media_id, user_id):
	"""
	Delete the temporary folder of wav files.
	Path: /var/tmp/<user_id>/dubs/<media_id>
	Only the leaf directory named <media_id> is removed; parent paths (user, dubs) are kept.
	"""
	try:
		p = Path(dub_dir_temp).resolve()
		if p.is_file():
			p = p.parent
		mid = str(media_id)
		# Delete only .../dubs/<media_id>, never a parent like .../dubs.
		target = p if p.name == mid else p / mid
		if target.is_dir():
			shutil.rmtree(target, ignore_errors=True)
			logger.debug(f"Deleted temporary dub folder: path={target}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete temporary dub folder: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to delete temporary dub folder: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'") from e


def create_dub(media_id, user_id, target_language_id, target_language_code, voice_name_kokoro, stt_type):
	""" 
	Generate the dub audio files using Kokoro TTS. 
	Creates wav files in the temporary folder.
	Combines them into a single mp3 file.
	Returns the path to the finished dub audio MP3 file.
	"""
	
	# Get the Voice model language
	voice = Voice.objects.get(voice_name_kokoro=voice_name_kokoro, enabled=True)

	if voice.language.language_code == target_language_code:
		voice_language_code = target_language_code
	else:
		logger.error(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")
		logger.warning("Acceptable languages for dubbing: en, es, fr, hi, it, ja, pb, zh")
		raise RuntimeError(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")
	
	if voice_language_code == 'en':
		lang_code = 'a'
	elif voice_language_code == 'en': # (technical issue, no distinction in Whisper or Argos for en-us and en-gb)
		lang_code = 'b'
	elif voice_language_code == 'es':
		lang_code = 'e'
	elif voice_language_code == 'fr':
		lang_code = 'f'
	elif voice_language_code == 'hi':
		lang_code = 'h'
	elif voice_language_code == 'it':
		lang_code = 'i'
	elif voice_language_code == 'ja':
		lang_code = 'j'
	elif voice_language_code == 'pb':
		lang_code = 'p'
	elif voice_language_code == 'zh':
		lang_code = 'z'
	else:
		logger.error(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")
		raise RuntimeError(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")

	pipeline = KPipeline(lang_code=lang_code)

	# get segments based on stt_type: tc or tl
	# if stt_type == 'tc':
	# 	segments = TranscriptionSegment.objects.filter(media=media.id).order_by('idx')
	# else:
	# 	segments = TranslationSegment.objects.filter(media=media.id).order_by('idx')

	# Combine segments into separate sentences
	dub_text = "\n".join([segment.text or "" for segment in segments])
	dub_text = segments_text.replace("\n", " ")

	# Temporary directory for the wav files
	dub_dir_temp = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / voice_language_code

	# Save the wav files in the temporary directory
	kokoro_sample_rate = 24000
	with tempfile.TemporaryDirectory(delete=True, prefix=dub_file):
		# does the voice model load from the website or locally?
		# voice_tensor = torch.load(voice_model_path, weights_only=True)
		# generator = pipeline(dub_text, voice=voice_tensor, speed=1, split_pattern=r'\n+')
		if KOKORO_MODELS_PATH.exists():
			voice_path = KOKORO_MODELS_PATH / 'voices' / f'{voice_name_kokoro}.pt'
			if voice_path.exists():
				logger.debug(f"Kokoro voice model found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}")
				generator = pipeline(dub_text, voice=voice_path, speed=1, split_pattern=r'\n+')
			else:
				logger.warning(f"Kokoro local voice model not found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}")
				logger.warning(f"Using voice from website: {voice_name_kokoro}, media={media_id}, user={user_id}")
				generator = pipeline(dub_text, voice=voice_name_kokoro, speed=1, split_pattern=r'\n+')

			for i, (gs, ps, audio) in enumerate(generator):
				logger.debug(f"Kokoro: {i}, gs={gs}, ps={ps}, media={media_id}, user={user_id}")
				sf.write(str(dub_dir_temp / f'{i}.wav'), audio, kokoro_sample_rate)
		else:
			logger.error(f"Kokoro model folder not found: path={KOKORO_MODELS_PATH}, task=create_dub, media={media_id}, user={user_id}")
			raise RuntimeError(f"Kokoro model folder not found: path={KOKORO_MODELS_PATH}, task=create_dub, media={media_id}, user={user_id}")

	# Create the final dub audio from the temporary wav files
	try:
		dub_temp_path = create_dub_audio_file(media_id, user_id, media.media_file.path, dub_dir_temp)
		
		logger.info(f"Successfully created dub audio file: path={dub_temp_path}, media={media_id}, user={user_id}")
		return dub_temp_path
	
	except Exception as e:
		logger.error(f"Failed to create dub audio file: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to create dub audio file: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'") from e
