from django.apps import AppConfig
from django.core.cache import cache
import logging


class CoreConfig(AppConfig):
	default_auto_field = "django.db.models.BigAutoField"
	name = "core"

	def ready(self):
		import core.signals  # registers signals

		from .models import LoggerConfig

		configs = cache.get("dynamic_logger_levels")

		if not configs:
			configs = {
				obj.name: obj.level
				for obj in LoggerConfig.objects.all()
			}
			cache.set("dynamic_logger_levels", configs, timeout=None)

		for name, level_name in configs.items():
			level = getattr(logging, level_name.upper(), None)
			if level:
				logging.getLogger(name).setLevel(level)
