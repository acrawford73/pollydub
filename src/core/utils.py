import logging
from django.core.cache import cache
from django.utils import timezone
from django.db.utils import ProgrammingError
from core.models import LoggerConfig


CACHE_KEY = "dynamic_logger_levels"
CACHE_KEY_APPLIED = "dynamic_logger_levels_applied"


def rebuild_cache_from_db():
	try:
		configs = {}
		now = timezone.now()

		for obj in LoggerConfig.objects.all():
			configs[obj.name] = obj.level

		cache.set(CACHE_KEY, configs, timeout=60)
		return configs

	except Exception:
		# Redis or DB not available
		return {}


def apply_cached_log_levels():
	try:
		configs = cache.get(CACHE_KEY)
	except Exception:
		# Redis unavailable
		return

	if not configs:
		configs = rebuild_cache_from_db()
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


