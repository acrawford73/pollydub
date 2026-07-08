# /etc/gunicorn.d/gunicorn.py

"""gunicorn WSGI server configuration."""
from multiprocessing import cpu_count
from os import environ


def max_workers():
	"""Scale workers with CPU count, capped to limit DB connections and memory."""
	return min(cpu_count() * 2 + 1, 9)


umask = 0o117
max_requests = 2000
max_requests_jitter = 200
worker_class = 'sync'
workers = max_workers()
preload_app = True
timeout = 120
graceful_timeout = 30
keepalive = 5

#accesslog = "/var/log/gunicorn/gunicorn.log"
errorlog = "/var/log/gunicorn/gunicorn.log"
loglevel = "info"


def post_worker_init(worker):
	"""Warm lazy Django imports before the first user request reaches a worker."""
	try:
		from django.template.loader import get_template
		from django.urls import get_resolver

		list(get_resolver().url_patterns)
		get_template('home/home.html')
	except Exception:
		worker.log.exception("Failed to warm Django worker")
