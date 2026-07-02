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
from faster_whisper import BatchedInferencePipeline
WHISPER_MODELS_BASE_PATH = Path(settings.WHISPER_MODELS_PATH)

from transcriptions.utils import srt_tools

logger = logging.getLogger('transcriptions')

# Enforce Torch max CPU threads and interop threads
import torch
torch.set_num_threads(settings.TORCH_NUM_THREADS)
#torch.set_num_interop_threads(settings.TORCH_NUM_INTEROP_THREADS)
torch.set_grad_enabled(settings.TORCH_GRAD_ENABLED)


# _models_cache = {}

from threading import Lock

_whisper_model = None
_whisper_lock = Lock()

# multiple models
# _models = {}
# _models_lock = Lock()

# https://github.com/SYSTRAN/faster-whisper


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
	Get Whisper model for transcription and persist in system memory.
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

# Detect the language of the audio file using faster-whisper
def detect_language(media_id, user_id, audio_path, max_segments):
	"""Detect the language of the extracted audio file using a short transcription.
	Limits processing to the first settings.WHISPER_MAX_AUDIO_SEGMENTS to reduce detection time.
	Args:
		audio_path: Path to the extracted wav audio file
		max_segments: Maximum number of audio segments to process for language detection
	Returns:
		str: Language code (e.g., 'en', 'fr', 'de', 'it', 'es', etc.)
	Errors:
		ValueError: If the language is not supported
		FileNotFoundError: If the audio file is not found
		Exception: If an error occurs during language detection
	"""
	try:
		# Use a multi-language model for language detection, not the '*.en' model
		model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)

		# "Improve" transcription quality
		vad_params = {
			'min_silence_duration_ms': 500,
		# 	'speech_duration_ms': 30,
		# 	'threshold': 0.5,
		# 	'overlap': 0.5,
		}

		# Don't specify language to enable automatic detection
		pipeline = BatchedInferencePipeline(model)

		#segments, info = model.transcribe(
		segments, info = pipeline.transcribe(
			audio_path,
			language=None,
			#temperature=0,
			#best_of=3,
			#compression_ratio_threshold=1.3,
			#no_speech_threshold=0.6,
#			condition_on_previous_text=False,
			task='transcribe',
			beam_size=5,
			vad_filter=True,
			vad_parameters=vad_params,
			without_timestamps=True
		)

		# The detected language is in the info object
		detected_language = info.language.lower()  # 'en'
		probability = info.language_probability * 100
		logger.debug(f"Language detected: language={detected_language}, probability={probability:.2f}%, media={media_id}, user={user_id}")

		# Is this language enabled in the system?
		original_language_enabled = Language.objects.filter(enabled=True, language_code=detected_language).exists()
		if not original_language_enabled:
			# original_language = Language.objects.get(language_code='en').first()
			logger.error(f"Unsupported language: language={detected_language}, media={media_id}, user={user_id}")
			raise ValueError(f"Unsupported language: language={detected_language}, media={media_id}, user={user_id}")
		
		original_language = detected_language
		logger.debug(f"Supported language found in database: language={detected_language}, media={media_id}, user={user_id}")
	
	except Exception as e:
		media = Media.objects.get(pk=media_id)
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=["status", "last_error"])
		logger.error(f"Error detecting original language: audio_path={audio_path}, media={media_id}, user={user_id}, error='{e}'")

	return original_language


def transcribe_to_srt(media_id, user_id, audio_path, language):
	"""
	Transcribe English and Foreign languages.
	Use the English-only models if the original language is English.
	Whisper transcribes to English by default so specify the language code if not English.
	"""
	# if language_code == 'en':
	# 	model = get_whisper_model(settings.WHISPER_MODEL_ENGLISH, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	# else:
	# 	model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	model = get_whisper_model(settings.WHISPER_MODEL, settings.WHISPER_DEVICE, settings.WHISPER_COMPUTE_TYPE)
	
	# BatchedInferencePipeline accepts batch_size and processes audio in batched chunks for better throughput
	# April 22 2026, removing batching for now, too many transcription text issues
	# pipeline = BatchedInferencePipeline(model)

	# Improve transcription quality
	vad_params = {
		'min_silence_duration_ms': 500, # made sentences longer
	# 	'speech_duration_ms': 30,
	# 	'overlap': 0.5,
		# added june 1 2026
	 	'threshold': 0.5,
	 	'min_speech_duration_ms': 250,
		'speech_pad_ms': 100,
		#
	}

	# -----------------------------
	# 1. Transcription (rough timing)
	# -----------------------------
	word_timestamps_enabled = True
	if settings.WHISPERX_ENABLED:
		word_timestamps_enabled = False

	#segments, info = pipeline.transcribe(
	segments, info = model.transcribe(
		audio_path,
		language=language.language_code,
		temperature=0,  # if temp higher than 0, beam_size not used
		best_of=3,
		compression_ratio_threshold=1.3,
		no_speech_threshold=0.6,
		condition_on_previous_text=False,
		task='transcribe',
		beam_size=5,
		word_timestamps=word_timestamps_enabled,  # word timestamps are added during WhisperX alignment
		hallucination_silence_threshold=2.0,
		# repetition_penalty=1,
		no_repeat_ngram_size=3, # added june 1 2026
		vad_filter=True,
		vad_parameters=vad_params,
		#log_progress=True,
		# batch_size=settings.WHISPER_BATCH_SIZE  # for batched pipeline
	)

	# Show what metadata comes back from whisper transcription
	from dataclasses import dataclass, asdict
	logger.debug(f"Transcription info: {asdict(info)}, media={media_id}, user={user_id}")

	logger.info(f"Transcribing audio: language={language.language_code}, media={media_id}, user={user_id}")

	# -----------------------------
	# 2. WhisperX Alignment (precise timing)
	# -----------------------------

	aligned_word_segments = None
	if settings.WHISPERX_ENABLED:
		import whisperx
		from transcriptions.utils.whisperx_local import load_align_model as load_whisperx_align_model

		# Convert transcription segments to WhisperX format
		result = {
			"segments": [
				{
					"start": seg.start,
					"end": seg.end,
					"text": seg.text,
				}
				# The actual transcription happens when looping over segments
				for seg in segments
			]
		}

		# -----------------------------
		# 2. WhisperX aligns the transcription segments based on the original extracted audio
		# Creates accurate word timestamps aligned to voice
		# -----------------------------

		### Alignment Models supported by WhisperX
		# DEFAULT_ALIGN_MODELS_TORCH = {
		# 	"en": "WAV2VEC2_ASR_BASE_960H",
		# 	"fr": "VOXPOPULI_ASR_BASE_10K_FR",
		# 	"de": "VOXPOPULI_ASR_BASE_10K_DE",
		# 	"es": "VOXPOPULI_ASR_BASE_10K_ES",
		# 	"it": "VOXPOPULI_ASR_BASE_10K_IT",
		# }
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
		# 	"nn": "NbAiLab/nb-wav2vec2-1b-nynorsk",
		# 	"no": "NbAiLab/nb-wav2vec2-1b-bokmaal-v2",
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


		logger.info(f"WhisperX alignment started: language={info.language}, media={media_id}, user={user_id}")

		logger.debug(f"Torch max CPU threads and interop threads: num_threads={settings.TORCH_NUM_THREADS}, num_interop_threads={settings.TORCH_NUM_INTEROP_THREADS}, grad_enabled={settings.TORCH_GRAD_ENABLED}")

		try:
			model_a, metadata = load_whisperx_align_model(info.language, settings.WHISPER_DEVICE, settings.WHISPERX_ALIGN_MODELS_PATH)
		except Exception as e:
			logger.error(f"Error loading WhisperX alignment model: language={info.language}, media={media_id}, user={user_id}, error='{e}'")
			# raise e
		
		# Only run the alignment if the model and metadata are loaded
		# If not, just skip WhisperX alignment and use the unaligned segments from the transcription
		if model_a is None or metadata is None:
			logger.error(f"WhisperX alignment model missing or metadata not loaded: language={info.language}, media={media_id}, user={user_id}")
		else:
			# Grab the extracted audio file
			# If it fails, just skip and use the unaligned segments from the transcription
			try:
				audio = whisperx.load_audio(audio_path)
				logger.debug(f"WhisperX loaded audio: path={audio_path}, language={info.language}, media={media_id}, user={user_id}")
			except Exception as e:
				logger.error(f"Error loading audio for WhisperX alignment: path={audio_path}, language={info.language}, media={media_id}, user={user_id}, error='{e}'")
				logger.warning(f"Skipping WhisperX alignment: language={info.language}, media={media_id}, user={user_id}")

			# Align the transcription segments based on the original extracted audio
			# If it fails, just skip and use the unaligned segments from the transcription
			try:
				aligned_result = whisperx.align(result['segments'], model_a, metadata, audio, settings.WHISPER_DEVICE)
				aligned_word_segments = aligned_result['word_segments']
				word_segments = aligned_word_segments
				logger.info(f"WhisperX alignment completed: language={info.language}, media={media_id}, user={user_id}")
			except Exception as e:
				logger.error(f"Error occurred during WhisperX alignment: language={info.language}, media={media_id}, user={user_id}, error='{e}'")
				logger.warning(f"Skipping WhisperX alignment: language={info.language}, media={media_id}, user={user_id}")
				# Fallback to unaligned word segments
				word_segments = [
					{"word": w.word.strip(), "start": w.start, "end": w.end}
					for seg in segments
					for w in (getattr(seg, "words", None) or [])
					if w.start is not None and w.end is not None and w.end > w.start
				]
	else:
		logger.warning(f"WhisperX alignment is disabled: language={info.language}, media={media_id}, user={user_id}")

		# Flat word list for subtitle_segmentation_rules: {"word", "start", "end"} per entry
		word_segments = [
			{"word": w.word.strip(), "start": w.start, "end": w.end}
			for seg in segments
			for w in (getattr(seg, "words", None) or [])
			if w.start is not None and w.end is not None and w.end > w.start
		]

		# -----------------------------
		# 3. WhisperX diarization tags the speaker
		# -----------------------------

		# where is the diarization model?
		# https://github.com/m-bain/whisperX/blob/main/whisperx/diarize.py
		# diarize_model = DiarizationPipeline(token=YOUR_HF_TOKEN, device=settings.WHISPER_DEVICE)
		# diarize_segments = whisperx.diarize_model(audio)
		# result = whisperx.assign_word_speakers(diarize_segments, aligned_result)
		# print(result["segments"]) # segments are now assigned speaker IDs

		# -----------------------------
		# 4. Subtitle Segmentation Rules
		# Apply subtitle segmentation rules to the aligned word segments
		# Aligned word segments data example:
		# [
		# 	{'word': 'Hi', 'start': np.float64(0.223), 'end': np.float64(0.385), 'score': np.float64(0.829)}, 
		# 	{'word': 'folks,', 'start': np.float64(0.466), 'end': np.float64(0.749), 'score': np.float64(0.939)},
		# 	...
		# ]
		# -----------------------------

	subtitle_segments = srt_tools.subtitle_segmentation_rules(
		word_segments or [],
		settings.WHISPER_SEGMENT_MAX_CHARS, 
		settings.WHISPER_SEGMENT_MAX_DURATION, 
		settings.WHISPER_SEGMENT_MIN_DURATION, 
		language, 
		user_id,
	)

	# -----------------------------
	# 5. Build transcription segment & word data (list of dictionaries) for task to save to database
	# -----------------------------

	srt_lines = []

	for idx, seg in enumerate(subtitle_segments, start=1):
		srt_lines.append({
			"idx": idx,
			"start": seg["start"],
			"end": seg["end"],
			"text": seg["text"],
			"words": seg["words"],
		})
		logger.debug(f"Transcribed segment={idx}|{srt_tools.format_ts(seg['start'])}|{srt_tools.format_ts(seg['end'])}|{seg['text']}|, media={media_id}, user={user_id}")

	return srt_lines


# ------------------------
# REFERENCE
# ------------------------

	# # Chop up the segment for readability
	# # This is needed after adding faster-whisper batched pipeline method

	# # Split long segments into readable chunks (max duration per line); keep hyphenated words together
	# MAX_SEGMENT_DURATION = settings.WHISPER_SEGMENT_MAX_DURATION
	# srt_lines = []
	# idx = 1
	# for seg in segments:
	# 	confidence = srt_tools.compute_confidence(seg)
	# 	words = getattr(seg, "words", None)
	# 	if not words:
	# 		# No word timestamps: emit one line per segment
	# 		start, end = seg.start, seg.end
	# 		text = seg.text.strip()
	# 		srt_lines.append({"idx": idx, "start": start, "end": end, "text": text, "confidence": confidence, "words": []})
	# 		logger.debug(f"Transcribe segment={idx}|{srt_tools.format_ts(start)}|{srt_tools.format_ts(end)}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 		idx += 1
	# 		continue

	# 	words_list = list(words)
	# 	current_words = []
	# 	start_time = None
	# 	i = 0
	# 	while i < len(words_list):
	# 		word = words_list[i]
	# 		if start_time is None:
	# 			start_time = word.start
	# 		current_words.append(word)
	# 		if word.end - start_time >= MAX_SEGMENT_DURATION and current_words:
	# 			# Don't end chunk with a lone hyphen: pull in following word(s) so hyphenated words stay together
	# 			while current_words and current_words[-1].word.strip() == "-":
	# 				if i + 1 < len(words_list):
	# 					i += 1
	# 					current_words.append(words_list[i])
	# 				else:
	# 					break
	# 			# Don't break before a word that starts with hyphen (e.g. '-renowned' after 'world')
	# 			while i + 1 < len(words_list) and words_list[i + 1].word.strip().startswith("-"):
	# 				i += 1
	# 				current_words.append(words_list[i])
	# 			end_time = current_words[-1].end
	# 			text = srt_tools.join_words_for_srt(current_words)
	# 			srt_lines.append({
	# 				"idx": idx,
	# 				"start": start_time,
	# 				"end": end_time,
	# 				"text": text,
	# 				"confidence": confidence,
	# 				"words": [{"text": w.word.strip()[:100], "start": w.start, "end": w.end} for w in current_words if w.end is not None and w.start is not None and w.end > w.start],
	# 			})
	# 			logger.debug(f"Transcribe segment={idx}|{srt_tools.format_ts(start_time)}|{srt_tools.format_ts(end_time)}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 			idx += 1
	# 			current_words = []
	# 			start_time = None
	# 		i += 1

	# 	if current_words:
	# 		end_time = current_words[-1].end
	# 		text = srt_tools.join_words_for_srt(current_words)
	# 		srt_lines.append({
	# 			"idx": idx,
	# 			"start": start_time,
	# 			"end": end_time,
	# 			"text": text,
	# 			"confidence": confidence,
	# 			"words": [{"text": w.word.strip()[:100], "start": w.start, "end": w.end} for w in current_words if w.end is not None and w.start is not None and w.end > w.start],
	# 		})
	# 		logger.debug(f"Transcribe segment={idx}|{srt_tools.format_ts(start_time)}|{srt_tools.format_ts(end_time)}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 		idx += 1

	# return srt_lines
