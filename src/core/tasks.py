import logging

from django.conf import settings
from django.db import transaction
from celery import shared_task, chain, group, Task

logger = logging.getLogger('core')


class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def clear_sessions(self):
	"""Clear expired sessions"""
	logger.info("Starting core task: task=clear_sessions")
	try:
		from importlib import import_module
		engine = import_module(settings.SESSION_ENGINE)
		engine.SessionStore.clear_expired()
		logger.info("Successfully cleared expired sessions: task=clear_sessions")
		return True
	except BaseException as e:
		logger.exception(f"Error clearing expired sessions: task=clear_sessions, error='{e}'")
		return False


@shared_task(bind=True, base=BaseTaskWithRetry)
def cleanup_task_results(self):
	"""Clean up task results older than configurable days (30 days default)"""
	logger.info("Starting core task: task=cleanup_task_results")
	try:
		from django.core import management
		management.call_command('cleanup_task_results', days=15)
		logger.info("Successfully cleaned up task results: task=cleanup_task_results")
		return True
	except BaseException as e:
		logger.exception(f"Error cleaning up task results: task=cleanup_task_results, error='{e}'")
		return False


@shared_task(bind=True, base=BaseTaskWithRetry)
def revoke_expired_api_keys(self):
	"""Revoke API access for users whose API key expiry date has passed."""
	logger.info("Starting core task: task=revoke_expired_api_keys")
	try:
		from django.core import management
		management.call_command('revoke_expired_api_keys')
		logger.info("Successfully revoked expired API keys: task=revoke_expired_api_keys")
		return True
	except BaseException as e:
		logger.exception(f"Error revoking expired API keys: task=revoke_expired_api_keys, error='{e}'")
		return False
