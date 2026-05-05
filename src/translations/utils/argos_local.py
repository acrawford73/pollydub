import logging

from argostranslate import translate

logger = logging.getLogger('translations')


class ArgosTranslator:
	""" Translate text using Argos Translate. """
	def translate(self, text, source_lang, target_lang):
		translated_text = translate.translate(text, source_lang.code, target_lang.code)
		logger.debug(f"Translated: source='{text}', target='{translated_text}', source_lang={source_lang.code}, target_lang={target_lang.code}")
		return translated_text
