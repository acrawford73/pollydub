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
			try:
				get_whisper_model(
					settings.WHISPER_MODEL,
					settings.WHISPER_DEVICE,
					settings.WHISPER_COMPUTE_TYPE,
				)
				logger.debug("Whisper model preloaded successfully")
			except Exception:
				logger.exception("Failed to preload Whisper model!")
			
			import psutil, os
			process = psutil.Process(os.getpid())
			logger.info(
				"Celery worker memory after Whisper loaded: %.2f MB",
				process.memory_info().rss / 1024 / 1024,
			)
