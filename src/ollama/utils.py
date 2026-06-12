# Interface to Ollama API

# Build Your Own UNCENSORED AI Running Completely Offline
# https://www.youtube.com/watch?v=SkEUXfv9sEo

import json
import logging
import asyncio

from django.conf import settings

from ollama import AsyncClient
from ollama import generate, chat, GenerateResponse, GenerateResponseFormat

logger = logging.getLogger('ollama')


OLLAMA_MODEL = settings.OLLAMA_MODEL
OLLAMA_HOST = settings.OLLAMA_HOST
OLLAMA_API_URL = settings.OLLAMA_API_URL
OLLAMA_API_KEY = settings.OLLAMA_API_KEY


def generate_summary(text):
	"""
	Generate a summary and keywords for the given text using Ollama.
	"""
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

	pre_prompt = "Summarize the following text and extract between 10 to 20 keywords. TEXT:"
	post_prompt = "Return the summary and keywords in a JSON object based on the format provided."
	prompt = f"{pre_prompt} {text} {post_prompt}"

	response: GenerateResponse = generate(
		model=OLLAMA_MODEL,
		prompt=prompt,
		think=False,
		stream=False,
		format=schema,
		options={
			'temperature': 0.1,
			'num_predict': 1000,
		}
	)
	
	# Parse the response
	response_data = json.loads(response.response)

	summary = response_data.get('summary')
	keywords = response_data.get('keywords', [])

	logger.debug(f"Ollama API response data: {response_data}")
	logger.debug(f"Summary: {summary}")
	logger.debug(f"Keywords: {keywords}")

	if not summary:
		logger.error(f"No summary found for given text.")
		raise RuntimeError(f"No summary found for given text.")
		return None
	
	if not keywords:
		logger.error(f"No keywords found for given text.")
		raise RuntimeError(f"No keywords found for given text.")
		return None
	
	return summary, keywords

