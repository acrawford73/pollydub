import logging
from django.core.cache import cache

CACHE_KEY = "dynamic_logger_levels"
CACHE_KEY_APPLIED = "dynamic_logger_levels_applied"


def apply_cached_log_levels():
	configs = cache.get(CACHE_KEY)
	if not configs:
		return

	applied = cache.get(CACHE_KEY_APPLIED, {})

	for name, level_name in configs.items():
		level = getattr(logging, level_name.upper(), None)
		if not level:
			continue

		logger = logging.getLogger(name)

		# Only update if level actually changed
		if logger.level != level:
			logger.setLevel(level)
			applied[name] = level_name

			logging.getLogger("django").info(
				f"Dynamic log level changed: {name} → {level_name}"
			)

	cache.set(CACHE_KEY_APPLIED, applied, timeout=60)