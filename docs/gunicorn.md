# Gunicorn WSGI Server for Django

## Installation and Configuration

### Installation

Gunicorn is installed as a Pip package, included in the `requirements.txt` file.

```bash
pip install gunicorn
```

### Configuration

Copy the WSGI server configuration to Gunicorn config folder.

```bash
sudo cp ~/pollydub/pro/gunicorn/gunicorn.py /etc/gunicorn.d/
```

Copy the logrotate configuration for `gunicorn.log`.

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

The expected status output:

```bash

```

NOTE: May need to install gevent Pip package on system.

```bash
pip install gevent
```