import os
import tempfile

#from argostranslate import package, translate
#from transformers import MarianMTModel, MarianTokenizer

_loaded = set()


def ensure_model(src="en", tgt="es"):
	global _loaded
	key = f"{src}-{tgt}"
	if key in _loaded:
		return
	
	# Expect Argos packages preinstalled. You can install models at deploy time.
	# If not installed, raise with clear message.
	avail = translate.get_installed_languages()
	src_lang = next((l for l in avail if l.code == src), None)
	if not src_lang:
		raise RuntimeError(f"Argos model for {src} not installed")
	tgt_lang = next((l for l in avail if l.code == tgt), None)
	if not tgt_lang:
		raise RuntimeError(f"Argos model for {tgt} not installed")
	_loaded.add(key)


def translate_lines(lines, src="en", tgt="es"):
	ensure_model(src, tgt)
	installed = translate.get_installed_languages()
	src_lang = next(l for l in installed if l.code == src)
	tgt_lang = next(l for l in installed if l.code == tgt)
	translator = src_lang.get_translation(tgt_lang)
	return [translator.translate(l) if l.strip() else "" for l in lines]
