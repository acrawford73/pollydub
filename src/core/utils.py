import logging
from django.core.cache import cache

CACHE_KEY = 'dynamic_logger_levels'


def apply_cached_log_levels():
	configs = cache.get(CACHE_KEY)

	if not configs:
		return

	for name, level_name in configs.items():
		level = getattr(logging, level_name.upper(), None)
		if level:
			logging.getLogger(name).setLevel(level)
