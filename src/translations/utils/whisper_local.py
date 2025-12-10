import tempfile, os
from django.conf import settings

from faster_whisper import WhisperModel

_models_cache = {}


def get_model():
	key = (settings.WHISPER_MODEL_SIZE, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	if key not in _models_cache:
		# Build kwargs conditionally - don't pass None for "auto" values
		# as the underlying CTranslate2 library doesn't accept None
		model_kwargs = {
			"model_size_or_path": settings.WHISPER_MODEL_SIZE,
		}
		if settings.WHISPER_DEVICE != "auto":
			model_kwargs["device"] = settings.WHISPER_DEVICE
		if settings.WHISPER_COMPUTE_TYPE != "auto":
			model_kwargs["compute_type"] = settings.WHISPER_COMPUTE_TYPE
		
		_models_cache[key] = WhisperModel(**model_kwargs)
	return _models_cache[key]


def _format_ts(t):
	h = int(t // 3600)
	m = int((t % 3600) // 60)
	s = int(t % 60)
	ms = int((t - int(t)) * 1000)
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
