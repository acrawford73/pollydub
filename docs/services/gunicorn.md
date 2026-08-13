# Gunicorn WSGI Server for Django

Gunicorn a.k.a. 'Green Unicorn' is a Python WSGI HTTP Server for UNIX.

[Gunicorn](https://gunicorn.org/)

This article helped solve Gunicorn & Nginx performance issue.

[I Fixed My Slow Nginx + Gunicorn Setup - Here’s How It Became 3X Faster](https://blog.devops.dev/i-fixed-my-slow-nginx-gunicorn-setup-heres-how-it-became-3x-faster-1c324eb9bbb5)

Gunicorn listens on a Unix socket at `/run/pollydub/gunicorn.sock`. Nginx proxies Django requests to that socket with:

```text
proxy_pass http://unix:/run/pollydub/gunicorn.sock;
```

See [Nginx](nginx.md) for the full site configuration.

## Installation

Gunicorn is installed as a Pip package, already included in the `requirements.txt` file.

```bash
pip install gunicorn
```

## Configuration

Copy the WSGI server configuration to the Gunicorn config folder.

```bash
sudo mkdir /etc/gunicorn.d/
sudo cp ~/pollydub/deploy/pro/gunicorn/gunicorn.py /etc/gunicorn.d/
```

Copy the logrotate configuration for Gunicorn.

```bash
sudo cp ~/pollydub/deploy/pro/logrotate/gunicorn.txt /etc/logrotate.d/gunicorn
```

Create the runtime directory manually.

```bash
sudo mkdir -p /run/pollydub
sudo chown django:www-data /run/pollydub
sudo chmod 755 /run/pollydub
```

Create the Gunicorn log folder.

```bash
sudo mkdir -p /var/log/gunicorn
cd /var/log
sudo chown -R django:www-data gunicorn
```

Copy the systemd unit file and enable the service. Make sure the Linux user, group, and paths match the user running Django.

```bash
sudo cp ~/pollydub/deploy/pro/gunicorn/pollydub.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable pollydub
sudo systemctl start pollydub
sudo systemctl status pollydub
```

The service file binds Gunicorn to `unix:/run/pollydub/gunicorn.sock`. Systemd creates `/run/pollydub` automatically via `RuntimeDirectory=pollydub`.

Verify Nginx can connect to the socket.

```bash
sudo -u www-data test -S /run/pollydub/gunicorn.sock && echo OK
```

The expected status output:

```bash
● pollydub.service - PollyDub-Gunicorn
     Loaded: loaded (/etc/systemd/system/pollydub.service; enabled; preset: enabled)
     Active: active (running) since Sun 2026-07-05 23:24:42 EDT; 6min ago
   Main PID: 2183 (gunicorn)
      Tasks: 138 (limit: 19125)
     Memory: 2.1G
        CPU: 44.586s
     CGroup: /system.slice/pollydub.service
             ├─2183 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/run/pollydub/gunicorn.sock --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             ├─2184 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/run/pollydub/gunicorn.sock --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             ├─2185 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/run/pollydub/gunicorn.sock --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             ├─2186 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/run/pollydub/gunicorn.sock --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             └─2187 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/run/pollydub/gunicorn.sock --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application

Jul 05 23:24:42 pollydub.com systemd[1]: Started pollydub.service - PollyDub-Gunicorn.
```

The `/var/log/gunicorn/gunicorn.log` should appear similar to this:

```bash
[2026-07-05 23:24:42 -0400] [2183] [INFO] Starting gunicorn 26.0.0
[2026-07-05 23:24:42 -0400] [2183] [INFO] Listening at: unix:/run/pollydub/gunicorn.sock (2183)
[2026-07-05 23:24:42 -0400] [2183] [INFO] Using worker: sync
[2026-07-05 23:24:42 -0400] [2184] [INFO] Booting worker with pid: 2184
[2026-07-05 23:24:42 -0400] [2185] [INFO] Booting worker with pid: 2185
[2026-07-05 23:24:42 -0400] [2186] [INFO] Booting worker with pid: 2186
[2026-07-05 23:24:42 -0400] [2187] [INFO] Booting worker with pid: 2187
```

Notice the number of "Booting worker with pid" logs will match the number of workers configured in `/etc/gunicorn.d/gunicorn.py`.
