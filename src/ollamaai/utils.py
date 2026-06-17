# Interface to local Ollama API

# Build Your Own UNCENSORED AI Running Completely Offline
# https://www.youtube.com/watch?v=SkEUXfv9sEo

import json
import logging

from django.conf import settings

import ollama as ollama_api


logger = logging.getLogger('ollamaai')


OLLAMA_MODEL = settings.OLLAMA_MODEL
OLLAMA_HOST = settings.OLLAMA_HOST
OLLAMA_API_URL = settings.OLLAMA_API_URL
OLLAMA_API_KEY = settings.OLLAMA_API_KEY
OLLAMA_API_TIMEOUT = settings.OLLAMA_API_TIMEOUT
OLLAMA_NUM_THREADS = settings.OLLAMA_NUM_THREADS


def generate_summary(text):
	""" Generate a summary and keywords for the given text using local Ollama API. """
	summary = None
	keywords = []

	schema = {
		"type": "object",
		"properties": {
			"summary": {
				"type": "string"
			},
			"keywords": {
				"type": "array",
				"items": {
					"type": "string"
				}
			}
		},
		"required": ["summary", "keywords"]
	}

	pre_prompt = "Summarize the following text in 1-3 paragraphs and extract between 10-20 keywords. Prioritize shorter keywords. Text:"
	post_prompt = "Return only JSON matching the provided schema."
	prompt = f"{pre_prompt} {text} {post_prompt}"

	# Remote Ollama host
	client = ollama_api.Client(host=OLLAMA_HOST, timeout=OLLAMA_API_TIMEOUT)

	try:
		response = client.generate(
			model=OLLAMA_MODEL,
			prompt=prompt,
			think=False,
			stream=False,
			format=schema,
			options={
				'temperature': 0.1,
				'num_predict': 300,
				'num_thread': OLLAMA_NUM_THREADS, # Ex: 32 cores / 8 threads = 4x parallel processing
			}
		)
	except ConnectionError as exc:
		logger.exception("Failed to connect to Ollama host=%s", OLLAMA_HOST)
		raise RuntimeError("Failed to connect to Ollama") from exc
	except ollama_api.ResponseError as exc:
		logger.exception("Ollama API returned an error: %s", exc)
		raise RuntimeError(f"Ollama API request failed: {exc}") from exc
	except Exception as exc:
		logger.exception("Ollama API request failed after %s seconds: %s", OLLAMA_API_TIMEOUT, exc)
		raise RuntimeError(f"Ollama API request failed: {exc}") from exc

	try:
		response_data = json.loads(response.response)
	except json.JSONDecodeError as exc:
		logger.exception("Failed to parse Ollama JSON response")
		raise RuntimeError("Invalid JSON returned by Ollama") from exc

	summary = response_data.get('summary')
	keywords = response_data.get('keywords', [])

	return summary, keywords



def combine_text(transcription_text):
	"""Combine ordered transcription segment text into a single string."""
	return " ".join(
		text for segment in transcription_text
		if (text := segment.text.strip())
	)
