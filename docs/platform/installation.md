# Initial Installation

This document describes the initial installation steps to deploy the PollyDub platform. The guide is based on Digital Ocean's Marketplace Django pre-installed image {insert version}. The image uses Django v5.0, but we'll upgrade to the latest 5.2.x version. It includes Nginx, PostgreSQL, Certbot, and Gunicorn.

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

2. Install initial system APT packages.

```bash
sudo apt install sudo vim git git-lfs build-essential cmake ffmpeg htop btop wget curl
touch ~/.vimrc
```

## Install Redis and PostgreSQL Services

1. [Redis](../services/redis.md)

2. [PostgreSQL](../services/postgres.md)

## Deploy Django project source.

- At the `django` home directory, clone the project source from Github.

```bash
cd /home/django
git clone git@github.com:acrawford73/pollydub.git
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

### Configure Project Environment File

1. Prepare the project environment configurations by copying the template environment file `.env`.

```bash
cp /home/django/pollydub/deploy/pro/env_example /home/django/pollydub/.env
chmod 640 /home/django/pollydub/.env
```

2. Adjust `.env` parameters for the production environment.

- PRODUCTION = True
- Generate unique Django SECRET_KEYS by going to [https://djecrety.ir/](https://djecrety.ir/)
- Add Domain information.
- Add Database information.
- Add all relevant configurations.
- Modify the file according to this env_example. Do not remove any subdomain or period characters from the domains.

## Install Pip Packages

TODO: Review how this is done for production on DigitalOcean's Django droplet. They have since moved on from Django version 5 to 6.

1. Upgrade these packages first.

```bash
pip -m install setuptools==81.0.0 wheel==0.47.0
```

2. Install the first set of Pip packages from the requirements.txt file. But first, create a tmp directory in the `django` user folder. This is to ensure there is enough space for temp files during pip -m installations.

```bash
mkdir -p ~/tmp
cd /home/django/pollydub/
TMPDIR=$HOME/tmp pip -m install -r requirements.txt
```

3. Install the CPU-Only version of Torch, Faster-Whisper, and Transformers.

Follow the steps in [Whisper](../services/whisper.md)

4. Install Argos Translate.

Follow the steps in [Argos](../services/argos_translate.md)

5. Install Kokoro.

Follow the steps in [Kokoro](../services/kokoro.md)

6. Install WhisperX.

Follow the steps in [WhisperX](../services/whisperx.md)

7. Install Ollama.

Follow the steps in [Ollama](../services/ollama.md)

## Install Redis and PostgreSQL Services

1. [Redis](../services/redis.md)

2. [PostgreSQL](../services/postgres.md)

## Prepare Django Project

1. Run a check on the Django project for any missing packages.

```bash
python manage.py check
```

Resolve any missing Pip packages. There should not be any packages missing.

2. Migrate database.

```bash
cd /home/django/pollydub/src

python manage.py makemigrations
python manage.py migrate
```

3. Copy all static files to publicly accessible area / CDN.

```bash
python manage.py collectstatic
```

4. Create the cache tables for Redis.

```bash
python manage.py createcachetable
```

5. Create the first hard-to-guess admin user for Django. Choose an email and password that is hard to guess. The default minimum password length is 10.

```bash
python manage.py createsuperuser
```

6. Load the database with system defaults. These are loaded ONCE at the initial system setup.

```bash
cd ~/pollydub/src
cp ../deploy/pro/fixtures_setup.sh .
chmod +x fixtures_setup.sh
./fixtures_setup.sh
```

The fixtures setup script can be removed after all fixtures have successfully loaded.

```bash
rm ~/pollydub/src/fixtures_setup.sh
```

Continue with the rest of the installation guides.