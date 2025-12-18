import os
import logging
import tempfile
import time
from pathlib import Path

from django.conf import settings

from faster_whisper import WhisperModel

from transcriptions.utils import srt_tools

logger = logging.getLogger(__name__)

WHISPER_MODELS_BASE_PATH = Path(settings.WHISPER_MODELS_PATH)

_models_cache = {}


# Get Whisper local model (offline install)
def get_whisper_model(model_size, device_type, compute_type):
	model_path_local = WHISPER_MODELS_BASE_PATH / model_size
	
	if not model_path_local.exists():
		logger.error(f"Whisper model not found: {model_path_local}")
		raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
	logger.debug(f"Whisper model found: {model_path_local}")

	key = (str(model_path_local), device_type, compute_type)
	logger.debug(f"Getting custom Whisper model: key={key}")
	if key not in _models_cache:
		# Build kwargs conditionally - don't pass None for "auto" values
		# as the underlying CTranslate2 library doesn't accept None
		model_kwargs = {
			"model_size_or_path": str(model_path_local),
		}
		if device_type != "auto":
			model_kwargs["device"] = device_type
		if compute_type != "auto":
			model_kwargs["compute_type"] = compute_type
		
		_models_cache[key] = WhisperModel(**model_kwargs)
	return _models_cache[key]


def _format_ts(t):
	h = int(t // 3600)
	m = int((t % 3600) // 60)
	s = int(t % 60)
	ms = int((t - int(t)) * 1000)
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
