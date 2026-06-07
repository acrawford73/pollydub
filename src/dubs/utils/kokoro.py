import gc
import logging
import shutil
from pathlib import Path
from threading import Lock

from django.conf import settings

logger = logging.getLogger('dubs')

from files.models import Media
from translations.models import Translation, TranslationSegment
from translations.utils.translate_local import group_segments_into_sentences
from dubs.models import Voice

from dubs.utils.ffmpeg import create_dub_audio_file

from kokoro import KPipeline
from kokoro.model import KModel
import soundfile as sf

import torch
# make sure torch is 4 core CPU only
torch.set_num_threads(settings.TORCH_NUM_THREADS)
torch.set_num_interop_threads(settings.TORCH_NUM_INTEROP_THREADS)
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
		logger.error(f"Kokoro model folder not found: path={KOKORO_MODELS_PATH}, {context}")
		raise RuntimeError(f"Kokoro model folder not found: path={KOKORO_MODELS_PATH}, {context}")
	if not KOKORO_CONFIG_PATH.exists():
		logger.error(f"Kokoro config not found: path={KOKORO_CONFIG_PATH}, {context}")
		raise RuntimeError(f"Kokoro config not found: path={KOKORO_CONFIG_PATH}, {context}")
	if not KOKORO_WEIGHTS_PATH.exists():
		logger.error(f"Kokoro weights not found: path={KOKORO_WEIGHTS_PATH}, {context}")
		raise RuntimeError(f"Kokoro weights not found: path={KOKORO_WEIGHTS_PATH}, {context}")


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
		logger.warning(f"Failed to delete temporary dub folder: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to delete temporary dub folder: path={dub_dir_temp}, media={media_id}, user={user_id}, error='{e}'") from e


def create_dub(media_id, user_id, target_language_id, target_language_code, voice_name_kokoro):
	"""
	Generate the dub audio files using Kokoro TTS.
	Creates wav files in the temporary folder.
	Combines them into a single mp3 file.
	Returns the path to the finished dub audio MP3 file.
	"""
	media = Media.objects.get(pk=media_id)
	metadata = media.metadata

	voice = Voice.objects.get(voice_name_kokoro=voice_name_kokoro, enabled=True)

	if voice.language.language_code != target_language_code:
		logger.error(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")
		logger.warning("Acceptable Kokoro languages for dubbing: EN, ES, FR, HI, IT, JA, PB, ZH")
		raise RuntimeError(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")

	voice_language_code = target_language_code.lower()
	lang_code = KOKORO_LANG_CODES.get(voice_language_code)
	if not lang_code:
		logger.error(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")
		raise RuntimeError(f"Unsupported dubbing language: language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")

	translation = Translation.objects.get(media=media, target_language_id=target_language_id, status=Translation.Status.COMPLETE)
	segments = list(TranslationSegment.objects.filter(translation=translation).order_by('idx'))
	
	sentence_groups = group_segments_into_sentences(segments)
	sentence_texts = [group["text"].strip() for group in sentence_groups if group["text"].strip()]
	if not sentence_texts:
		segment_count = len(segments)
		raise RuntimeError(f"No translation text for dubbing: target_language={target_language_code}, segments={segment_count}, task=create_dub, media={media_id}, user={user_id}")
	logger.debug(f"Translation text found: sentences={len(sentence_texts)}, subtitle_segments={len(segments)}, target_language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")

	# Temporary directory for the wav files
	# multiple voices can be used for the same language
	dub_dir_temp = Path(settings.DUBS_TEMP_PATH) / f'{user_id}' / f'{media_id}' / voice_language_code / voice.voice_name_kokoro
	dub_dir_temp.mkdir(parents=True, exist_ok=True)

	validate_kokoro_models_path(media_id=media_id, user_id=user_id)

	voice_path = KOKORO_MODELS_PATH / 'voices' / f'{voice_name_kokoro}.pt'
	if voice_path.exists():
		logger.debug(f"Kokoro local voice model found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}")
	else:
		logger.error(f"Kokoro local voice model not found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}")
		raise RuntimeError(f"Kokoro local voice model not found: path={voice_path}, task=create_dub, media={media_id}, user={user_id}")

	# Synthesize per sentence (subtitle segments merged) for natural prosody and bounded memory.
	pipeline = KPipeline(lang_code=lang_code, repo_id=KOKORO_REPO_ID, model=get_kokoro_model(), device='cpu')
	kokoro_sample_rate = 24000
	voice_tensor = torch.load(voice_path, weights_only=True)

	wav_index = 0
	try:
		for sentence_idx, sentence_text in enumerate(sentence_texts):
			generator = pipeline(sentence_text, voice=voice_tensor, speed=KOKORO_SPEED)
			for chunk_idx, (gs, ps, audio) in enumerate(generator):
				logger.debug(f"Kokoro: sentence={sentence_idx+1}, wav={wav_index}, gs={gs}, ps={ps}, task=create_dub, media={media_id}, user={user_id}")
				sf.write(str(dub_dir_temp / f'{wav_index}.wav'), audio, kokoro_sample_rate)
				wav_index += 1
	finally:
		del pipeline, voice_tensor
		gc.collect()
	if wav_index == 0:
		logger.error(f"Kokoro produced no audio: target_language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")
		raise RuntimeError(f"Kokoro produced no audio: target_language={target_language_code}, task=create_dub, media={media_id}, user={user_id}")

	# Create the final dub audio from the temporary wav files
	try:
		dub_media_path, dub_media_path_preview = create_dub_audio_file(media_id, user_id, target_language_code, dub_dir_temp, metadata, voice_name_kokoro)
		if dub_media_path:
			logger.info(f"Successfully created dub audio WAV file: path={dub_media_path}, task=create_dub, media={media_id}, user={user_id}")
		if dub_media_path_preview:
			logger.info(f"Successfully created dub audio MP3 file: path={dub_media_path_preview}, task=create_dub, media={media_id}, user={user_id}")
		return dub_media_path, dub_media_path_preview
	except Exception as e:
		logger.error(f"Failed to create dub audio files: task=create_dub, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Failed to create dub audio files: task=create_dub, media={media_id}, user={user_id}, error='{e}'") from e
