import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from .models import LoggerConfig

CACHE_KEY = 'dynamic_logger_levels'


def rebuild_cache():
	configs = {
		obj.name: obj.level
		for obj in LoggerConfig.objects.all()
	}
	cache.set(CACHE_KEY, configs, timeout=None)


@receiver(post_save, sender=LoggerConfig)
def update_logger_on_save(sender, instance, **kwargs):
	rebuild_cache()

	level = getattr(logging, instance.level.upper(), None)
	if level:
		logging.getLogger(instance.name).setLevel(level)


@receiver(post_delete, sender=LoggerConfig)
def update_logger_on_delete(sender, **kwargs):
	rebuild_cache()
