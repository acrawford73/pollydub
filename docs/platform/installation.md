# Installation Guide

This document describes the installation steps to deploy the PollyDub platform. The guide is based on Digital Ocean's Marketplace Django pre-installed image {insert version}. The image uses Django v5.0, but we'll upgrade to the latest 5.2.x version. It includes Nginx, PostgreSQL, Certbot, and Gunicorn.

This guide will use "pollydub.com" as the example domain.

## Summary

1. Install and Update System Packages.
2. Configure SSH.
3. Set system passwords.
4. Install and update system packages.
5. Prepare new PostgreSQL database.
6. Deploy new Django project source.
7. Install Pip packages.
8. Prepare new Django project with database.
9. Setup Celery and Gunicorn
10. Complete Server Configuration Guide.


## Update System Packages

```bash
sudo apt-get update
sudo apt-get upgrade
```

## Install Python 3.11 and set to default

```bash
sudo add-apt-repository ppa:deadsnakes/ppa -y && sudo apt update
sudo apt install python3.11 -y
sudo apt install python3.11-full -y
sudo apt install python3-pip python3-virtualenv -y
sudo update-alternatives --install /usr/bin/python python /usr/bin/python3.10 1
sudo update-alternatives --install /usr/bin/python python /usr/bin/python3.11 2
sudo update-alternatives --config python
```

If the command is successful, you will see the following output:

```bash
update-alternatives: using /usr/bin/python3.11 to provide /usr/bin/python (python) in manual mode
```

## Change server hostname to the domain

```bash
sudo hostnamectl set-hostname pollydub.com
```

Reboot.


## Configure SSH

1. Create SSH keys for the `django` user.

```bash
su - django
ssh-keygen -t rsa -b 4096
exit
```

2. As the `root` user, copy root's authorized keys to the `django` user.

```bash
cp .ssh/authorized_keys /home/django/.ssh/
chown -R django:django /home/django/.ssh/authorized_keys
```

3. Configure the SSHD service to only accept logins from the `django` user.

```bash
vi /etc/ssh/sshd_config
```

4. Allow logins for the `django` user.

```bash
AllowUsers django
```

5. Disable logins for the `root` user.

```bash
PermitRootLogin no
```

6. Save and exit.

```bash
:wq
```

7. Restart the SSHD service.

```bash
systemctl restart sshd
```

## Set system passwords

1. Set the password for the root user.

```bash
passwd
```

## Install system packages for project

**NOTE:** The remainder of the installation will be performed as the `django` user.

1. Disable unattended upgrades.

```bash
sudo dpkg-reconfigure unattended-upgrades
```

2. Install Redis caching service. 

```bash
sudo apt-get install redis-server
```

## PostgreSQL Database

```bash
sudo apt-get install postgresql
```

Set the password for the `postgres` user.

```bash
sudo passwd postgres
```

### Prepare new **PostgreSQL** database on the same droplet.

1. Switch to 'postgres' user.

```bash
su - postgres
```

2. Create database and assign user `pollydub` to it. Use database name that represents your project. These commands relate to PostgreSQL 14. If a newer version of PostgreSQL is used, additional privilege commands are required.

```bash
createdb pollydub
createuser -P pollydub
psql
GRANT ALL PRIVILEGES ON DATABASE pollydub TO pollydub;
ALTER ROLE pollydub SET client_encoding TO 'UTF8';
ALTER ROLE pollydub SET default_transaction_isolation TO 'read committed';
ALTER ROLE pollydub SET timezone TO 'UTC';
\q
exit
```

### Prepare Timezone (optional)

NOTE: Verify server timezone configurations first before setting timezone in database. For this install, the timezone will be kept as UTC.

1. In Django, `settings.py`:

```python
TIME_ZONE = 'UTC'
```

or as an example:

```python
TIME_ZONE = 'America/New_York'
```

2. For the server, get a list of timezones:

```bash
timedatectl list-timezones
```

3. Set the timezone:

```bash
sudo timedatectl set-timezone America/New_York
```

### Prepare new **PostgreSQL** managed database on Digital Ocean.

1. TBD

2. Ensure TLS certificates are used to secure database traffic.

## Deploy Django project source.

- At the `django` home directory, clone the project source from Github.

```bash
cd /home/django
git clone git@github.com:acrawford73/pollydub.git
```

### Configure Environment File

1. Copy the sample environment file to `.env`.

```bash
cp /home/django/pollydub/deploy/pro/env_example /home/django/pollydub/.env
chmod 640 /home/django/pollydub/.env
```

2. Adjust `.env` parameters.

- PRODUCTION = True
- Generate unique Django SECRET_KEYS by going to [https://djecrety.ir/](https://djecrety.ir/)
- Add Domain information.
- Add Database information.
- Add all relevant configurations.
- Modify the file according to this env_example. Do not remove any subdomain or period characters from the domain.

## Install Pip Packages

TODO: review how this is done for production like DigitalOcean.

The Python binary is at `/usr/bin/python3`, so Pip packages are installed right on the server, not in a virtual environment.

1. Create a symlink for `python`.

```bash
sudo ln -s /usr/bin/python3 /usr/bin/python
```

2. Install project Pip packages, as the `django` user.

```bash
cd /home/django/pollydub/

pip install -r requirements.txt
```

## Prepare Redis Configuration

The Redis cache configurations are already prepared in `settings.py`, for a single Redis instance. Redis cache configurations should point to a cluster of Redis hosts instead.

- For Redis local:

```python
CACHES = {
	'default': {
		'BACKEND': 'django_redis.cache.RedisCache',
		'LOCATION': REDIS_LOCATION,
		'KEY_PREFIX': 'default',
		'OPTIONS': {
			'CLIENT_CLASS': 'django_redis.client.DefaultClient',
			'CONNECTION_POOL_KWARGS': {
				'max_connections': 200,
				'retry_on_timeout': True,
			}
		}
	},
	'session': {
		'BACKEND': 'django_redis.cache.RedisCache',
		'LOCATION': REDIS_LOCATION,
		'KEY_PREFIX': 'session',
		'OPTIONS': {
			'CLIENT_CLASS': 'django_redis.client.DefaultClient',
			'CONNECTION_POOL_KWARGS': {
				'max_connections': 200,
				'retry_on_timeout': True,
			}
		}
	},
}
```

- For Redis cluster (replace IPs with internal IPs):

```python
CACHES = {
	'default': {
		'BACKEND': 'django_redis.cache.RedisCache',
		'LOCATION': ['127.0.0.1:11211','127.0.0.2:11211','127.0.0.3:11211'],
		'KEY_PREFIX': 'default',
		'OPTIONS': {
			'CLIENT_CLASS': 'django_redis.client.DefaultClient',
			'CONNECTION_POOL_KWARGS': {
				'max_connections': 200,
				'retry_on_timeout': True,
			}
		}
	},
	'session': {
		'BACKEND': 'django_redis.cache.RedisCache',
		'LOCATION': ['127.0.0.1:11211','127.0.0.2:11211','127.0.0.3:11211'],
		'KEY_PREFIX': 'session',
		'OPTIONS': {
			'CLIENT_CLASS': 'django_redis.client.DefaultClient',
			'CONNECTION_POOL_KWARGS': {
				'max_connections': 200,
				'retry_on_timeout': True,
			}
		}
	},
}
```

There are Redis databases setup by application purpose. These must be changed when using Redis in a clustered configuration. Up to 16 separate databases can be created.

```ini
REDIS_DEFAULT='redis://127.0.0.1:6379/0'
REDIS_CELERY_RESULT_BACKEND='redis://127.0.0.1:6379/1'
REDIS_CELERY='redis://127.0.0.1:6379/2'
REDIS_CELERY_LONG='redis://127.0.0.1:6379/3'
REDIS_SESSION='redis://127.0.0.1:6379/4'
REDIS_UPLOADS='redis://127.0.0.1:6379/5'
REDIS_DOWNLOADS='redis://127.0.0.1:6379/6'
```

## Celery

Installation and configuration instructions are provided in the [celery.md](celery.md) file.

## Prepare Django Project

1. Migrate database.

```bash
cd /home/django/pollydub.com/src

python manage.py makemigrations
python manage.py migrate
```

2. Copy static files to publicly accessible area.

```bash
python manage.py collectstatic
```

3. Create the first hard-to-guess admin user for Django.

```bash
python manage.py createsuperuser
```

4. Create cache tables for Redis.

```bash
python manage.py createcachetable
```

5. Load the system default fixtures. These are loaded ONCE for the initial system setup.

```bash
cd ~/pollydub
cp deploy/pro/fixtures_setup.sh .
chmod +x fixtures_setup.sh
./fixtures_setup.sh
```

The fixtures setup script can be removed after successfully loaded.

```bash
rm ~/home/django/pollydub/src/fixtures_setup.sh
```

## Setup Celery, Celery Beat, Flower, and Gunicorn Systemd Services

Instructions are in the files `docs/celery.md` and `docs/gunicorn.md` respectively.

## Install System Fonts

Create a folder called `.fonts` in the user folder.

```bash
mkdir ~/.fonts
```

Copy all the unzipped font packages for the project into this folder.

```bash
drwxr-xr-x 2 ubuntu ubuntu 4.0K Apr  8 06:17 Amiri
drwxr-xr-x 2 ubuntu ubuntu 4.0K Apr  8 06:17 Lato
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Naskh_Arabic
drwxrwxr-x 3 ubuntu ubuntu 4.0K May  1 20:53 Noto_Nastaliq_Urdu
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_Arabic
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_Armenian
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_Bengali
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_Devanagari
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_Hebrew
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_JP
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_KR
drwxr-xr-x 3 ubuntu ubuntu 4.0K May  1 20:48 Noto_Sans_SC
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_TC
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Noto_Sans_Thai
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Open_Sans
drwxr-xr-x 2 ubuntu ubuntu 4.0K Apr  8 06:17 PT_Sans
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Roboto
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Roboto_Mono
drwxr-xr-x 2 ubuntu ubuntu 4.0K Apr  8 06:17 source-sans-pro
drwxr-xr-x 3 ubuntu ubuntu 4.0K Apr  8 06:17 Vazirmatn
```

## Setup Faster-Whisper

Follow the instructions in `docs/whisper.md`.

## Setup Argos Translate

Follow the instructions in `docs/argos_translate.md`.

## Setup Kokoro TTS

Follow the instructions in `docs/kokoro.md`.

## Setup Security

Follow the instructions in `docs/security.md`.

## Server Configuration Guide

Complete the [Configuration Guide](configuration.md)

- Configure Gunicorn & Nginx.
- Install LetsEncrypt certificate with Certbot.
- Review configurations and test.
