from __future__ import absolute_import
import os
from celery import Celery
from django.conf import settings
from celery.schedules import crontab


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


# For logging in Celery workers
from celery.signals import worker_ready, task_prerun

@worker_ready.connect
def setup_dynamic_logging(**kwargs):
	from core.utils import apply_cached_log_levels
	apply_cached_log_levels()

@task_prerun.connect
def refresh_log_levels_before_task(*args, **kwargs):
	from core.utils import apply_cached_log_levels
	apply_cached_log_levels()
