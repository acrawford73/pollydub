# Celery Installation and Configuration

## Installation

Celery is installed with Pip packages included in the `requirements.txt` file.

To install directly:

```bash
pip install celery django-celery-beat django_celery_results flower
```

## Configuration

Create the log folder for Celery, and set ownership as the same `django` user.

```bash
sudo mkdir -p /var/log/celery
sudo chown -R ubuntu:ubuntu /var/log/celery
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
             ├─415990 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/ubuntu/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             ├─416019 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/ubuntu/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             ├─416020 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/ubuntu/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             ├─416021 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/ubuntu/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events
             └─416022 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub worker -c 1 --loglevel=INFO --logfile=/var/log/celery/%n%I.log --pidfile=/home/ubuntu/pollydub/pids/%n%I.pid --time-limit=1800 --concurrency=4 --events

May 03 22:22:30 pollydubdev celery[415990]:   . core.tasks.cleanup_task_results
May 03 22:22:30 pollydubdev celery[415990]:   . core.tasks.clear_sessions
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
             └─416082 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub beat --loglevel=INFO --logfile=/var/log/celery/celerybeat.log --pidfile=/home/ubuntu/pollydub/pids/beat.pid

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
             └─416149 /home/ubuntu/pollydub/bin/python /home/ubuntu/pollydub/bin/celery -A pollydub --broker=redis://127.0.0.1:6379/0 --result-backend=reedis://127.0.0.1:6379/1 flower --pidfile=/home/ubuntu/pollydub/pids/flower_%n.pid --loglevel=INFO --logfile=/var/log/celery/flower_%n%I.log --address=127.0.0.1 --port=5555

May 03 22:24:51 pollydubdev systemd[1]: Started Flower Celery Monitoring.
```

If flower is running, enable the service.

```bash
sudo systemctl enable flower
```

Connect to the server through an SSH tunnel. Open a browser and navigate to localhost:5555 to verify the flower service UI is running.