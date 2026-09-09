"""
WhisperX alignment model loading: prefer local cache, download once if missing.

HF-backed languages honor ``model_cache_only``; torchaudio default align models
(en, fr, de, es, it) cache via torchaudio using ``model_dir`` when provided.

IMPORTANT: WhisperX models must be pre-downloaded using the management script 'download_whisperx_models.py'.
"""
from __future__ import annotations

import logging
from pathlib import Path
from threading import Lock

import whisperx

logger = logging.getLogger('transcriptions')


_align_cache: dict[tuple[str, str, str], tuple] = {}
_align_lock = Lock()


# ---------------------------------------------------------------------
### Alignment Models supported by WhisperX
# Torch pipeline names for languages WhisperX loads via torchaudio, not HuggingFace.
# AlignmentModel HF names must not override these.
DEFAULT_ALIGN_MODELS_TORCH = {
	"en": "WAV2VEC2_ASR_BASE_960H",
	"fr": "VOXPOPULI_ASR_BASE_10K_FR",
	"de": "VOXPOPULI_ASR_BASE_10K_DE",
	"es": "VOXPOPULI_ASR_BASE_10K_ES",
	"it": "VOXPOPULI_ASR_BASE_10K_IT",
}
# DEFAULT_ALIGN_MODELS_HF = {
# 	"ar": "jonatasgrosman/wav2vec2-large-xlsr-53-arabic",
# 	"ca": "softcatala/wav2vec2-large-xlsr-catala",
# 	"cs": "comodoro/wav2vec2-xls-r-300m-cs-250",
# 	"da": "saattrupdan/wav2vec2-xls-r-300m-ftspeech",
# 	"el": "jonatasgrosman/wav2vec2-large-xlsr-53-greek",
# 	"eu": "stefan-it/wav2vec2-large-xlsr-53-basque",
# 	"fa": "jonatasgrosman/wav2vec2-large-xlsr-53-persian",
# 	"fi": "jonatasgrosman/wav2vec2-large-xlsr-53-finnish",
# 	"gl": "ifrz/wav2vec2-large-xlsr-galician",
# 	"he": "imvladikon/wav2vec2-xls-r-300m-hebrew",
# 	"hi": "theainerd/Wav2Vec2-large-xlsr-hindi",
# 	"hr": "classla/wav2vec2-xls-r-parlaspeech-hr",
# 	"hu": "jonatasgrosman/wav2vec2-large-xlsr-53-hungarian",
# 	"ja": "jonatasgrosman/wav2vec2-large-xlsr-53-japanese",
# 	"ka": "xsway/wav2vec2-large-xlsr-georgian",
# 	"ko": "kresnik/wav2vec2-large-xlsr-korean",
# 	"lv": "jimregan/wav2vec2-large-xlsr-latvian-cv",
# 	"ml": "gvs/wav2vec2-large-xlsr-malayalam",
# 	"nl": "jonatasgrosman/wav2vec2-large-xlsr-53-dutch",
# 	"nb": "NbAiLab/nb-wav2vec2-1b-bokmaal-v2",
# 	"no": "NbAiLab/wav2vec2-xlsr-300m-norwegian2",
# 	"pl": "jonatasgrosman/wav2vec2-large-xlsr-53-polish",
# 	"pt": "jonatasgrosman/wav2vec2-large-xlsr-53-portuguese",
# 	"ro": "gigant/romanian-wav2vec2",
# 	"ru": "jonatasgrosman/wav2vec2-large-xlsr-53-russian",
# 	"sk": "comodoro/wav2vec2-xls-r-300m-sk-cv8",
# 	"sl": "anton-l/wav2vec2-large-xlsr-53-slovenian",
# 	"sv": "KBLab/wav2vec2-large-voxrex-swedish",
# 	"te": "anuragshas/wav2vec2-large-xlsr-53-telugu",
# 	"tl": "Khalsuu/filipino-wav2vec2-l-xls-r-300m-official",
# 	"tr": "mpoyraz/wav2vec2-xls-r-300m-cv7-turkish",
# 	"uk": "Yehor/wav2vec2-xls-r-300m-uk-with-small-lm",
# 	"ur": "kingabzpro/wav2vec2-large-xls-r-300m-Urdu",
# 	"vi": 'nguyenvulebinh/wav2vec2-base-vi-vlsp2020',
# 	"zh": "jonatasgrosman/wav2vec2-large-xlsr-53-chinese-zh-cn",
# }

### Further additions must be added manually:
# /home/django/pollydub/lib/python3.11/site-packages/whisperx/alignment.py
# 	"bg": "infinitejoy/wav2vec2-large-xls-r-300m-bulgarian",
#	"lt": "infinitejoy/wav2vec2-large-xls-r-300m-lithuanian",
#	"pb": "lgris/wav2vec2-large-xlsr-open-brazilian-portuguese-v2", # Whisper doesn't transcribe PB, only PT
# ---------------------------------------------------------------------


def load_align_model(language_code: str, device: str, model_dir: str | Path, model_name: str | None = None,) -> tuple:
	"""
	Load WhisperX align model for ``language_code``. Tries local files first;
	on failure (first run), downloads into ``model_dir`` then loads.

	If ``model_name`` is omitted, uses torchaudio pipelines for en/fr/de/es/it.
	Other languages use ``AlignmentModel`` (HuggingFace) when WhisperX has no
	torchaudio default (e.g. Bulgarian).

	Models are cached in-process per (language_code, device, model_name).
	"""
	model_dir = Path(model_dir)
	try:
		model_dir.mkdir(parents=True, exist_ok=True)
	except Exception as exc:
		error_msg = f"Error creating model directory: path={model_dir}, error='{exc}'"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from exc

	if not model_name:
		if language_code in DEFAULT_ALIGN_MODELS_TORCH:
			model_name = DEFAULT_ALIGN_MODELS_TORCH[language_code]
		else:
			from transcriptions.models import AlignmentModel
			model_name = (
				AlignmentModel.objects.filter(model_language__language_code=language_code)
				.exclude(model_name="")
				.values_list("model_name", flat=True)
				.first()
			)

	key = (language_code, device, model_name or "")

	if key in _align_cache:
		return _align_cache[key]

	with _align_lock:
		if key in _align_cache:
			return _align_cache[key]
		kwargs = dict(
			language_code=language_code,
			device=device,
			model_dir=str(model_dir),
		)
		if model_name:
			kwargs["model_name"] = model_name
			if language_code in DEFAULT_ALIGN_MODELS_TORCH:
				logger.debug(f"WhisperX using torchaudio align model: language={language_code}, model={model_name}")
			else:
				logger.debug(f"WhisperX using custom align model: language={language_code}, model={model_name}")

		try:
			pair = whisperx.load_align_model(**kwargs, model_cache_only=True)
			logger.debug(f"WhisperX loaded align model: language={language_code}, device={device}, model_dir={model_dir}")
		except Exception as exc:
			logger.warning(f"WhisperX align model missing locally: language={language_code}, device={device}, model_dir={model_dir}, error='{exc}'")
			pair = whisperx.load_align_model(**kwargs, model_cache_only=False)

		_align_cache[key] = pair
		logger.debug(f"WhisperX cached align model: language={language_code}, device={device}, model_dir={model_dir}")
		return pair
