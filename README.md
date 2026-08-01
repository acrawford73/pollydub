# PollyDub

Prototype web application for transcription, translation, dubbing and subtitling into video.

The goal is to run the service self-contained ("offline"), meaning it isn't dependent on any remote online third-party service or API.

The platform reduces the time spent doing speech-to-text (STT) by ~90% or more. Usually, only minor edits are needed to correct transcript and translation texts.

Some languages perform better than others. This is due to the language training performed by the language model provider.

## Main Functions

- Upload video or audio
- Extract audio for faster-whisper
- Detect spoken language
- Transcribe audio to text (STT)
- Translate audio to text (STT)
- Translate Foreign language to English
- Translate English to Foreign language
- Download subtitles in SRT and VTT format
- Download transcripts/translations in Text (TXT) and Word (DOCX) formats
- Export original video with hardsub
- Export original video with softsub
- Export original video with multisubs (multiple softsubs)
- Voice dubbing, text-to-speech (TTS)
- Export original video with hardsub and dub
- Export original video with softsub and dub
- Export original video with multisubs (multiple softsubs and dubs)

## Definitions

- STT: Speech-To-Text, (Transcription)
- TTS: Text-To-Speech, (Dubbing)
- Dub: Fully replaced audio dialogue
- Voiceover: Dub audio added, original speech still faintly audible
- HardSub: Subtitles burned on top of video
- SoftSub: Subtitles added as data to the video
- MultiSub: Multiple SoftSubs added to a video
- M&E: Track Music and effects without dialogue
- ADR: Re-recorded dialogue
- Ducking: Lowering one audio source while another plays
- Stem: Isolated audio component

## Software Integrations

- [Debian Linux](https://www.debian.org)
- [PostgreSQL](https://www.postgresql.com)
- [Nginx](https://www.nginx.org)
- [Redis](https://www.redis.io)
- [Django 5.2](https://www.djangoproject.com)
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

Why this stack was selected...

[Django Developers Survey 2025 Results](https://lp.jetbrains.com/django-developer-survey-2025/)

## Credits

[Credits](docs/credits.md)

## Documentation

Located in the `docs` folder.

Begin here: [Getting Started](docs/getting_started.md)

## Configuration Defaults

Located in the `deploy` folder.

Production configurations: `deploy/pro/`

Development configurations: `deploy/dev/`

## System Requirements

Rough estimates...

### Minimum

- 8 Core CPU
- 8 GB RAM
- 100 GB Disk

### Pro

- 32 Core CPU +
- 32 GB RAM +
- 300 GB - 1 TB OS
- 2-4 TB Storage
- S3 compatible object store

### Breakdown by Nodes

Django (Web)

- 4 Core CPU
- 8 GB RAM
- 100 GB Storage

Redis (Cache, Queue)

- 2 Core CPU
- 4 GB RAM
- 50 GB Storage

Celery (Transcription, Translations, Dubs, Encodes) per host

- 32 Core CPU
- 32 GB RAM
- 500 GB Storage

PostgreSQL (Database)

- 2 Core CPU
- 4 GB RAM
- 100 GB Storage

S3 Compatible Object Storage

- Video files created from Encoding
- Audio files created from Dubbing

## Transcription and Translation Disclaimer

The transcriptions and translations performed by Whisper and Argos models vary in accuracy, either due to model training or the language. For English, transcriptions are excellent most of the time, and often almost perfect. Other languages vary in accuracy. Please review all transcribed and translated text prior to publishing.

Faster-Whisper, WhisperX, and Argos Translate are free open-source software integrated into this project. The goal is to provide the best possible solution. Several methods have been implemented to mitigate transcription word issues. However, we are not responsible for the original transcription or translation errors. Please review all text prior to publishing or sharing.