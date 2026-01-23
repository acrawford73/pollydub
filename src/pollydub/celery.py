from __future__ import absolute_import
import os
from celery import Celery
from django.conf import settings
from celery.schedules import crontab
from celery.signals import worker_process_init


os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pollydub.settings')
app = Celery('pollydub')

app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

visibility_timeout = 60 * 60 * 24  # 1 day

app.conf.broker_transport_options = {'visibility_timeout': visibility_timeout}

# Result backend transport options only apply to Redis result backend
# Since we're using django-db, these are not needed but kept for reference
# if switching back to Redis result backend
# app.conf.result_backend_transport_options = {
# 	'global_prefix': 'celery_redis_', 
# 	'visibility_timeout': visibility_timeout, 
# 	'retry_policy': {
# 		'timeout': 10, 
# 		'max_retries': 5,
# 		'interval_start': 2.0,
# 		'interval_step': 2.0,
# 		'interval_max': 10.0
# 	}
# }
app.conf.visibility_timeout = visibility_timeout
# http://docs.celeryproject.org/en/latest/getting-started/brokers/redis.html#redis-caveats

# setting this to settings.py file only is not respected. Setting here too
app.conf.task_always_eager = settings.CELERY_TASK_ALWAYS_EAGER

app.conf.worker_prefetch_multiplier = settings.CELERY_WORKER_PREFETCH_MULTIPLIER


# Persist Whisper model in memory

from transcriptions.utils.whisper_local import get_whisper_model

@worker_process_init.connect
def preload_whisper_model(**kwargs):
	get_whisper_model(
		settings.WHISPER_MODEL,
		settings.WHISPER_DEVICE,
		settings.WHISPER_COMPUTE_TYPE,
	)
