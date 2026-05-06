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

_align_cache: dict[tuple[str, str, str], tuple] = {}
_align_lock = Lock()


def _align_model_name_from_db(language_code: str) -> str | None:
	"""Return HuggingFace align model id from ``AlignmentModel`` when configured."""
	from transcriptions.models import AlignmentModel

	row = AlignmentModel.objects.filter(model_language__language_code=language_code).first()
	if row is None:
		return None
	name = (row.model_name or "").strip()
	return name or None


def _effective_align_model_name(language_code: str, model_name: str | None) -> str | None:
	"""Non-empty ``model_name`` wins; otherwise use ``AlignmentModel`` for ``language_code``."""
	if model_name is not None and model_name.strip():
		return model_name.strip()
	return _align_model_name_from_db(language_code)


def load_align_model(
		language_code: str,
		device: str,
		model_dir: str | Path,
		model_name: str | None = None,
) -> tuple:
	"""
	Load WhisperX align model for ``language_code``. Tries local files first;
	on failure (first run), downloads into ``model_dir`` then loads.

	If ``model_name`` is omitted or blank, looks up :class:`~transcriptions.models.AlignmentModel`
	for ``language_code``. If still unset, WhisperX uses its default for that language.

	Models are cached in-process per (language_code, device, effective model_name).
	"""
	model_dir = Path(model_dir)
	model_dir.mkdir(parents=True, exist_ok=True)
	effective_name = _effective_align_model_name(language_code, model_name)
	key = (language_code, device, effective_name or "")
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
		if effective_name:
			kwargs["model_name"] = effective_name
		logger.debug(
			"WhisperX load_align_model language_code=%s model_name=%s",
			language_code,
			effective_name or "(whisperx default)",
		)
		try:
			pair = whisperx.load_align_model(**kwargs, model_cache_only=True)
		except Exception as exc:
			logger.warning(
				"WhisperX align model missing locally for language=%s; downloading to %s (%s)",
				language_code,
				model_dir,
				exc,
			)
			pair = whisperx.load_align_model(**kwargs, model_cache_only=False)
		_align_cache[key] = pair
		return pair
