import os
import logging
import tempfile
import time
from pathlib import Path

from django.conf import settings

from transformers import MarianMTModel, MarianTokenizer, MarianConfig

from transcriptions.utils import srt_tools

logger = logging.getLogger('translations')

BASE_MARIAN_MODELS_PATH = Path(settings.MARIAN_MODELS_PATH)

# class MarianTranslator:
# 	def translate(self, text, source_lang, target_lang):
# 		return translate.translate(
# 			text,
# 			source_lang.code,
# 			target_lang.code,
# 		)


def get_marian_model(src, tgt):
	"""
	Load specified offline installed Marian translation model
	Files must be already downloaded and stored on server under ~/models/marian/{model}
	""" 
	configuration = MarianConfig()

	model_name = f"Helsinki-NLP/opus-mt-{src}-{tgt}"
	model_path_local = BASE_MARIAN_MODELS_PATH / model_name
	if not model_path_local.exists():
		logger.error(f"Marian model not found: {model_path_local}")
		raise FileNotFoundError(f"Marian model not found: {model_path_local}")
	logger.debug(f"Marian model found: {model_path_local}")

	tokenizer = MarianTokenizer.from_pretrained(model_name)
	_model = MarianMTModel.from_pretrained(model_name)

	# Initializing a Marian Helsinki-NLP/opus-mt-en-de style configuration
	# model = MarianModel(configuration)
	# configuration = model.config
	return _model


def translate_lang_to_lang(media_id, user_id, segments, src, tgt):
	"""
	MarianMT translates from one language to another.
	"""
	try:
		model = get_marian_model(src, tgt)
	except Exception as e:
		logger.error(f"Error loading Marian model: media={media_id}, user={user_id}, error='{e}'")
		return None

	# Tokenize and Translate
	src_text = []
	for segment in segments:
		src_text.append(segment)
	
	inputs = tokenizer(src_text, return_tensors="pt", padding=True, truncation=True)
	translated = model.generate(**inputs)
	translated_text = tokenizer.batch_decode(translated, skip_special_tokens=True)

	logger.debug(f"Translated: source_lang={src}, target_lang={tgt}, media={media_id}, user={user_id}")
	return translated_text
