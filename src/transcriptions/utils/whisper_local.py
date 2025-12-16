import os
import logging
import tempfile
import time
from pathlib import Path

from django.conf import settings

from files.models import Media

from files.utils.ffmpeg import extract_audio_segment

from transcriptions.utils import srt_tools

from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)

WHISPER_MODEL_PATH = Path(settings.WHISPER_MODEL_BASE_PATH)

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


def get_whisper_model_system():
	model_path_local = WHISPER_MODEL_PATH / settings.WHISPER_MODEL_SIZE
	if not model_path_local.exists():
		logger.error(f"Whisper model not found: {model_path_local}")
		raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
	key = (model_path_local, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	logger.debug(f"Getting system Whisper model: key={key}")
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


# System Whisper settings are passed into this function
# Whisper arguments can be overridden for specific tasks
def get_whisper_model_custom(model_size, device_type, compute_type):
	model_path_local = WHISPER_MODEL_BASE_PATH / model_size
	if not model_path_local.exists():
		logger.error(f"Whisper model not found: {model_path_local}")
		raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
	key = (model_path_local, device_type, compute_type)
	logger.debug(f"Getting custom Whisper model: key={key}")
	if key not in _models_cache:
		# Build kwargs conditionally - don't pass None for "auto" values
		# as the underlying CTranslate2 library doesn't accept None
		model_kwargs = {
			"model_size_or_path": model_size,
		}
		if device_type != "auto":
			model_kwargs["device"] = device_type
		if compute_type != "auto":
			model_kwargs["compute_type"] = compute_type
		
		_models_cache[key] = WhisperModel(**model_kwargs)
	return _models_cache[key]


# Detect the language of the audio file using faster_whisper
def detect_language(media_id, user_id, audio_path, audio_duration):
	"""Detect the language of the extracted audio file using faster_whisper.
	Limits processing to the first settings.EXTRACT_AUDIO_LIMIT (seconds) to reduce detection time.
	Args:
		audio_path: Path to the temporary audio file
		audio_duration: Duration of the audio file in seconds
	Returns:
		str: Language code (e.g., 'en', 'fr', 'de', 'it', 'es')
	"""
	temp_audio_path = None
	audio_limit = settings.EXTRACT_AUDIO_LIMIT
	try:
		if audio_duration > audio_limit:
			# Create a temporary file audio segment
			with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
				temp_audio_path = temp_file.name

			logger.debug(f"Extracting first {audio_limit}s for language detection: source={audio_path}, path={temp_audio_path}, media={media_id}, user={user_id}")
			# Use FFMPEG to extract the first audio up to EXTRACT_AUDIO_LIMIT (seconds)
			# Format: WAV, PCM 16 bit, 16 kHz, Mono (optimal for Whisper)
			extract_audio_segment(audio_path, temp_audio_path, audio_limit)
			logger.debug(f"Successfully extracted {audio_limit}s audio segment for language detection: path={temp_audio_path}, media={media_id}, user={user_id}")
		else:
			temp_audio_path = audio_path
		
		# Use a multi-language model for language detection
		# Use the 'tiny' model to speed up the process
		model = get_whisper_model_custom('base', settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
		
		# Don't specify language to enable automatic detection
		# Use the temporary 2-minute file instead of the full audio file
		segments, info = model.transcribe(
			temp_audio_path, 
			language=None, 
			temperature=0.1, 
			best_of=1, 
			compression_ratio_threshold=1.3, 
			no_speech_threshold=0.6, 
			condition_on_previous_text=False,
			task='transcribe', 
			beam_size=1
		)

		# The detected language is in the info object
		original_language = info.language.lower()
		probability = info.language_probability * 100
		logger.debug(f"Language detected: language={original_language}, probability={probability:.2f}%, media={media_id}, user={user_id}")

		# Show the initial segments used to detect the language
		# idx = 1
		# for seg in segments:
		# 	start = seg.start
		# 	end = seg.end
		# 	text = seg.text.strip()
		# 	start_time = srt_tools.format_ts(start)
		# 	end_time = srt_tools.format_ts(end)
		# 	logger.debug(f"Detected segment={idx}|{start_time}|{end_time}|{text}, media={media_id}, user={user_id}")
		# 	idx += 1

		if original_language not in Media.OriginalLanguage.values:
			logger.error(f"Unsupported language detected: language={original_language}, media={media_id}, user={user_id}")
			
			# Instead must cancel transcription and display a message that the language was not detected
			# User can set the language then rerun the transcription
			# UI displays a 'Transcribe' button when the transcription fails

			# forcing to english for testing
			# found a video that was british english that didn't detect as english
			original_language = "en"  # Force it to English if not supported
			logger.warning(f"Forcing original language to 'en' due to unsupported language. media={media_id}, user={user_id}")

	except Exception as e:
		logger.error(f"Error detecting original language: audio_path={audio_path}, media={media_id}, user={user_id}, error='{e}'")
		raise
	finally:
		# Clean up the temporary file
		if temp_audio_path and os.path.exists(temp_audio_path):
			try:
				os.unlink(temp_audio_path)
				logger.debug(f"Cleaned up temporary file: path={temp_audio_path}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to clean up temporary file: path={temp_audio_path}, user={user_id}, error='{e}'")

	return original_language


# Primarily transcribe to English, but will also transcribe to other languages
# Use the English-only models if the original language is English
# Original foreign languages: French, German, Italian, Spanish
def transcribe_to_srt(media_id, user_id, audio_path, language_code):
	if language_code == 'en':
		model = get_whisper_model_custom(settings.WHISPER_MODEL_ENGLISH, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	else:
		model = get_whisper_model_system()
	
	# Whisper transcribes to English by default so specify the language code
	# Use beam_size=1 to speed up the process for now
	segments, info = model.transcribe(
		audio_path,
		language=language_code,
		temperature=0.1,
		best_of=2,
		compression_ratio_threshold=1.3,
		no_speech_threshold=0.6,
		#condition_on_previous_text=False,
		task='transcribe',
		beam_size=5,
		vad_filter=True
	)

	# Show what metadata comes back from whisper transcription
	from dataclasses import dataclass, asdict
	logger.debug(f"Transcription info: {asdict(info)}, media={media_id}, user={user_id}")

	# Build SRT list of dicts with 'index', 'start', 'end', 'text' keys
	# Prepared for segment model bulk create
	logger.debug(f"Transcribing segments..., media={media_id}, user={user_id}")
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
		logger.debug(f"Transcribing segment={idx}|{start_time}|{end_time}|{text}|{confidence}, media={media_id}, user={user_id}")
		#logger.debug(f"Segment: idx={idx}, start={start_time}, end={end_time}, text={text}")
		
		# Progress could be tracked here

		idx += 1
	return srt_lines
