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

logger = logging.getLogger('transcriptions')


_align_cache: dict[tuple[str, str, str], tuple] = {}
_align_lock = Lock()


def load_align_model(language_code: str, device: str, model_dir: str | Path, model_name: str | None = None,) -> tuple:
	"""
	Load WhisperX align model for ``language_code``. Tries local files first;
	on failure (first run), downloads into ``model_dir`` then loads.

	If ``model_name`` is omitted, uses ``AlignmentModel`` for languages that
	WhisperX has no default for (e.g. Bulgarian).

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
