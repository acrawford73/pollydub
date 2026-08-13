# Environment Files

How to configure the system and project environment files.

These files must be configured before starting Celery services.

## Environment Secrets

Production Django secrets are stored at `/etc/pollydub/secrets.pro.env`.

The following parameters must be set:

```ini
PROD_SECRET_KEY=
PROD_SECRET_KEY_FALLBACK=

DO_SPACES_KEY=
DO_SPACES_SECRET=
DO_API_TOKEN=

CF_API_TOKEN=

DB_HOST=
DB_NAME=
DB_USER=
DB_PASSWORD=
DB_HOST=
DB_PORT=
```

Secret keys can be generated at this website: [Djecrety](https://djecrety.ir/) , or search for 'django secret key generator'.

Make sure the file has `root:django` ownership with `640` permissions.

```bash
sudo mkdir -p /etc/pollydub
cp ~/pollydub/deploy/pro/secrets.pro.env /etc/pollydub/
cd /etc
chown -R root:django pollydub
chmod 640 pollydub/secrets.pro.env
```

## Project Environment File

Project prarameters are stored at `/home/django/pollydub/.env`.

These parameters are set based on the web domain and hosting environment:

- PROD_ALLOWED_HOSTS
- SECURE_SSL_HOST
- CSRF_TRUSTED_ORIGINS
- CORS_ALLOWED_ORIGIN
- MEDIA_ROOT

In production, `MEDIA_ROOT` is the local filesystem path for pipeline and intermediate files (extracted audio, dub WAVs, encode temps). It must be writable by both the Django app and Celery workers, and should be sized for concurrent processing workloads. User-downloadable assets are stored on DO Spaces via the `media` storage alias, not under `MEDIA_ROOT`.

### Django

SITE_ID starts at `1` for the primary host. Additional Django hosts must have a unique SITE_ID.

PASSWORD_MIN_LENGTH can be set based on acceptable level of password security. Higher is better.

REGISTRATION_AUTO_LOGIN must always be `False`.

### DRF (Django Rest Framework)

DRF_PAGING_SIZE sets the number of API results returned for paging.

API_KEY_EXPIRY_DAYS set the maximum number of days that a user's API is active before mandatory expiry.

### CDN

CDN configurations cover S3 compatible object storage. Consult the documentation of the S3 compatible service.

### Uploads

UPLOAD_MAX_MEMORY_SIZE sets the maximum file size (bytes) that can be uploaded to the server.

UPLOAD_CLEANUP_HOURS sets the hour-based interval for deletion of media files no longer in use.

### FFmpeg

FFMPEG_THREADS sets the number of CPU threads FFmpeg will use during an audio extraction.

### Language Models

These are transcription and translation related configurations. These parameters are based on optimal CPU-only devices. The WHISPER_COMPUTE_TYPE chosen is int8_float32. Each model that is used in the project must be transformed using the `c2translate` tool. Instruction for this are in the `docs/services/whisper.md` file. Consult with the developer for guidance.

The following settings are architecture and environment based. They can be configured to optimize performance.

- WHISPER_BATCH_SIZE
- WHISPER_CPU_THREADS
- WHISPER_NUM_WORKERS

These settings relate to generating subtitles according to segmentation rules.

- WHISPER_SEGMENT_MAX_DURATION
- WHISPER_SEGMENT_MIN_DURATION
- WHISPER_SEGMENT_MAX_CHARS

### Stripe

These parameters set the secret keys enabling Stripe payments with your Stripe account.

### Debug

The debug settings are for development mode only. The secret keys for debug and production MUST be unique. Secret keys can be generated at this website: [Djecrety](https://djecrety.ir/)

```bash
PRODUCTION=False
```

### Logging

LOG_SIZE_MB sets the maximum size for log files.

LOG_FILES sets the maximum number of log files. Older files are deleted when this number is reached.

---

## System environment file: `/etc/environment`

This environment file contains the system PATH locations and Faster-Whisper environment variables. The configuration disables telemetry and huggingface.co lookups. The configuration enables offline-only mode.

The thread count configurations are for Faster-Whisper and WhisperX.

Example: 

```bash
#PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin"

export HF_HUB_DISABLE_TELEMETRY=1
export DO_NOT_TRACK=1
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_HOME=/home/django/.cache/huggingface
export HF_TOKEN_PATH=/home/django/.cache/huggingface/token

export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export NUMEXPR_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4

export OTEL_SDK_DISABLED=true
export OTEL_TRACES_EXPORTER=none
export OTEL_METRICS_EXPORTER=none
export OTEL_LOGS_EXPORTER=none
export PYANNOTE_METRICS_ENABLED=0

export ARGOS_DEVICE_TYPE=cpu
export ARGOS_INTER_THREADS=1
export ARGOS_INTRA_THREADS=2
```

If any changes are made to these Whisper related configurations, the Celery service must be restarted. 

**NOTE:** Celery services must only be restarted when there are no active transcriptions, translations, or encodes running.

```bash
sudo systemctl restart celery celerybeat flower
```

---

## NOTE

Additional system configurations may need to be updated in the `pollydub/src/pollydub/settings.py` file depending on dev or pro environment.