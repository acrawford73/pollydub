import logging
logger = logging.getLogger('translations')

from languages.models import Language

from argostranslate import translate

# https://github.com/argosopentech/argos-translate
# https://community.libretranslate.com/t/using-argos-translate-without-nvidia-dependencies/1061
# https://docs.libretranslate.com/guides/installation/


class ArgosTranslator:
	"""
	Translate text to target language using Argos Translate.
	This is the translator class for media translations.
	"""
	def translate(self, media_id, user_id, text, source_lang, target_lang):
		source_lang_code = source_lang.language_code
		target_lang_code = target_lang.language_code

		try:
			translated_text = translate.translate(text, source_lang_code, target_lang_code)
			logger.debug(f"Argos translated: text='{text}', translated_text='{translated_text}', original_language={source_lang_code}, target_language={target_lang_code}, media={media_id}, user={user_id}")
			return translated_text
		except Exception as e:
			logger.error(f"Argos translation error: text='{text}', original_language={source_lang_code}, target_language={target_lang_code}, media={media_id}, user={user_id}, error='{e}'")
			return None


class ArgosTranslatorText:
	"""
	Translate text to target language using Argos Translate.
	This is the translator class for text-only translations.
	Language inputs are Language objects.
	"""
	def translate(self, user_id, text, source_lang, target_lang):
		source_lang_code = source_lang.language_code
		target_lang_code = target_lang.language_code

		try:
			translated_text = translate.translate(text, source_lang_code, target_lang_code)
			logger.debug(f"Argos translated text: text='{text}', translated_text='{translated_text}', original_language={source_lang_code}, target_language={target_lang_code}, user={user_id}")
			return translated_text
		except Exception as e:
			logger.error(f"Argos translation error: text='{text}', original_language={source_lang_code}, target_language={target_lang_code}, user={user_id}, error='{e}'")
			return None
