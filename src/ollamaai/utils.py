# Interface to Ollama API

# Build Your Own UNCENSORED AI Running Completely Offline
# https://www.youtube.com/watch?v=SkEUXfv9sEo

import json
import logging
import asyncio

from django.conf import settings

# from ollama import generate, GenerateResponse, GenerateResponseFormat
import ollama as ollama_api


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

	pre_prompt = "Summarize the following text in 1-3 paragraphs and extract between 10-20 keywords. Text:"
	post_prompt = "Return only JSON matching the provided schema."
	prompt = f"{pre_prompt} {text} {post_prompt}"

	# Remote Ollama host
	client = ollama_api.Client(host=OLLAMA_HOST)

	response = client.generate(
		model=OLLAMA_MODEL,
		prompt=prompt,
		think=False,
		stream=False,
		format=schema,
		options={
			'temperature': 0.1,
			'num_predict': 300,
		}
	)
	
	# Parse the response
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
