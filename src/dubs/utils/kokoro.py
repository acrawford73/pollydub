import gc
import logging
import shutil
from pathlib import Path
from threading import Lock

from django.conf import settings

logger = logging.getLogger('dubs')

from files.models import Media
from translations.models import Translation, TranslationSegment
from translations.utils.translate_local import group_segments_into_sentences_for_dubbing
from dubs.models import Voice

from dubs.utils.ffmpeg import create_dub_audio_file_preview, create_dub_audio_files

from kokoro import KPipeline
from kokoro.model import KModel
import soundfile as sf

import torch
# make sure torch is 4 cpu cores only
torch.set_num_threads=8 #(settings.TORCH_NUM_THREADS)
torch.set_num_interop_threads=8 #(settings.TORCH_NUM_INTEROP_THREADS)
torch.set_grad_enabled(False)


## Kokoro resources:
# https://github.com/hexgrad/kokoro
# https://deepwiki.com/hexgrad/kokoro/1-overview
# https://huggingface.co/hexgrad/Kokoro-82M/blob/main/SAMPLES.md
# https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md

## Kokoro model codes:
# US 'a' => American English en_US: pip install misaki[en]
# GB 'b' => British English en_UK
# ES 'e' => Spanish es
# FR 'f' => French fr_FR
# IN 'h' => Hindi hi
# IT 'i' => Italian it
# JA 'j' => Japanese: pip install misaki[ja]
# KO 'k' => Korean ko (BUT where are the voice models? -> disabled)
# PB 'p' => Brazilian Portuguese pt-br
# ZH 'z' => Mandarin Chinese: pip install misaki[zh]

## Kokoro voice grades:
# Grade A: Premium quality, suitable for long-form narration and content creation
# Grade B: Good quality, suitable for most use cases
# Grade C: Acceptable quality, functional for short-form content
# Grade D: Basic quality, suitable for notifications and short prompts

KOKORO_REPO_ID = settings.KOKORO_REPO_ID
KOKORO_MODELS_PATH = settings.KOKORO_MODELS_PATH
KOKORO_CONFIG_PATH = settings.KOKORO_CONFIG_PATH
KOKORO_WEIGHTS_PATH = settings.KOKORO_WEIGHTS_PATH
KOKORO_SPEED = settings.KOKORO_SPEED
KOKORO_LANG_CODES = {
	'en': 'a',
	'es': 'e',
	'fr': 'f',
	'hi': 'h',
	'it': 'i',
	'ja': 'j',
	# 'ko': 'k',
	'pb': 'p',
	'zh': 'z',
}

_kokoro_model = None
_kokoro_lock = Lock()


def validate_kokoro_models_path(media_id=None, user_id=None):
	"""Ensure required Kokoro files exist locally (no any HuggingFace requests)."""
	context = f"media={media_id}, user={user_id}" if media_id is not None and user_id is not None else None
	if not KOKORO_MODELS_PATH.exists():
		error = f"Kokoro model folder not found: path={KOKORO_MODELS_PATH}, {context}"
		logger.error(error)
		raise RuntimeError(error)
	if not KOKORO_CONFIG_PATH.exists():
		error = f"Kokoro config not found: path={KOKORO_CONFIG_PATH}, {context}"
		logger.error(error)
		raise RuntimeError(error)
	if not KOKORO_WEIGHTS_PATH.exists():
		error = f"Kokoro weights not found: path={KOKORO_WEIGHTS_PATH}, {context}"
		logger.error(error)
		raise RuntimeError(error)


def get_kokoro_model():
	"""Load and cache the Kokoro base model from KOKORO_MODELS_PATH."""
	global _kokoro_model
	if _kokoro_model is None:
		with _kokoro_lock:
			if _kokoro_model is None:
				validate_kokoro_models_path()
				logger.debug(f"Loading Kokoro model from local path: path={KOKORO_MODELS_PATH}")
				_kokoro_model = KModel(
					repo_id=KOKORO_REPO_ID,
					config=str(KOKORO_CONFIG_PATH),
					model=str(KOKORO_WEIGHTS_PATH),
				).eval()
	return _kokoro_model


def cleanup_dub_temp_folder(dub_dir_temp, media_id, user_id):
	"""
	Delete the temporary folder of wav files.
	Path: /var/tmp/dubs/<user_id>/<media_id>/...
	Only the directory named <media_id> is removed; parent paths (user, dubs) are kept.
	"""
	try:
		p = Path(dub_dir_temp).resolve()
		mid = str(media_id)
		while p != p.parent and p.name != mid:
			p = p.parent
		if p.name == mid and p.is_dir():
			shutil.rmtree(p, ignore_errors=True)
			logger.debug(f"Deleted temporary dub folder: path={p}, media={media_id}, user={user_id}")
	except Exception as e:
		error = f"Failed to delete temporary dub folder: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'"
		logger.warning(error)
		raise RuntimeError(error) from e


def create_dub(media_id, user_id, target_language_id, target_language_code, voice_name_kokoro):
	"""
	Generate the dub audio files using Kokoro TTS.
	Creates wav files in the temporary folder.
	Returns the dub playlist (idx, start_time, dub_file per wav).
	"""
	media = Media.objects.get(pk=media_id)
	metadata = media.metadata

	voice = Voice.objects.get(voice_name_kokoro=voice_name_kokoro, enabled=True)

	# Check that the voice language is supported for dubbing
	if voice.language.language_code != target_language_code:
		error = f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}"
		logger.error(error)
		logger.warning("Acceptable Kokoro languages for dubbing: English (EN), Spanish (ES), French (FR), Hindi (HI), Italian (IT), Japanese (JA), Portuguese (PB), Chinese (ZH)")
		raise RuntimeError(error)

	voice_language_code = target_language_code.lower()
	lang_code = KOKORO_LANG_CODES.get(voice_language_code)
	if not lang_code:
		error = f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}"
		logger.error(error)
		logger.warning("Acceptable Kokoro languages for dubbing: English (EN), Spanish (ES), French (FR), Hindi (HI), Italian (IT), Japanese (JA), Portuguese (PB), Chinese (ZH)")
		raise RuntimeError(error)

	# Get the translation text for the target language
	translation = Translation.objects.get(media=media, target_language_id=target_language_id, status=Translation.Status.COMPLETE)
	segments = list(TranslationSegment.objects.filter(translation=translation).order_by('idx'))
	
	# Group the segments into sentences
	# list({idx, start_time, end_time, text},...)
	sentence_groups = group_segments_into_sentences_for_dubbing(segments)
	if not sentence_groups:
		segment_count = len(segments)
		error = f"No translation text for dubbing: segments={segment_count}, target_language={target_language_code}, task=create_dub, media={media_id}, user={user_id}"
		logger.error(error)
		raise RuntimeError(error)
	logger.debug(f"Translation text found: sentences={len(sentence_groups)}, subtitle_segments={len(segments)}, target_language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")

	# Set temporary directory for the wav files
	# Multiple voices can be used for the same language
	dub_dir_temp = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / voice_language_code / voice.voice_name_kokoro
	dub_dir_temp.mkdir(parents=True, exist_ok=True)

	# Validate voice model exists locally
	validate_kokoro_models_path(media_id=media_id, user_id=user_id)
	voice_path = KOKORO_MODELS_PATH / 'voices' / f'{voice_name_kokoro}.pt'
	if voice_path.exists():
		logger.debug(f"Kokoro local voice model found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}")
	else:
		error = f"Kokoro local voice model not found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}"
		logger.error(error)
		raise RuntimeError(error)

	# Dubbing process starts here.
	# Synthesize per sentence (subtitle segments merged) for natural prosody and bounded memory.
	# Some sentences may be too long and need to be split into multiple sentences. 
	# This means more than one audio file may be created for a "sentence".
	pipeline = KPipeline(lang_code=lang_code, repo_id=KOKORO_REPO_ID, model=get_kokoro_model(), device='cpu')
	kokoro_sample_rate = 24000
	voice_tensor = torch.load(voice_path, weights_only=True)

	# Start at index 1 sentence 1 so the logs are consistent with the starting point.
	# While generating dubbed audio, create a new playlist
	wav_index = 1
	dub_playlist = []
	try:
		for sentence_group in sentence_groups:
			sentence_idx = sentence_group["idx"]
			chunk_start_time = round(float(sentence_group["start_time"]), 3)
			sentence_text = sentence_group["text"]

			generator = pipeline(sentence_text, voice=voice_tensor, speed=KOKORO_SPEED)
			sentence_had_audio = False
			for chunk_idx, (gs, ps, audio) in enumerate(generator):
				sentence_had_audio = True
				wav_filename = f'{wav_index}.wav'
				if chunk_idx > 0:
					logger.debug(f"Kokoro sentence={sentence_idx} split into multiple audio chunks: chunk={chunk_idx + 1}, wav_index={wav_index}, task=create_dub, media={media_id}, user={user_id}")
				logger.debug(f"Kokoro sentence={sentence_idx}, start_time={chunk_start_time}, wav_index={wav_index}, gs={gs}, ps={ps}, task=create_dub, media={media_id}, user={user_id}")
				dub_playlist.append({
					"idx": wav_index,
					"start_time": chunk_start_time,
					"dub_file": wav_filename,
				})
				sf.write(str(dub_dir_temp / wav_filename), audio, kokoro_sample_rate)
				chunk_start_time += len(audio) / kokoro_sample_rate
				wav_index += 1

			if not sentence_had_audio:
				logger.warning(f"Kokoro produced no audio for sentence: sentence={sentence_idx}, task=create_dub, media={media_id}, user={user_id}")
	
		# If no audio files were created, raise an error.
		if wav_index == 1:
			error = f"Kokoro produced no audio dub files: target_language={target_language_code}, task=create_dub, media={media_id}, user={user_id}"
			logger.error(error)
			raise RuntimeError(error)
		
		return dub_playlist

	except Exception as e:
		error = f"Kokoro error generating dubbed audio: task=create_dub, target_language={target_language_code}, media={media_id}, user={user_id}, error='{e}'"
		logger.exception(error)
		raise RuntimeError(error) from e
	
	finally:
		del pipeline, voice_tensor
		gc.collect()
	