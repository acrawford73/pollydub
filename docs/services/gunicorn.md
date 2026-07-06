# Gunicorn WSGI Server for Django

[Gunicorn](https://gunicorn.org/)

## Installation

Gunicorn is installed as a Pip package, already included in the `requirements.txt` file.

```bash
pip -m install gunicorn
```

## Configuration

Copy the WSGI server configuration to the Gunicorn config folder.

```bash
sudo cp ~/pollydub/pro/gunicorn/gunicorn.py /etc/gunicorn.d/
```

Copy the logrotate configuration for Gunicorn.

```bash
cp ~/pollydub/pro/gunicorn/logrotate.txt /etc/logrotate.d/gunicorn
```

Copy the `gunicorn.service` file to systemd and enable. Make sure the correct Linux user, group, and path are configured for the same user running Django.

```bash
sudo cp ~/pollydub/pro/gunicorn/gunicorn.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start gunicorn
sudo systemctl status gunicorn
```

Create a directory for the Gunicorn socket.

```bash
sudo mkdir -p /var/run/pollydub
sudo chown django:www-data /var/run/pollydub
sudo chmod 755 /var/run/pollydub
```

Verify Nginx can connect.

```bash
sudo -u www-data test -S /var/pollydub/gunicorn.sock && echo OK
OK
```

The expected status output:

```bash
● pollydub.service - PollyDub-Gunicorn
     Loaded: loaded (/etc/systemd/system/pollydub.service; disabled; preset: enabled)
     Active: active (running) since Sun 2026-07-05 23:24:42 EDT; 6min ago
   Main PID: 2183 (gunicorn)
      Tasks: 138 (limit: 19125)
     Memory: 2.1G
        CPU: 44.586s
     CGroup: /system.slice/pollydub.service
             ├─2183 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/home/django/gunicorn.socket --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             ├─2184 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/home/django/gunicorn.socket --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             ├─2185 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/home/django/gunicorn.socket --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             ├─2186 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/home/django/gunicorn.socket --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application
             └─2187 /home/django/pollydub/bin/python /home/django/pollydub/bin/gunicorn --name=pollydub --bind unix:/home/django/gunicorn.socket --config /etc/gunicorn.d/gunicorn.py --capture-output pollydub.wsgi:application

Jul 05 23:24:42 pollydub.site systemd[1]: Started pollydub.service - PollyDub-Gunicorn.
```

The `/var/log/gunicorn/gunicorn.log` should appear similar to this:

```bash
[2026-07-05 23:24:42 -0400] [2183] [INFO] Starting gunicorn 26.0.0
[2026-07-05 23:24:42 -0400] [2183] [INFO] Listening at: unix:/home/django/gunicorn.socket (2183)
[2026-07-05 23:24:42 -0400] [2183] [INFO] Using worker: gevent
[2026-07-05 23:24:42 -0400] [2184] [INFO] Booting worker with pid: 2184
[2026-07-05 23:24:42 -0400] [2185] [INFO] Booting worker with pid: 2185
[2026-07-05 23:24:42 -0400] [2186] [INFO] Booting worker with pid: 2186
[2026-07-05 23:24:42 -0400] [2187] [INFO] Booting worker with pid: 2187
[2026-07-05 23:24:43 -0400] [2183] [INFO] Control socket listening at /home/django/.gunicorn/gunicorn.ctl
```

Notice the number of "Booting worker with pid" logs will match the number of workers configured in `/etc/gunicorn.d/gunicorn.py`.