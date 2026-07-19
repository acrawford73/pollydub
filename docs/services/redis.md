# Redis Server

Redis is used as the site cache and message broker for Celery.

## Installation

Install the Redis package for Ubuntu / Debian.

```bash
sudo apt install redis-server
```

A `redis.service` file will be created for Systemd. 

**NOTE:** Notice the Redis version that was installed. It may install Redis version 7 or 8. The Pip packages `redis` and `django-redis` must be the same major version.

After installation, a kernel parameter must be added to `/etc/sysctl.conf`. (Recommended by Redis)

```ini
vm.overcommit_memory = 1
```

Make it active with this shell command:

```bash
sysctl -p
```

Set the appropriate values for `TimeoutStartSec` and `TimeoutStopSec` in the Systemd service file located at `/etc/systemd/system/redis.service`.

```ini
TimeoutStartSec=30
TimeoutStopSec=30
```

Reload and restart the Redis service.

```bash
sudo systemctl daemon-reload
sudo systemctl restart redis-server
```

## Verify Service

Verify that the Redis service is running.

```bash
sudo systemctl status redis-server
```

The output should appear as follows:

```bash
● redis-server.service - Advanced key-value store
     Loaded: loaded (/lib/systemd/system/redis-server.service; enabled; vendor preset: enabled)
     Active: active (running) since Fri 2026-06-12 20:38:41 UTC; 2 days ago
       Docs: http://redis.io/documentation,
             man:redis-server(1)
   Main PID: 905 (redis-server)
     Status: "Ready to accept connections"
      Tasks: 5 (limit: 19043)
     Memory: 5.1M
        CPU: 3min 51.203s
     CGroup: /system.slice/redis-server.service
             └─905 "/usr/bin/redis-server 127.0.0.1:6379" "" "" "" "" ""

Jun 12 20:38:41 pollydubdev systemd[1]: Starting Advanced key-value store...
Jun 12 20:38:41 pollydubdev systemd[1]: Started Advanced key-value store.
```

## Django Configuration

In the `~/pollydub/.env` file, configure the proper Redis databases and hosts. Redis may be run on a single host or as a cluster.

Single host:

```ini
REDIS_CLUSTER=False
REDIS_HOST1=127.0.0.1
```

Cluster:

Note: Redis might require a single host configured for `REDIS_DEFAULT` and `REDIS_CELERY_RESULT_BACKEND` parameters. Check Redis documentation for the correct configuration for these parameters.

```ini
REDIS_CLUSTER=True
REDIS_HOST1={ip/domain}
REDIS_HOST2={ip/domain}
REDIS_HOST3={ip/domain}
```

The Redis cache configurations are already prepared in the project `settings.py` file.

```python
REDIS_CLUSTER = config('REDIS_CLUSTER', default=False, cast=bool)
if REDIS_CLUSTER == True:
	REDIS_HOST1 = config('REDIS_HOST1')
	REDIS_HOST2 = config('REDIS_HOST2')
	REDIS_HOST3 = config('REDIS_HOST3')
	REDIS_DEFAULT = f'[redis://{REDIS_HOST1}:6379/0, redis://{REDIS_HOST2}:6379/0, redis://{REDIS_HOST3}:6379/0]'
	REDIS_CELERY_BROKER = REDIS_DEFAULT
	REDIS_CELERY_RESULT_BACKEND = f'[redis://{REDIS_HOST1}:6379/1, redis://{REDIS_HOST2}:6379/1, redis://{REDIS_HOST3}:6379/1]'
	REDIS_CELERY = f'[redis://{REDIS_HOST1}:6379/2, redis://{REDIS_HOST2}:6379/2, redis://{REDIS_HOST3}:6379/2]'
	REDIS_CELERY_LONG = f'[redis://{REDIS_HOST1}:6379/3, redis://{REDIS_HOST2}:6379/3, redis://{REDIS_HOST3}:6379/3]'
	REDIS_SESSION = f'[redis://{REDIS_HOST1}:6379/4, redis://{REDIS_HOST2}:6379/4, redis://{REDIS_HOST3}:6379/4]'
	REDIS_UPLOADS = f'[redis://{REDIS_HOST1}:6379/5, redis://{REDIS_HOST2}:6379/5, redis://{REDIS_HOST3}:6379/5]'
	REDIS_DOWNLOADS = f'[redis://{REDIS_HOST1}:6379/6, redis://{REDIS_HOST2}:6379/6, redis://{REDIS_HOST3}:6379/6]'
else:
	REDIS_HOST1 = config('REDIS_HOST1')
	REDIS_DEFAULT = f'redis://{REDIS_HOST1}:6379/0'
	REDIS_CELERY_BROKER = REDIS_DEFAULT
	REDIS_CELERY_RESULT_BACKEND = f'redis://{REDIS_HOST1}:6379/0'
	REDIS_CELERY = f'redis://{REDIS_HOST1}:6379/2'
	REDIS_CELERY_LONG = f'redis://{REDIS_HOST1}:6379/3'
	REDIS_SESSION = f'redis://{REDIS_HOST1}:6379/4'
	REDIS_UPLOADS = f'redis://{REDIS_HOST1}:6379/5'
	REDIS_DOWNLOADS = f'redis://{REDIS_HOST1}:6379/6'
```