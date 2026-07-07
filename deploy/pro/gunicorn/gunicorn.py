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
workers = int(environ.get('GUNICORN_WORKERS', max_workers()))
timeout = 120
graceful_timeout = 30
keepalive = 5

#accesslog = "/var/log/gunicorn/gunicorn.log"
errorlog = "/var/log/gunicorn/gunicorn.log"
loglevel = "info"
