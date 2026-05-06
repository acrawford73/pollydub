import logging

logger = logging.getLogger('translations')

from argostranslate import translate


class ArgosTranslator:
	""" Translate text using Argos Translate. """
	def translate(self, media_id, user_id, text, source_lang, target_lang):
		try:
			translated_text = translate.translate(text, source_lang.code, target_lang.code)
		except Exception as e:
			logger.error(f"Error translating text with Argos Translate: media={media_id}, user={user_id}, error='{e}'")
			return None
		logger.debug(f"Translated with Argos Translate: source_lang={source_lang.code}, target_lang={target_lang.code}, media={media_id}, user={user_id}")
		return translated_text
