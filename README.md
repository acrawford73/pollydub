# PollyDub

Prototype web application for transcription, translation, dubbing, and subtitling into video.

The goal is to run the service self-contained (offline), meaning it is not dependent on any remote online third-party service or API. 

## Main Functions

- Upload video or audio
- Extract audio for faster-whisper
- Detect spoken language
- Transcribe audio to text (STT)
- Translate audio to text (STT)
- Translate Foreign to English
- Translate English to Foreign
- Download captions in SRT, TXT, DOCX formats
- Export original video with hardsub
- Export original video with softsub
- Export original video with multisubs (multiple softsubs)
- Voice dubbing (TTS)
- Export original video with hardsub and dub
- Export original video with softsub and dub
- Export original video with multisubs (multiple softsubs and dubs)

## Definitions

- STT: Speech-To-Text, Transcription
- TTS: Text-To-Speech
- Dub: Fully replaced audio dialogue
- Voiceover: Dub audio added, original speech still faintly audible
- M&E: Track Music and effects without dialogue
- ADR: Re-recorded dialogue
- Ducking: Lowering one audio source while another plays
- Stem: Isolated audio component

## Software Integrations

- [Ubuntu Linux](https://www.ubuntu.com)
- [Debian Linux](https://www.debian.org)
- [PostgreSQL](https://www.postgresql.com)
- [Nginx](https://www.nginx.org)
- [Redis](https://www.redis.io)
- [Django 5.2.x](https://www.djangoproject.com)
- [Celery](https://docs.celeryq.dev/en/stable/django/first-steps-with-django.html)
- [Gunicorn](https://gunicorn.org/)
- [FFmpeg](https://ffmpeg.org/)
- [Argos Translate](https://www.argosopentech.com/)
- [Argos Translate language models](https://www.argosopentech.com/argospm/index/)
- [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper)
- [Whisper language models](https://huggingface.co/openai)
- [WhisperX](https://github.com/m-bain/whisperX)
- [WAV2VEC alignment models](https://github.com/facebookresearch/fairseq/tree/main/examples/wav2vec#wav2vec-20)
- [HAProxy](https://www.haproxy.org)
- [Kokoro-TTS](https://github.com/hexgrad/kokoro)
- [Kokoro voice models](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)
- [Bootstrap](https://getbootstrap.com)

## Credits

[CREDITS](CREDITS.md)

## Documentation

Located in the `docs` folder.

- [api.md](docs/api.md)
- [argos_translate.md](docs/argos_translate.md)
- [celery.md](docs/celery.md)
- [configuration.md](docs/configuration.md)
- [develop.md](docs/develop.md)
- [environment.md](docs/environment.md)
- [fonts.md](docs/fonts.md)
- [gunicorn.md](docs/gunicorn.md)
- [installation.md](docs/installation.md)
- [kokoro.md](docs/kokoro.md)
- [security.md](docs/security.md)
- [whisper.md](docs/whisper.md)

## Configuration Defaults

Located in the `deploy` folder.

Production configurations: `deploy/pro/`

Development configurations: `deploy/dev/`

## System Requirements

Rough estimates...

### Minimum

- 8 Core CPU
- 8 GB RAM
- 512 GB Disk

### Pro

- 32 Core CPU +
- 32 GB RAM +
- 300 GB OS
- 4 TB Storage +
- S3 compatible object store

### Breakdown by Nodes

Django (Web)

- 4 Core CPU
- 8 GB RAM
- 50 GB Storage

Redis (Cache, Queue)

- 2 Core CPU
- 4 GB RAM
- 30 GB Storage

Celery (Transcription, Translations, FFmpeg)

- 32 Core CPU
- 32 GB RAM
- 500 GB Storage

PostgreSQL (Database)

- 2 Core CPU
- 4 GB RAM
- 50 GB Storage

## Translation Disclaimer

The translations performed by Whisper or Argos models may not be accurate. Please review all translated text.

Whisper and Argos Translate are free open-source software integrated into this project. We are not responsible for mis-translations.
