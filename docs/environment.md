# Environment Files

---

## Project environment file: `.env`

How to configure the system and project environment files.

### Production

These parameters must be updated based on the production environment.

- PROD_SECRET_KEY
- PROD_SECRET_KEY_FALLBACK
- PROD_ALLOWED_HOSTS
- SECURE_SSL_HOST
- CSRF_TRUSTED_ORIGINS
- CORS_ALLOWED_ORIGINS
- MEDIA_ROOT

Secret keys can be generated at this website: [Djecrety](https://djecrety.ir/) , or search for 'django secret key generator'.

These parameters are set based on the web domain and hosting environment:

- PROD_ALLOWED_HOSTS
- SECURE_SSL_HOST
- CSRF_TRUSTED_ORIGINS
- CORS_ALLOWED_ORIGIN

### Redis Cache

The Redis section includes parameters for a single Redis instance on the local machine. For a Redis cluster configuration, these parameters must be updated to use a list of IPs or hostnames. 

For example, this single Redis host

```bash
REDIS_DEFAULT='redis://127.0.0.1:6379/0'
```

will change to:

```bash
REDIS_DEFAULT=['redis://172.16.1.1:6379/0', 'redis://172.16.1.2:6379/0', 'redis://172.16.1.3:6379/0']
```

All parameters must use the same list of Redis cluster hosts.

Ideally, the Redis cluster IPs should be on an internal network.

### Celery Queue

The Celery section will remain as-is except these parameters:

- CELERY_WORKER_CONCURRENCY
- CELERY_WORKER_AUTOSCALE_MIN
- CELERY_WORKER_AUTOSCALE_MAX

These parameters are defined based on the system architecture for the Celery workers per host node.

Currently a fixed number of concurrent workers are set for the project. The autoscaling feature will be looked at for future production configurations.

### Database

Customize the PostgreSQL database credentials accordingly.

- DB_NAME
- DB_USER
- DB_PASSWORD
- DB_HOST

### Django

SITE_ID starts at `1` for the primary host. Additional Django hosts must have a unique SITE_ID.

PASSWORD_MIN_LENGTH can be set based on acceptable level of password security. Higher is better.

REGISTRATION_AUTO_LOGIN must always be `False`.

### DRF (Django Rest Framework)

DRF_PAGING_SIZE sets the number of API results returned for paging.

API_KEY_EXPIRY_DAYS set the maximum number of days that a user's API is active before mandatory expiry.

### CDN

CDN configurations cover S3 compatible object storage. Consult the documentation of your S3 compatible service.

### Uploads

UPLOAD_MAX_MEMORY_SIZE sets the maximum file size (bytes) that can be uploaded to the server.

UPLOAD_CLEANUP_HOURS sets the hour-based interval for deletion of media files no longer in use.

### FFmpeg

FFMPEG_THREADS sets the number of CPU threads FFmpeg will use during an audio extraction.

### Language Models

These are transcription and translation related configurations. These parameters are based on optimal CPU-only devices. The WHISPER_COMPUTE_TYPE chosen is int8_float32. Each model that is used in the project must be transformed using the `c2translate` tool. Instruction for this are in the `docs/whisper.md` file. Consult with the developer for guidance.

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
PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin"

export HF_HUB_DISABLE_TELEMETRY=1
export DO_NOT_TRACK=1
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_HOME=/home/ubuntu/.cache/huggingface
export HF_TOKEN_PATH=/home/ubuntu/.cache/huggingface/token

export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export NUMEXPR_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
```

If any changes are made to these Whisper related configurations, the Celery service must be restarted. 

**NOTE:** Celery services must only be restarted when there are no active transcriptions, translations, or encodes running.

```bash
sudo systemctl restart celery celerybeat flower
```



---

## NOTE

Additional system configurations may need to be updated in the `pollydub/src/pollydub/settings.py` file for the dev or pro environment.