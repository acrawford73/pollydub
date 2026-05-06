import logging
logger = logging.getLogger('translations')

from languages.models import Language
from argostranslate import translate
from argostranslate.translate import LanguageNotFoundError, UnsupportedLanguagePairError, NotInstalledError, UnknownError


class ArgosTranslator:
	""" Translate text to target language using Argos Translate. """
	def translate(self, media_id, user_id, text, source_lang, target_lang):
		source_lang_code = source_lang.language_code
		target_lang_code = target_lang.language_code

		try:
			translated_text = translate.translate(text, source_lang_code, target_lang_code)
			logger.debug(f"Translation with Argos Translate successful: source_lang={source_lang_code}, target_lang={target_lang_code}, media={media_id}, user={user_id}")
			return translated_text
		except LanguageNotFoundError as e:
			logger.error(f"Language not found: media={media_id}, user={user_id}, error='{e}'")
			return None
		except UnsupportedLanguagePairError as e:
			logger.error(f"Argos Unsupported language pair: media={media_id}, user={user_id}, error='{e}'")
			return None
		except NotInstalledError as e:
			logger.error(f"Argos Language model not installed: media={media_id}, user={user_id}, error='{e}'")
			return None
		except UnknownError as e:
			logger.error(f"Unknown error with Argos Translate: media={media_id}, user={user_id}, error='{e}'")
			return None
		except Exception as e:
			logger.error(f"Error translating text with Argos Translate: media={media_id}, user={user_id}, error='{e}'")
			return None

