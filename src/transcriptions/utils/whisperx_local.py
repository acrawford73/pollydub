"""
WhisperX alignment model loading: prefer local cache, download once if missing.

HF-backed languages honor ``model_cache_only``; torchaudio default align models
(en, fr, de, es, it) cache via torchaudio using ``model_dir`` when provided.
"""
from __future__ import annotations

import logging
from pathlib import Path
from threading import Lock

import whisperx

logger = logging.getLogger(__name__)

_align_cache: dict[tuple[str, str], tuple] = {}
_align_lock = Lock()


def load_align_model(language_code: str, device: str, model_dir: str | Path, model_name: str | None = None,) -> tuple:
	"""
	Load WhisperX align model for ``language_code``. Tries local files first;
	on failure (first run), downloads into ``model_dir`` then loads.

	Models are cached in-process per (language_code, device).
	"""
	model_dir = Path(model_dir)
	try:
		model_dir.mkdir(parents=True, exist_ok=True)
	except Exception as exc:
		logger.error("Error creating model directory: %s", exc)
		raise RuntimeError(f"Error creating model directory: {model_dir}, error='{exc}'") from exc
	
	key = (language_code, device)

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

		try:
			pair = whisperx.load_align_model(**kwargs, model_cache_only=True)
			logger.debug(f"WhisperX loaded align model: model={pair}, language={language_code}, device={device}, model_dir={model_dir}")
		except Exception as exc:
			logger.warning("WhisperX align model missing locally for language=%s; downloading to %s (%s)", language_code, model_dir, exc)
			pair = whisperx.load_align_model(**kwargs, model_cache_only=False)

		_align_cache[key] = pair
		logger.debug(f"WhisperX cached align model: model={pair}, language={language_code}, device={device}, model_dir={model_dir}")
		return pair
