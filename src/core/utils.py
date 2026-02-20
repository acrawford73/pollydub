import logging
from django.core.cache import cache
from django.utils import timezone
from django.db.utils import ProgrammingError
from .models import LoggerConfig

## Features:
# Database remains source of truth.
# Cache holds full config.
# Version increments notify all processes.
# Web workers update on next request.
# Celery workers update on next task.
# No per process hacks.
# No inconsistent logger states.

## Final Production Behavior
# Admin changes level
# Signal rebuilds cache
# Version increments
# Next request or task
# Version mismatch
# Loggers update everywhere
# No restart services
# No duplication
# No inconsistent workers


CACHE_KEY = "dynamic_logger_levels"
CACHE_KEY_VERSION = "dynamic_logger_version"

_last_seen_version = None


def rebuild_cache_from_db():
	"""
	Rebuild logger config cache from database.
	Database is source of truth.
	"""
	try:
		configs = {}

		for obj in LoggerConfig.objects.all():
			configs[obj.name] = obj.level

		cache.set(CACHE_KEY, configs, timeout=None)

		# Initialize version if not set
		if cache.get(CACHE_KEY_VERSION) is None:
			cache.set(CACHE_KEY_VERSION, 1, timeout=None)

		return configs

	except ProgrammingError:
		# Table not ready during migrations
		return {}

	except Exception:
		# Redis or DB unavailable
		return {}


def apply_cached_log_levels():
	"""
	Apply dynamic log levels using version-based invalidation.
	Only refresh when version changes.
	"""
	global _last_seen_version

	try:
		current_version = cache.get(CACHE_KEY_VERSION)
	except Exception:
		# Redis unavailable
		return

	# If version not initialized yet
	if current_version is None:
		configs = rebuild_cache_from_db()
		_last_seen_version = cache.get(CACHE_KEY_VERSION)
	elif current_version == _last_seen_version:
		# Nothing changed
		return
	else:
		try:
			configs = cache.get(CACHE_KEY) or {}
		except Exception:
			return

		_last_seen_version = current_version

	if not configs:
		return

	for name, level_name in configs.items():
		level = getattr(logging, level_name.upper(), None)
		if not level:
			continue

		logger = logging.getLogger(name)

		if logger.level != level:
			logger.setLevel(level)

			logging.getLogger("core").info(
				f"Dynamic log level updated: {name} -> {level_name}"
			)