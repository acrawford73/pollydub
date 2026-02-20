import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from django.db.utils import ProgrammingError
from .models import LoggerConfig

CACHE_KEY = "dynamic_logger_levels"


def rebuild_cache():
	try:
		configs = {
			obj.name: obj.level
			for obj in LoggerConfig.objects.all()
		}
		cache.set(CACHE_KEY, configs, timeout=60)
	except ProgrammingError:
		# Table does not exist yet, ignore
		pass


@receiver(post_save, sender=LoggerConfig)
def update_logger_on_save(sender, instance, **kwargs):
	rebuild_cache()

	level = getattr(logging, instance.level.upper(), None)
	if level:
		logger = logging.getLogger(instance.name)

		if logger.level != level:
			logger.setLevel(level)

			logging.getLogger("django").warning(
				f"Admin updated dynamic log level: "
				f"{instance.name} -> {instance.level}"
			)


@receiver(post_delete, sender=LoggerConfig)
def update_logger_on_delete(sender, **kwargs):
	rebuild_cache()
