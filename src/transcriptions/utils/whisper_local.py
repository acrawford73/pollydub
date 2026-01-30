import os
import logging
import tempfile
import time
from pathlib import Path

from django.utils import timezone
from django.conf import settings

from files.models import Media
from languages.models import Language

from files.utils.ffmpeg import extract_audio_segment

from transcriptions.utils import srt_tools

logger = logging.getLogger('transcriptions')

WHISPER_MODELS_BASE_PATH = Path(settings.WHISPER_MODELS_PATH)

# _models_cache = {}

from threading import Lock

_whisper_model = None
_whisper_lock = Lock()

# _models = {}
# _models_lock = Lock()

# https://github.com/SYSTRAN/faster-whisper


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



### Persist Whisper model in system memory

# - Each Celery worker process loads both models
# - With concurrency 4, you have 4 copies of each model
# - GPU memory must support 2 x models x concurrency
# - If not, split queues by model type

# Traditional solution if memory is tight:
# - Queue A uses base.en
# - Queue B uses small
# - Separate worker pools

# Bottom line
# - Use a dict, not globals per model
# - Preload both models deliberately
# - Keep loader logic predictable
# - Scale by queues

# If you want, next we can:
# - Split Celery queues by model to save memory
# - Add model warmup to avoid first-request latency
# - Enforce per-model concurrency limits



# def _model_key(model_size, device, compute_type):
# 	return f"{model_size}:{device}:{compute_type}"


# def get_whisper_model(model_size, device, compute_type):
# 	key = _model_key(model_size, device, compute_type)

# 	if key not in _models:
# 		with _models_lock:
# 			if key not in _models:
# 				model_path_local = WHISPER_MODELS_BASE_PATH / model_size
	
# 				if device_type == "auto" or compute_type == "auto":
# 					logger.warning(f"Do not pass 'auto' for 'device' or 'compute_type' parameters: device_type={device_type}, compute_type={compute_type}")
				
# 				# if not model_path_local.exists():
# 				# 	logger.error(f"Whisper model not found: {model_path_local}")
# 				# 	raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
# 				# logger.debug(f"Whisper model found: {model_path_local}")

# 				from faster_whisper import WhisperModel

# 				model_kwargs = {
# 					"model_size_or_path": str(model_path_local),
# 					"device": device_type,
# 					"compute_type": compute_type,
# 					"local_files_only": True,
# 					"cpu_threads": settings.WHISPER_CPU_THREADS,
# 					"num_workers": settings.WHISPER_NUM_WORKERS,
# 				}

# 				_models[key] = WhisperModel(**model_kwargs)

# 	return _models[key]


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
				from faster_whisper import WhisperModel
				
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



# Get Whisper local model (offline install)
# def get_whisper_model(model_size, device_type, compute_type):
# 	model_path_local = WHISPER_MODELS_BASE_PATH / model_size
	
# 	if device_type == "auto" or compute_type == "auto":
# 		logger.warning(f"Do not pass 'auto' for 'device' or 'compute_type' parameters: device_type={device_type}, compute_type={compute_type}")
	
# 	if not model_path_local.exists():
# 		logger.error(f"Whisper model not found: {model_path_local}")
# 		raise FileNotFoundError(f"Whisper model not found: {model_path_local}")
# 	logger.debug(f"Whisper model found: {model_path_local}")

# 	key = (str(model_path_local), device_type, compute_type)
# 	logger.debug(f"Getting custom Whisper model: key={key}")
# 	if key not in _models_cache:
# 		# Build kwargs conditionally - don't pass None for "auto" values
# 		# as the underlying CTranslate2 library doesn't accept None
# 		model_kwargs = {
# 			"device": device_type,
# 			"compute_type": compute_type,
# 			"model_size_or_path": str(model_path_local),
# 			"local_files_only": True,
# 			"cpu_threads": settings.WHISPER_CPU_THREADS,
# 			"num_workers": settings.WHISPER_NUM_WORKERS,
# 		}
# 		if device_type != "auto":
# 			model_kwargs["device"] = device_type
# 		if compute_type != "auto":
# 			model_kwargs["compute_type"] = compute_type
		
# 		_models_cache[key] = WhisperModel(**model_kwargs)
# 	return _models_cache[key]



## Rewrite detect language by putting inside 'transcribe_to_srt'
## based on CGPT recommendation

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
#	if audio_duration >= audio_limit:
	try:
		# Create a temporary file audio segment
		with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
			temp_audio_path = temp_file.name

		logger.debug(f"Extracting first {audio_limit}s for language detection: source={audio_path}, path={temp_audio_path}, media={media_id}, user={user_id}")
		# Use FFMPEG to extract the first audio up to EXTRACT_AUDIO_LIMIT (seconds)
		# Format: WAV, PCM 16 bit, 16 kHz, Mono (optimal for Whisper)
		extract_audio_segment(audio_path, temp_audio_path, audio_limit)
		logger.debug(f"Successfully extracted {audio_limit}s audio segment for language detection: path={temp_audio_path}, media={media_id}, user={user_id}")

		# Use a multi-language model for language detection
		model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)

		# Improve transcription quality
		vad_params = {
			'min_silence_duration_ms': 500,
		# 	'speech_duration_ms': 30,
		# 	'threshold': 0.5,
		# 	'overlap': 0.5,
		}

		# Don't specify language to enable automatic detection
		# Use the temporary 2-minute file instead of the full audio file
		segments, info = model.transcribe(
			temp_audio_path, 
			language=None, 
			temperature=0, 
			best_of=3,
			compression_ratio_threshold=1.3, 
			no_speech_threshold=0.6, 
#			condition_on_previous_text=False,
			task='transcribe', 
			beam_size=5,
			vad_filter=True,
			vad_parameters=vad_params
		)
		
		# The detected language is in the info object
		detected_language = info.language.lower()  # 'en'
		probability = info.language_probability * 100
		logger.debug(f"Language detected: language={detected_language}, probability={probability:.2f}%, media={media_id}, user={user_id}")

		# DEBUG: Show the initial segments used to detect the language
		# idx = 1
		# for seg in segments:
		# 	start = seg.start
		# 	end = seg.end
		# 	text = seg.text.strip()
		# 	start_time = srt_tools.format_ts(start)
		# 	end_time = srt_tools.format_ts(end)
		# 	logger.debug(f"Detected segment={idx}|{start_time}|{end_time}|{text}, media={media_id}, user={user_id}")
		# 	idx += 1

		# is this original_language supported in the Language model?
		original_language_supported = Language.objects.filter(original_supported=True, language_code=detected_language).exists()
		if not original_language_supported:
			# original_language = Language.objects.get(language_code='en').first()
			logger.error(f"Unsupported language detected: language={detected_language}, media={media_id}, user={user_id}")
			raise ValueError(f"Unsupported language detected: language={detected_language}, media={media_id}, user={user_id}")
		
		original_language = detected_language
		logger.debug(f"Supported language detected: language={detected_language}, media={media_id}, user={user_id}")
	
	except Exception as e:
		media = Media.objects.get(pk=media_id)
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		logger.error(f"Error detecting original language: audio_path={audio_path}, media={media_id}, user={user_id}, error='{e}'")
	finally:
		# Clean up the temporary audio file
		if temp_audio_path and os.path.exists(temp_audio_path):
			try:
				os.unlink(temp_audio_path)
				logger.debug(f"Cleaned up temporary file: path={temp_audio_path}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to clean up temporary file: path={temp_audio_path}, user={user_id}, error='{e}'")
	return original_language


# Buld write of transcription segments
# def save_segments(transcription, whisper_segments):
# 	""" When faster-whisper returns segments, write them immediately. """
# 	Segment.objects.bulk_create([
# 		Segment(
# 			transcription=transcription,
# 			idx=seg["index"],
# 			start=seg["start"],
# 			end=seg["end"],
# 			text=seg["text"].strip(),
#			confidence=compute_confidence(seg),
# 		)
# 		for seg in whisper_segments
# 	])


# Primarily transcribe to English, but will also transcribe to other languages
# Use the English-only models if the original language is English
# Original foreign languages: French, German, Italian, Spanish
# Whisper transcribes to English by default so specify the language code
def transcribe_to_srt(media_id, user_id, audio_path, language_code):
	# if language_code == 'en':
	# 	model = get_whisper_model(settings.WHISPER_MODEL_ENGLISH, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	# else:
	# 	model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	# BatchedInferencePipeline accepts batch_size and processes audio in batched chunks for better throughput
	from faster_whisper import BatchedInferencePipeline
	pipeline = BatchedInferencePipeline(model)

	# Improve transcription quality
	vad_params = {
		'min_silence_duration_ms': 500, # this made sentences longer
	# 	'speech_duration_ms': 30,
	# 	'threshold': 0.5,
	# 	'overlap': 0.5,
	}

	# segments, info = model.transcribe(
	segments, info = pipeline.transcribe(
		audio_path,
		language=language_code,
		temperature=0,  # if temp higher than 0, beam_size not used
		best_of=3,
		compression_ratio_threshold=1.3,
		no_speech_threshold=0.6,
		condition_on_previous_text=False,
		task='transcribe',
		beam_size=5,
		word_timestamps=True,
		hallucination_silence_threshold=2,
		# repetition_penalty=1,
		vad_filter=True,
		vad_parameters=vad_params,
		#log_progress=True,
		batch_size=settings.WHISPER_BATCH_SIZE
	)

	# Show what metadata comes back from whisper transcription
	from dataclasses import dataclass, asdict
	logger.debug(f"Transcription info: {asdict(info)}, media={media_id}, user={user_id}")

	# Build SRT list of dictionaries with 'index', 'start', 'end', 'text' keys
	# Prepared for segment model bulk create
	logger.debug(f"Transcribing audio segments: media={media_id}, user={user_id}")
	

	### FIX FOR INCORRECT PUNCTUATION PLACEMENT FOR REVERSE LANGUAGES

	# FROM: https://stackoverflow.com/questions/69424382/fixing-rtl-texts-from-logical-to-visual-before-embedding-in-video-as-subtitle/77587568?noredirect=1#comment138344140_77587568
	# Such preprocessing for FFmpeg's subtitles is possible. 
	# Here is an example of a python script that parses an existing .srt file, 
	# determines for every section if it is rtl or not, 
	# and adds the Right to Left Embedding unicode character to the beginning of the section if it is indeed rtl, 
	# and the Pop Directional Formatting to the section's end. 
	# When burned in by FFmpeg, the result solves both broken sentences and punctuation placement.
	
	# # Source - https://stackoverflow.com/a
	# # Posted by Ron Regev, modified by community. See post 'Timeline' for change history
	# # Retrieved 2026-01-14, License - CC BY-SA 4.0
	# import pysrt
	# from collections import Counter
	# import unicodedata as ud
	
	# # Function that detects the dominant writing direction of a string
	# # https://stackoverflow.com/a/75739782/10327858
	# def dominant_strong_direction(s):
	# 	count = Counter([ud.bidirectional(c) for c in list(s)])
	# 	rtl_count = count['R'] + count['AL'] + count['RLE'] + count["RLI"]
	# 	ltr_count = count['L'] + count['LRE'] + count["LRI"] 
	# 	return "rtl" if rtl_count > ltr_count else "ltr"
	
	# filename = "file.srt"
	# subs = pysrt.open(filename)
	# for sub in subs:
	# 	if dominant_strong_direction(sub.text) == "rtl":
	# 		sub.text = "\u202b"+sub.text+"\u202c"
	
	# subs.save(filename, encoding='utf-8')

	# Include words in the SRT lines
	# srt_lines = []
	# idx = 1
	# for seg in segments:
	# 	word_list = []
	# 	start = seg.start
	# 	end = seg.end
	# 	text = seg.text.strip()
	# 	confidence = compute_confidence(seg)

	# 	word_idx = 1
	# 	for word in seg.words:
	# 		word_list.append({"idx": word_idx, "start": word.start, "end": word.end, "text": word.word})
	# 		word_idx += 1

	# 	srt_lines.append({"idx": idx, "start": start, "end": end, "text": text, "confidence": confidence, "words": word_list})

	# 	# Log each segment as it's being transcribed
	# 	start_time = srt_tools.format_ts(start)
	# 	end_time = srt_tools.format_ts(end)
	# 	logger.debug(f"Transcribing segment={idx}|{start_time}|{end_time}|{text}|{confidence}, media={media_id}, user={user_id}")
		
	# 	# Progress could be tracked here
		
	# 	idx += 1


	# ## Chop up the segment for readability
	# # This is needed after adding faster-whisper batched pipeline above
	# MAX_DURATION = 5.0
	# idx = 1
	# srt_lines = []

	# for seg in segments:
	# 	confidence = compute_confidence(seg)

	# 	current_words = []
	# 	start_time = None

	# 	for word in seg.words:
	# 		if start_time is None:
	# 			start_time = word.start

	# 		# Check duration before adding the word to keep timing stable
	# 		if word.end - start_time > MAX_DURATION and current_words:
	# 			#emit_srt_line(idx, start_time, current_words[-1].end, current_words, confidence)
	# 			text = " ".join(w.word.strip() for w in current_words)
	# 			srt_lines.append({
	# 				"idx": idx,
	# 				"start": start_time,
	# 				"end": end_time,
	# 				"text": text,
	# 				"confidence": confidence,
	# 			})
	# 			stime = srt_tools.format_ts(start_time)
	# 			etime = srt_tools.format_ts(end_time)
	# 			logger.debug(f"Transcribe segment={idx}|{stime}|{etime}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 			idx += 1

	# 			current_words = []
	# 			start_time = word.start

	# 		current_words.append(word)

	# 	# Flush remainder of the segment
	# 	if current_words:
	# 		#emit_srt_line(idx, start_time, current_words[-1].end, current_words, confidence)
	# 		text = " ".join(w.word.strip() for w in current_words)

	# 		srt_lines.append({
	# 			"idx": idx,
	# 			"start": start_time,
	# 			"end": end_time,
	# 			"text": text,
	# 			"confidence": confidence,
	# 		})

	# 		stime = srt_tools.format_ts(start_time)
	# 		etime = srt_tools.format_ts(end_time)
	# 		logger.debug(f"Transcribe segment={idx}|{stime}|{etime}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 		idx += 1


	
	# MAX_DURATION = 5.0
	# idx = 1
	# srt_lines = []

	# # Transcription occurs when looping 'segments' or when converted to a list. Ex: segments = list(segments)
	# for seg in segments:
	# 	confidence = compute_confidence(seg)
	# 	current_words = []
	# 	start_time = None

	# 	for word in seg.words:
	# 		if start_time is None:
	# 			start_time = word.start

	# 		current_words.append(word)

	# 		if word.end - start_time >= MAX_DURATION:
	# 			end_time = word.end
	# 			text = " ".join(w.word.strip() for w in current_words)
	# 			srt_lines.append({
	# 				"idx": idx,
	# 				"start": start_time,
	# 				"end": end_time,
	# 				"text": text,
	# 				"confidence": confidence
	# 			})
	# 			stime = srt_tools.format_ts(start_time)
	# 			etime = srt_tools.format_ts(end_time)
	# 			logger.debug(f"Transcribe segment={idx}|{stime}|{etime}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 			current_words = []
	# 			start_time = None
	# 			idx += 1

	# 	if current_words:
	# 		end_time = current_words[-1].end
	# 		text = " ".join(w.word.strip() for w in current_words)
	# 		srt_lines.append({
	# 			"idx": idx,
	# 			"start": start_time,
	# 			"end": end_time,
	# 			"text": text,
	# 			"confidence": confidence
	# 		})

	# 		# Log each segment as it's being transcribed
	# 		stime = srt_tools.format_ts(start_time)
	# 		etime = srt_tools.format_ts(end_time)
	# 		logger.debug(f"Transcribe segment={idx}|{stime}|{etime}|{confidence}|{text}|, media={media_id}, user={user_id}")

	# 	idx += 1



	## Original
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
		logger.debug(f"Transcribe segment={idx}|{start_time}|{end_time}|{confidence}|{text}|, media={media_id}, user={user_id}")
		
		# Progress could be tracked here
		
		idx += 1

	return srt_lines
