# Celery Installation and Configuration

Celery is the background task processor for Django.

Celery is a simple, flexible, and reliable distributed system to process vast amounts of messages, while providing operations with the tools required to maintain such a system. It’s a task queue with focus on real-time processing, while also supporting task scheduling.

[Celery website](https://docs.celeryq.dev/en/stable/index.html)

[Using Celery with Django](https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html)

[Flower](https://flower.readthedocs.io/en/latest/)

## Installation

Celery is installed with Pip packages included in the `requirements.txt` file.

To install directly:

```bash
pip -m install celery django-celery-beat django_celery_results flower
```

## Configuration

Create the log folder for Celery, and set ownership as the same `django` user.

```bash
sudo mkdir -p /var/log/celery
sudo chown -R django:django /var/log/celery
```

From the `deploy/pro/celery` folder, copy the following Celery files for systemd.

```bash
sudo cp ~/pollydub/deploy/pro/celery/celery.service /etc/systemd/system/
sudo cp ~/pollydub/deploy/pro/celery/celerybeat.service /etc/systemd/system/
sudo cp ~/pollydub/deploy/pro/celery/flower.service /etc/systemd/system/
```

From the `deploy/pro/celery` folder, copy the Celery defaults file.

```bash
sudo cp ~/pollydub/deploy/pro/celery/celery.txt /etc/default/celery
```

Reload the new Celery service files for systemd.

```bash
sudo systemctl daemon-reload
```

Start each Celery related service and check if running successfully. They should be `loaded` and `active (running)`.

### Celery

```bash
sudo systemctl start celery
sudo systemctl status celery
```

The expected status output:

```bash
● celery.service - Celery Worker Service
     Loaded: loaded (/etc/systemd/system/celery.service; enabled; vendor preset: enabled)
     Active: active (running) since Sun 2026-05-03 22:22:24 UTC; 59s ago
   Main PID: 415990 (celery)
      Tasks: 5 (limit: 19043)
     Memory: 816.7M
        CPU: 9.337s
     CGroup: /system.slice/celery.service
             ├─415990 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/django/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             ├─416019 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/django/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             ├─416020 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/django/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             ├─416021 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/django/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             └─416022 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/django/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events

May 03 22:22:30 pollydubdev celery[415990]:   . core.tasks.cleanup_task_results
May 03 22:22:30 pollydubdev celery[415990]:   . core.tasks.clear_sessions
May 03 22:22:30 pollydubdev celery[415990]:   . custom_auth.tasks.revoke_expired_api_keys
May 03 22:22:30 pollydubdev celery[415990]:   . downloads.tasks.download_task_ytdlp
May 03 22:22:30 pollydubdev celery[415990]:   . encodes.tasks.calculate_checksum_task
May 03 22:22:30 pollydubdev celery[415990]:   . encodes.tasks.encode_caption_task
May 03 22:22:30 pollydubdev celery[415990]:   . files.tasks.calculate_checksum_task
May 03 22:22:30 pollydubdev celery[415990]:   . files.tasks.extract_audio_task
May 03 22:22:30 pollydubdev celery[415990]:   . transcriptions.tasks.transcribe_captions_task
May 03 22:22:30 pollydubdev celery[415990]:   . translations.tasks.translate_captions_task_foreign
May 03 22:22:30 pollydubdev celery[415990]:   . translations.tasks.translate_captions_task
```

If celery is running, enable the service.

```bash
sudo systemctl enable celery
```

### Celery Beat

```bash
sudo systemctl start celerybeat
sudo systemctl status celerybeat
```

The expected status output:

```bash
● celerybeat.service - Celery Beat Service
     Loaded: loaded (/etc/systemd/system/celerybeat.service; enabled; vendor preset: enabled)
     Active: active (running) since Sun 2026-05-03 22:24:15 UTC; 5s ago
   Main PID: 416082 (celery)
      Tasks: 16 (limit: 19043)
     Memory: 388.8M
        CPU: 7.181s
     CGroup: /system.slice/celerybeat.service
             └─416082 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub beat --loglevel=INFO --logfile=/var/log/celery/celerybeat.log --pidfile=/home/django/pollydub/pids/beat.pid

May 03 22:24:15 pollydubdev systemd[1]: Started Celery Beat Service.
```

If celerybeat is running, enable the service.

```bash
sudo systemctl enable celerybeat
```

### Flower (Monitoring)

```bash
sudo systemctl start flower
sudo systemctl status flower
```

The expected status output:

```bash
● flower.service - Flower Celery Monitoring
     Loaded: loaded (/etc/systemd/system/flower.service; enabled; vendor preset: enabled)
     Active: active (running) since Sun 2026-05-03 22:24:51 UTC; 6s ago
   Main PID: 416149 (celery)
      Tasks: 25 (limit: 19043)
     Memory: 424.5M
        CPU: 7.813s
     CGroup: /system.slice/flower.service
             └─416149 /home/django/pollydub/bin/python /home/django/pollydub/bin/celery -A pollydub --broker=redis://127.0.0.1:6379/0 --result-backend=reedis://127.0.0.1:6379/1 flower --pidfile=/home/django/pollydub/pids/flower_%n.pid --loglevel=INFO --logfile=/var/log/celery/flower_%n%I.log --address=127.0.0.1 --port=5555

May 03 22:24:51 pollydubdev systemd[1]: Started Flower Celery Monitoring.
```

If flower is running, enable the service.

```bash
sudo systemctl enable flower
```

Connect to the server through an SSH tunnel. Open a browser and navigate to localhost:5555 to verify the Flower UI is available.

#### Flower UI 

Workers

[![Celery Workers](../img/celery_workers.jpg)](../img/celery_workers.jpg)

Tasks

[![Celery Tasks](../img/celery_tasks.jpg)](../img/celery_tasks.jpg)

## Optimization

Celery provides many flexible configurations for a scalable environment.

Depending on the architecture scale, there can be multiple Celery hosts with multiple task workers, each with CPU core usage limits.

More research needs to be done to optimize Celery's task worker configurations for optimal performance.

### Celery Queue

The Celery section in `~/pollydub/.env` will remain as-is except these parameters:

- CELERY_WORKER_CONCURRENCY
- CELERY_WORKER_AUTOSCALE_MIN
- CELERY_WORKER_AUTOSCALE_MAX

These parameters are defined based on the system architecture for the Celery workers per host node.

Currently a fixed number of concurrent workers are set for the project. The autoscaling feature will be looked at for future production configurations.

### Worker Queues

Celery can be configured to use specific queues per worker.

Ideally, one worker uses a short queue, while another uses a long queue. Short queues are for tasks that complete quickly using minimal compute resources. Long queues can take a long time to complete, and are reserved for transcriptions, dubbing audio, and FFmpeg video encoding.

| Worker service | `-Q` | Host type |
|---|---|---|
| `celery-fast` | `default,sessions,downloads,uploads,celery_tasks` | lighter VM |
| `celery-long` | `celery_tasks_long` | CPU-heavy VM |

When one worker handles all queues on a single host, the `celery.service` ExecStart command would appear similar to this:

```ini
ExecStart=/home/django/pollydub/bin/celery -A pollydub worker -c 1 \
	-Q default,sessions,downloads,uploads,celery_tasks,celery_tasks_long \
```

When using separate **short** and **long** queues, separate the service files into `celery-short.service` and `celery-long.service`. The ExecStart commands respectively:

```ini
ExecStart=/home/django/pollydub/bin/celery -A pollydub worker -c 1 -n short@%h \
	-Q default,sessions,downloads,uploads,celery_tasks \
	--loglevel=${CELERYD_LOG_LEVEL} \
	--logfile="/var/log/celery/celery-short%n%I.log" \
	--pidfile="/home/django/pollydub/pids/long%n%I.pid" \
	--time-limit=600 --concurrency=4 --events
```

```ini
ExecStart=/home/django/pollydub/bin/celery -A pollydub worker -c 1 -n long@%h \
	-Q celery_tasks_long \
	--loglevel=${CELERYD_LOG_LEVEL} \
	--logfile="/var/log/celery/celery-long%n%I.log" \
	--pidfile="/home/django/pollydub/pids/long%n%I.pid" \
	--time-limit=3600 --concurrency=2 --events
```

## Periodic maintenance tasks

Celery Beat runs the following scheduled tasks (defined in `CELERY_BEAT_SCHEDULE` in `settings.py`):

| Task | Schedule | Description |
|---|---|---|
| `core.tasks.clear_sessions` | Sunday 1:01 AM | Clear expired login sessions |
| `core.tasks.cleanup_task_results` | Monday 2:01 AM | Purge `django_celery_results` entries older than 15 days |
| `dubs.tasks.cleanup_dub_temp_files_task` | Monday 3:01 AM | Remove dub temp files older than `TEMP_CLEANUP_HOURS` |
| `encodes.tasks.cleanup_encode_temp_files_task` | Monday 4:01 AM | Remove encode temp files older than `TEMP_CLEANUP_HOURS` |
| `custom_auth.tasks.revoke_expired_api_keys` | Daily 12:00 AM | Clear expired API keys from user accounts |

The revoke task can also be run manually:

```bash
python manage.py revoke_expired_api_keys --dry-run
python manage.py revoke_expired_api_keys
```

## Development Note

Any time there are code changes in an apps' `task.py` file, the Celery service MUST be restarted.

Any changes to Celery's periodic tasks, the Celery Beat service MUST be restarted.