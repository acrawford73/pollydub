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


def post_fork(server, worker):
	"""Drop inherited DB/Redis connections opened in the master before fork."""
	try:
		from django.db import connections
		from django.core.cache import caches

		connections.close_all()
		caches.close_all()
	except Exception:
		worker.log.exception("Failed to reset worker connections after fork")


def post_worker_init(worker):
	"""Warm lazy Django imports and connections before the first user request."""
	try:
		from django.db import connection
		from django.core.cache import caches
		from django.template.loader import get_template
		from django.urls import get_resolver

		connection.ensure_connection()
		for cache_alias in caches:
			caches[cache_alias].get('__gunicorn_warm__')
		list(get_resolver().url_patterns)
		get_template('home/home.html')
	except Exception:
		worker.log.exception("Failed to warm Django worker")
