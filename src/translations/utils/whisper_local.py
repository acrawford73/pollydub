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



def compute_confidence(seg):
	score = 1.0
	if seg.avg_logprob is not None:
		score *= min(1.0, max(0.0, (seg.avg_logprob + 1.0)))
	if seg.no_speech_prob is not None:
		score *= (1.0 - seg.no_speech_prob)
	if seg.compression_ratio is not None:
		if seg.compression_ratio > 2.4:
			score *= 0.5
	return round(score, 3)


def get_whisper_model(model_size, device_type, compute_type):
	"""
	Load specified offline installed Whisper model
	Files must be stored on server under ~/models/whisper
	"""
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


# def translate_lang_to_en(media_id, user_id, segments, original_language):
# 	try:
# 		model = get_whisper_model(settings.WHISPER_MODEL_SIZE, settings.WHISPER_DEVICE_TYPE, settings.WHISPER_COMPUTE_TYPE)
# 	except Exception as e:
# 		logger.error(f"Error loading Whisper model: media={media_id}, user={user_id}, error='{e}'")
# 		raise ValueError("Error loading Whisper model")

# 	# use each transcribed segment input and translate it to English using the Whisper model
# 	idx = 1
# 	translated_segments = []
# 	for segment in segments:
# 		text = segment.get("text", "").strip()
# 		if not text:
# 			translated_text = ""
# 		else:
# 			translated_text = model.transcribe(text, language=original_language, task="translate")
			
# 		start_time = srt_tools.format_ts(segment["start"])
# 		end_time = srt_tools.format_ts(segment["end"])
# 		confidence = compute_confidence(segment)
# 		translated_segments.append({"idx": idx, "start": start_time, "end": end_time, "text": translated_text, "confidence": confidence})
# 		logger.debug(f"Translated segment={idx}|{start_time}|{end_time}|{text}|{confidence}, media={media_id}, user={user_id}")
# 		idx += 1
# 	return translated_segments



def translate_to_srt(media_id, user_id, audio_path, target_language_iso):
	model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	
	# Improve transcription quality
	vad_params = {
		'min_silence_duration_ms': 500,
	# 	'speech_duration_ms': 30,
	# 	'threshold': 0.5,
	# 	'overlap': 0.5,
	}

	segments, info = model.transcribe(
		audio_path,
		language=target_language_iso,
		temperature=0,  # if temp higher than 0, beam_size not used
		best_of=2,
		compression_ratio_threshold=1.3,
		no_speech_threshold=0.6,
		#condition_on_previous_text=False,
		task='translate',
		beam_size=5,
		vad_filter=True,
		vad_parameters=vad_params,
		# vad_parameters=dict(min_silence_duration_ms=500)
	)
	
	# Show what metadata comes back from whisper translation
	from dataclasses import dataclass, asdict
	logger.debug(f"Translation info: {asdict(info)}, media={media_id}, user={user_id}")
	
	# Build SRT list of dictionaries with 'index', 'start', 'end', 'text' keys
	# Prepared for segment model bulk create
	logger.debug(f"Translating audio segments: media={media_id}, user={user_id}")
	
	srt_lines = []
	idx = 1
	for seg in segments:
		start = seg.start
		end = seg.end
		text = seg.text.strip()
		confidence = compute_confidence(seg)
		srt_lines.append({"idx": idx, "start": start, "end": end, "text": text, "confidence": confidence})

		# Log each segment as it's being transcribed
		start_time = srt_tools.format_ts(start)
		end_time = srt_tools.format_ts(end)
		logger.debug(f"Translating segment={idx}|{start_time}|{end_time}|{text}|{confidence}, media={media_id}, user={user_id}")
		#logger.debug(f"Segment: idx={idx}, start={start_time}, end={end_time}, text={text}")
		
		# Progress could be tracked here
		
		idx += 1
	return srt_lines
