# PollyDub

Prototype for transcription, translation, and subtitling into video.

## Main functions

- Upload video or audio
- Extract audio for faster-whisper
- Detect spoken language
- Transcribe audio to text (STT)
- Translate audio to text (STT)
- Translate Foreign to English
- Translate English to Foreign
- Download captions in SRT, TXT, CSV, DOCX formats
- Export original video with hardsub
- Export original video with softsub
- Export original video with multiple softsubs

## Future functions

- Voice dubbing (TTS)
- Export original video with hardsub and dub
- Export original video with softsub and dub
- Export original video with multiple softsubs and dubs

## Documentation

Located in the `docs` folder.

## Terms

- STT: Speech-To-Text, Transcription
- TTS: Text-To-Speech
- Dub: Fully replaced dialogue
- Voice-over: Original speech still faintly audible
- M&E: Track Music and effects without dialogue
- ADR: Re-recorded dialogue
- Ducking: Lowering one audio source while another plays
- Stem:	Isolated audio component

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
