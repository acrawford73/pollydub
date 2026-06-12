# Interface to Ollama API

# Build Your Own UNCENSORED AI Running Completely Offline
# https://www.youtube.com/watch?v=SkEUXfv9sEo


import logging
logger = logging.getLogger('ollama')

from transcriptions.models import Transcription
from transcriptions.utils import group_segments_into_sentences
from ollama.utils import ollama


def generate_summary(text):
	"""
	Generate a summary and keywords for the text using Ollama.
	Call the Ollama API to generate a summary and keywords for the text.
	"""
	summary = None
	keywords = []
	
	# Call the Ollama API to generate a summary and keywords for the text
	summary = ollama.generate_summary(text)
	keywords = list(ollama.generate_keywords(text))
	
	if not summary.strip():
		logger.error(f"No summary found for text")
		raise RuntimeError(f"No summary found for text")
		return None
	
	if not keywords:
		logger.error(f"No keywords found for text: text")
		raise RuntimeError(f"No keywords found for text")
		return None
	
	return summary, keywords

