import logging

from django.conf import settings
from django.db import transaction
from celery import shared_task, chain, group, Task

logger = logging.getLogger('custom_auth')


class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def revoke_expired_api_keys(self):
	"""Revoke API access for users whose API key expiry date has passed."""
	logger.info("Starting custom_auth task: task=revoke_expired_api_keys")
	try:
		from django.core import management
		management.call_command('revoke_expired_api_keys')
		logger.info("Completed expired API key revocation: task=revoke_expired_api_keys")
		return True
	except BaseException as e:
		logger.exception(f"Error revoking expired API keys: task=revoke_expired_api_keys, error='{e}'")
		return False
