import os
import logging

from celery import shared_task, chain, group, Task
from django.conf import settings
from django.db import transaction
from django.core.cache import caches
from django.utils import timezone

from.models import ChunkedUpload


logger = logging.getLogger('uploads')


@shared_task(bind=True, name='cleanup_incomplete_uploads_task', autoretry_for=(Exception,), retry_kwargs={"max_retries": 1, "countdown": 10})
def cleanup_incomplete_uploads_task(self):
	"""Cleanup incomplete uploads older than 12 hours"""
	logger.debug("Starting task: cleanup_incomplete_uploads_task")
	try:
		from django.core import management
		management.call_command('cleanup_incomplete_uploads', hours=12)
		logger.info("Successfully completed task: task=cleanup_incomplete_uploads_task")
	except Exception as e:
		logger.exception(f"Error running task: task=cleanup_incomplete_uploads_task, error='{e}'")
		raise


# File uploads should be a task

