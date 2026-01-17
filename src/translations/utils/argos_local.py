
from argostranslate import translate

class ArgosTranslator:
	def translate(self, text, source_lang, target_lang):
		return translate.translate(
			text,
			source_lang.code,
			target_lang.code,
		)
