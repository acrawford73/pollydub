# /etc/gunicorn.d/gunicorn.py

"""gunicorn WSGI server configuration."""
from multiprocessing import cpu_count
from os import environ

def max_workers():
	return cpu_count() * 2 + 1

umask = 0o117
max_requests = 2000
worker_class = 'gevent'
workers = 4  # max_workers()

accesslog = "/var/log/gunicorn/gunicorn.log"
errorlog = "/var/log/gunicorn/gunicorn.log"
loglevel = "info"