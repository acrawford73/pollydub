# Getting Started

This is the official page to begin installing and configuring the PollyDub system.

## Project Overview

The goals are to provide:

- Best-effort transcription & translation of spoken video content.
- Subtitle preparation in SRT or VTT formats.
- Voice dubbing of translations.
- Export the original video with subtitles and/or dubbed audio.

## System Setup

PollyDub can be setup to run on a single server for a production or non-production deployment. 

For a production deployment, each main component _should_ be on separate redundant hosts, and behind load balancers to facilitate scaling.

All services that leverage AI/ML language models run in CPU-only mode. No GPU hardware is used at this time due to cost constraints.

## Platform

PollyDub is a [Django](https://www.djangoproject.com) based web application, written in Python.

Review the [system architecture](architecture.md) and [user workflow](workflow.md).

## Integrated Software

- PostgreSQL: database.
- Nginx: web server, reverse proxy connection to Django.
- Gunicorn: runs Django as a Systemd service for Nginx.
- Celery: task processor for background tasks. Handles the transcription, translation, dubbing, and video encoding tasks.
- Redis: website cache, message broker for Celery task processing.
- FFmpeg: audio extraction, subtitle insertion, and video export functions.
- Faster-Whisper: transcription of audio speech-to-text (STT). Can also translate a few specific languages directly from audio.
- Kokoro TTS: audio dubbing text-to-speech (TTS).
- Argos Translate: English to Foreign and Foreign to English text translations.
- Ollama: transcript summaries and keyword identification.
- Haproxy: load balancing for the web servers.

### Debian Setup

[debian.md](platform/debian.md)

### Initial Server Setup

[installation.md](platform/installation.md)

### Environment

Environment variables for system optimization.

[environment.md](platform/environment.md)

### Fonts

[fonts.md](platform/fonts.md)

### Networking

[networking.md](platform/networking.md)

### Security

[security.md](platform/security.md)

### Storage

[storage.md](platform/storage.md)

### Backup

[backup.md](platform/backup.md)

## Third-Party Services

PollyDub integrates with several third-party open-source projects which are installed and run locally. These files describe how to setup each of these services.

### PostgreSQL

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

### Nginx

[nginx.md](services/nginx.md)

### Gunicorn

[gunicorn.md](services/gunicorn.md)

### Haproxy

[haproxy.md](services/haproxy.md)

### Cloudflare

[cloudflare.md](services/cloudflare.md)

## Features

- [Transcription](features/transcription.md)
- [Translation](features/translation.md)
- [Voice Dubbing](features/dubbing.md)
- [Subtitle Insertion to Video](features/encoding.md)
- [Word/Phrase Replacements](features/dictionary.md)
- [Redact Profanity/Text with Filters](features/profanity.md)
- [Search](features/search.md)
- [Supported Languages](features/languages.md)
- [Subtitle Font Selection](features/subtitle_fonts.md)
- [Dictionaries](features/dictionary.md)
- [Languages](features/languages.md)
- [API](features/api.md)
- [Django Admin](features/django_admin.md)
- [Limitations](features/limitations.md)
