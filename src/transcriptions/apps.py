from django.apps import AppConfig
from django.conf import settings

from celery.signals import worker_process_init

import logging
logger = logging.getLogger('transcriptions')


class TranscriptionsConfig(AppConfig):
	default_auto_field = 'django.db.models.BigAutoField'
	name = 'transcriptions'

	# Whisper model persistence in system memory
	def ready(self):
		from transcriptions.utils.whisper_local import get_whisper_model

		@worker_process_init.connect
		def preload_whisper_model(**kwargs):

			# Multi-language model
			wm = settings.WHISPER_MODEL
			try:
				get_whisper_model(
					settings.WHISPER_MODEL,
					settings.WHISPER_DEVICE,
					settings.WHISPER_COMPUTE_TYPE,
				)
				logger.debug(f"Whisper model preloaded successfully: model={wm}")
			except Exception:
				logger.exception(f"Failed to preload Whisper model: model={wm}")

			# English only model
			# wm = settings.WHISPER_MODEL_ENGLISH
			# try:
			# 	get_whisper_model(
			# 		settings.WHISPER_MODEL_ENGLISH,
			# 		settings.WHISPER_DEVICE,
			# 		settings.WHISPER_COMPUTE_TYPE,
			# 	)
			# 	logger.debug(f"Whisper model preloaded successfully. model={wm}")
			# except Exception:
			# 	model = settings.WHISPER_MODEL_ENGLISH
			# 	logger.exception(f"Failed to preload Whisper English model: model={wm}")
			
			import psutil, os
			process = psutil.Process(os.getpid())
			logger.info(
				"Celery worker memory after Whisper loaded: %.2f MB",
				process.memory_info().rss / 1024 / 1024,
			)
