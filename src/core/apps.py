from django.apps import AppConfig
from django.core.cache import cache
import logging


class CoreConfig(AppConfig):
	default_auto_field = "django.db.models.BigAutoField"
	name = "core"

	def ready(self):
		import core.signals  # registers signals

