import os
import time
import logging
import tempfile
from pathlib import Path

from django.utils import timezone
from django.conf import settings

from files.models import Media
from languages.models import Language

from faster_whisper import WhisperModel
#from faster_whisper import BatchedInferencePipeline
WHISPER_MODELS_BASE_PATH = Path(settings.WHISPER_MODELS_PATH)
os.environ.setdefault("PYANNOTE_METRICS_ENABLED", "0")
import whisperx

from transcriptions.utils import srt_tools
from transcriptions.utils.whisperx_local import load_align_model as load_whisperx_align_model

logger = logging.getLogger('translations')

# Enforce Torch max CPU threads and interop threads
import torch
torch.set_num_threads(settings.TORCH_NUM_THREADS)
#torch.set_num_interop_threads(settings.TORCH_NUM_INTEROP_THREADS)
torch.set_grad_enabled(settings.TORCH_GRAD_ENABLED)

# _models_cache = {}

from threading import Lock

_whisper_model = None
_whisper_lock = Lock()



### Faster Whisper transcribes and translates from source audio files.


def compute_confidence(seg):
	"""
	Compute the Whisper confidence score.
	Parameters: avg_logprob, no_speech_prob, compression_ratio
	"""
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
	Get Whisper model and persist in system memory.
	The Whisper model is loaded for each Celery worker.
	"""
	started = timezone.now()

	model_path_local = WHISPER_MODELS_BASE_PATH / model_size
	
	if not model_path_local.exists():
		logger.error(f"Whisper model not found: {model_path_local}")
		raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
	logger.debug(f"Whisper model found: {model_path_local}")

	if device_type == "auto" or compute_type == "auto":
		logger.warning(f"Do not pass 'auto' for 'device' or 'compute_type' parameters: device_type={device_type}, compute_type={compute_type}")
	
	global _whisper_model
	if _whisper_model is None:
		with _whisper_lock:
			if _whisper_model is None:
				
				model_kwargs = {
					"model_size_or_path": str(model_path_local),
					"device": device_type,
					"compute_type": compute_type,
					"local_files_only": True,
					"cpu_threads": settings.WHISPER_CPU_THREADS,
					#"num_workers": settings.WHISPER_NUM_WORKERS,
				}

				_whisper_model = WhisperModel(**model_kwargs)
	finished = timezone.now()
	runtime = round((finished - started).total_seconds(), 3)
	logger.debug(f"Whisper model load time: {runtime}s, model={model_path_local}")
	return _whisper_model


# def get_whisper_model(model_size, device_type, compute_type):
# 	"""
# 	Load specified offline installed Whisper model
# 	Files must be stored on server under ~/models/whisper
# 	"""
# 	model_path_local = WHISPER_MODELS_BASE_PATH / model_size

# 	if not model_path_local.exists():
# 		logger.error(f"Whisper model not found: {model_path_local}")
# 		raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
# 	logger.debug(f"Whisper model found: {model_path_local}")

# 	if device_type == "auto" or compute_type == "auto":
# 		logger.warning(f"Do not pass 'auto' for 'device' or 'compute_type' parameters: device_type={device_type}, compute_type={compute_type}")

# 	key = (str(model_path_local), device_type, compute_type)
# 	logger.debug(f"Getting custom Whisper model: key={key}")
# 	if key not in _models_cache:
# 		# Build kwargs conditionally - don't pass None for "auto" values
# 		# as the underlying CTranslate2 library doesn't accept None
# 		model_kwargs = {
# 			"model_size_or_path": str(model_path_local),
# 			"local_files_only": True,
# 			"cpu_threads": settings.WHISPER_CPU_THREADS,
# 			#"num_workers": settings.WHISPER_NUM_WORKERS,
# 		}
# 		if device_type != "auto":
# 			model_kwargs["device"] = device_type
# 		if compute_type != "auto":
# 			model_kwargs["compute_type"] = compute_type
		
# 		_models_cache[key] = WhisperModel(**model_kwargs)
# 	return _models_cache[key]

def compile_words(segments):
	"""Build a flat word list from faster-whisper segments for subtitle segmentation."""
	return [
		{"word": w.word.strip(), "start": w.start, "end": w.end}
		for seg in segments
		for w in (getattr(seg, "words", None) or [])
		if w.start is not None and w.end is not None and w.end > w.start
	]


def translate_to_srt(media_id, user_id, audio_path, target_language):
	"""
	FOREIGN --> ENGLISH
	Translate audio using Whisper multilanguage model.
	Translates from the Foreign language to English.
	"""
	model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	# from faster_whisper import BatchedInferencePipeline
	# pipeline = BatchedInferencePipeline(model)
	
	# -----------------------------
	# 1. Translation (rough timing)
	# -----------------------------

	# NOTE!!! This process assumes that WhisperX alignment is always enabled.
	# Better accuracy when word_timestamps is enabled for both faster-whisper and whisperx.

	# Improve transcription quality
	vad_params = {
		'min_silence_duration_ms': 500,
	# 	'speech_duration_ms': 30,
	# 	'overlap': 0.5,
		# added june 1 2026
	 	'threshold': 0.5,
	 	'min_speech_duration_ms': 250,
		'speech_pad_ms': 100,
	}

	# segments, info = pipeline.transcribe(
	segments, info = model.transcribe(
		audio_path,
		language=target_language.language_code,
		temperature=0,  # if temp higher than 0, beam_size not used
		best_of=3,
		compression_ratio_threshold=1.3,
		no_speech_threshold=0.6,
		condition_on_previous_text=False,
		task='translate',
		beam_size=5,
		word_timestamps=True,
		hallucination_silence_threshold=2.0,
		no_repeat_ngram_size=3, # added june 6 2026
		vad_filter=True,
		vad_parameters=vad_params,
		#log_progress=True,
		# batch_size=settings.WHISPER_BATCH_SIZE  # for batched pipeline
	)
	segments = list(segments)
	
	# Show what metadata comes back from whisper translation
	from dataclasses import dataclass, asdict
	logger.debug(f"Translation info: {asdict(info)}, media={media_id}, user={user_id}")

	logger.debug(f"Translating audio segments: media={media_id}, user={user_id}")

	# -----------------------------
	# 2. WhisperX Alignment (precise timing)
	# -----------------------------

	aligned_word_segments = None

	if settings.WHISPERX_ENABLED:
		logger.info(f"WhisperX alignment is enabled: media={media_id}, user={user_id}")
		import whisperx
		from transcriptions.utils.whisperx_local import load_align_model as load_whisperx_align_model

		# Convert translation segments to WhisperX format
		result = {
			"segments": [
				{
					"start": seg.start,
					"end": seg.end,
					"text": seg.text,
				}
				for seg in segments
			]
		}

		logger.info(f"WhisperX alignment started: language={target_language.language_code}, media={media_id}, user={user_id}")

		logger.debug(f"Torch max CPU threads and interop threads: num_threads={settings.TORCH_NUM_THREADS}, num_interop_threads={settings.TORCH_NUM_INTEROP_THREADS}, grad_enabled={settings.TORCH_GRAD_ENABLED}")

		model_a = None
		metadata = None
		try:
			model_a, metadata = load_whisperx_align_model(target_language.language_code, settings.WHISPER_DEVICE, settings.WHISPERX_ALIGN_MODELS_PATH)
		except Exception as e:
			logger.error(f"Error loading WhisperX alignment model: language={target_language.language_code}, media={media_id}, user={user_id}, error='{e}'")
		#	raise e

		# Only run the alignment if the model and metadata are loaded
		# If not, just skip WhisperX alignment and use the unaligned segments from the transcription
		if model_a is None or metadata is None:
			logger.warning(f"Skipping WhisperX alignment, no align model: language={target_language.language_code}, media={media_id}, user={user_id}")
			word_segments = compile_words(segments)
		else:
			# Grab the extracted audio file
			# If it fails, just skip and use the unaligned segments from the translation
			audio = None
			aligned_result = None
			word_segments = []
			try:
				audio = whisperx.load_audio(audio_path)
				logger.debug(f"WhisperX loaded audio: path={audio_path}, language={target_language.language_code}, media={media_id}, user={user_id}")
			except Exception as e:
				logger.error(f"Error loading audio for WhisperX alignment: path={audio_path}, language={target_language.language_code}, media={media_id}, user={user_id}, error='{e}'")
				logger.warning(f"Skipping WhisperX alignment: language={target_language.language_code}, media={media_id}, user={user_id}")

			if audio is not None:
				# Align the translation segments based on the original extracted audio
				# If it fails, just skip and use the unaligned segments from the translation
				try:
					aligned_result = whisperx.align(result['segments'], model_a, metadata, audio, settings.WHISPER_DEVICE)
					word_segments = aligned_result['word_segments']
					logger.info(f"WhisperX alignment completed: language={target_language.language_code}, media={media_id}, user={user_id}")
				except Exception as e:
					logger.error(f"Error occurred during WhisperX alignment: language={target_language.language_code}, media={media_id}, user={user_id}, error='{e}'")
					logger.warning(f"Skipping WhisperX alignment: language={target_language.language_code}, media={media_id}, user={user_id}")
					# Fallback to unaligned word segments
					word_segments = compile_words(segments)
				finally:
					del audio
					if aligned_result is not None:
						del aligned_result
			else:
				word_segments = compile_words(segments)

	else:
		logger.warning(f"WhisperX alignment is disabled: media={media_id}, user={user_id}")
		word_segments = compile_words(segments)

	# -----------------------------
	# 3. Rebuild subtitle segments from word segments (aligned or unaligned)
	# -----------------------------

	subtitle_segments = srt_tools.subtitle_segmentation_rules(
		word_segments or [],
		settings.WHISPER_SEGMENT_MAX_CHARS,
		settings.WHISPER_SEGMENT_MAX_DURATION,
		settings.WHISPER_SEGMENT_MIN_DURATION,
		target_language,
		user_id,
	)

	# -----------------------------
	# 4. Build translation segment & word data (list of dictionaries) for database
	# Task saves this to database
	# -----------------------------

	srt_lines = []

	for idx, seg in enumerate(subtitle_segments, start=1):
		srt_lines.append({
			"idx": idx,
			"start": seg["start"],
			"end": seg["end"],
			"text": seg["text"],
			"words": seg["words"],
			# "confidence": compute_confidence(seg),
		})
		logger.debug(f"Translated segment={idx}|{srt_tools.format_ts(seg['start'])}|{srt_tools.format_ts(seg['end'])}|{seg['text']}|, media={media_id}, user={user_id}")

	return srt_lines
