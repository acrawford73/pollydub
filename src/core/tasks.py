import logging

from django.conf import settings
from django.db import transaction
from celery import shared_task, chain, group, Task

logger = logging.getLogger(__name__)


#autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 30}
@shared_task(bind=True, name='clear_sessions', queue='sessions')
def clear_sessions(self):
	"""Clear expired sessions"""
	logger.debug("Starting task: task=clear_sessions")
	try:
		from importlib import import_module
		engine = import_module(settings.SESSION_ENGINE)
		engine.SessionStore.clear_expired()
		logger.info("Successfully cleared expired sessions: task=clear_sessions")
		return True
	except BaseException as e:
		logger.exception(f"Error clearing expired sessions: task=clear_sessions, error='{e}'")
		return False
