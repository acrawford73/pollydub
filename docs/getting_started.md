# PollyDub - Getting Started

This is the main page to begin setting up the PollyDub system.

## System Setup

PollyDub can be setup and run on a single server for a non-production deployment. 

For a production deployment, each main component should be redundant and behind load balancers to facilitate scaling.

All services that leverage AI/ML language models are run in CPU-only mode. No GPU hardware is used at this time.

## Platform

PollyDub is a [Django](https://www.djangoproject.com) based web application, written in Python.

- PostgreSQL is the database.
- Nginx is the web server for Django. It provides reverse proxy connection to Django.
- Gunicorn is used between Nginx and Django, running Django as a Systemd service.
- Celery is the task processor for background tasks. Celery handles the transcription, translation, dubbing, and video encoding tasks.
- Redis provides the website cache, and message broker for Celery task processing.
- FFmpeg provides audio extraction, subtitle insertion, and video export functions.
- Faster-Whisper performs the transcription of audio speech-to-text (STT). It can also translate a few specific languages directly from audio.
- Kokoro TTS prepares audio dubbing text-to-speech (TTS).
- Argos Translate provides English to Foreign and Foreign to English text translations.
- Ollama provides transcript summaries and keyword identification.
- Haproxy provides load balancing for the Django web servers.

### Initial Server Setup

[installation.md](platform/installation.md)

[configuration.md](platform/configuration.md)

### Environment

Environment variables for system optimization.

[environment.md](platform/environment.md)

### Fonts

Fonts are used for subtitled videos as HardSubs.

[fonts.md](platform/fonts.md)

### Security

[security.md](platform/security.md)

### Storage

[storage.md](platform/storage.md)

### Backup

[backup.md](platform/backup.md)

## Third-Party Services

PollyDub integrates with several third-party services which are installed locally. The following documentation files describe how to setup these services.

### Nginx Web Server

[nginx.md](services/nginx.md)

### Gunicorn

[gunicorn.md](services/gunicorn.md)

### PostgreSQL Database

[postgresql.md](services/postgresql.md)

### Redis

[redis.md](services/redis.md)

### Celery

[celery.md](services/celery.md)

### Faster-Whisper

[whisper.md](services/whisper.md)

### Argos Translate

[argos_translate.md](services/argos_translate.md)

### Kokoro TTS

[kokoro.md](services/kokoro.md)

### Ollama

[ollama.md](services/ollama.md)

### Haproxy

[haproxy.md](services/haproxy.md)