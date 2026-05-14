---
name: Uploads Celery Redesign
overview: Shift heavy post-chunk **finalization** (validation, filesystem promotion, Media creation, pipeline kickoff) from the Django web worker into a dedicated Celery task on the existing `uploads` queue; keep chunk ingress on HTTP; enforce **five concurrent uploads per user** at init/chunk boundaries; extend the UI/JS contracts for parallel uploads and async-complete polling.
todos:
  - id: model-lifecycle
    content: Add ChunkedUpload status (FINALIZING), finalize_task_id, optional FK to Media; migration
    status: pending
  - id: service-finalize
    content: Extract finalize_* service from ChunkedUploadCompleteView; path/MEDIA_ROOT safety
    status: pending
  - id: celery-task
    content: Implement finalize_chunked_upload_task with select_for_update, idempotency, retries policy
    status: pending
  - id: views-api
    content: Thin complete view -> 202 + finalize-status polling; fix status view cache branch bug
    status: pending
  - id: concurrency-five
    content: MAX_CONCURRENT_UPLOADS=5 enforced at init (+ optional guard); documented 429 response
    status: pending
  - id: frontend-multi
    content: "chunked_upload.html + JS: up to 5 parallel ChunkedUploader + finalize polling"
    status: pending
  - id: signals-cleanup
    content: Remove or fix uploads/signals receivers referencing missing media_file
    status: pending
  - id: tests-ops
    content: Tests for 429/limit, 202/poll/idempotency, eager Celery mocks; prod notes for uploads queue worker
    status: pending
  - id: limits-consistency
    content: "Optional: align UPLOAD_MAX_FILE_BYTES vs DATA_UPLOAD_MAX_MEMORY_SIZE and UI copy"
    status: pending
isProject: false
---

# Redesign uploads app: Celery finalization + 5 concurrent uploads

## Current architecture (baseline)

```mermaid
sequenceDiagram
  participant Browser
  participant Web as Django_web
  participant Disk
  participant Celery
  participant Pipeline as celery_tasks_queue

  Browser->>Web: POST init / chunk / complete
  Web->>Disk: append chunks_and_finalize_sync
  Note over Web: FFprobe_validate_move_create_Media
  Web->>Celery: calculate_checksum_delayed
  Web->>Celery: chain_extract_audio_transcribe
  Celery->>Pipeline: Whisper_and_downstream
```

- Chunk **init/status/chunk/complete** live in [`src/uploads/views.py`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\views.py). Chunks append to [`ChunkedUpload`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\models.py) temp paths on disk (reasonable to keep on the web tier).
- [`ChunkedUploadCompleteView`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\views.py) does **heavy synchronous work**: size check, FFmpeg validation, move to `original/`, `Media.objects.create()`, rename-by-`media_id`, then **`calculate_checksum_task.delay` + `chain(extract_audio_task, transcribe_captions_task).delay`** ([lines 600–611](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\views.py)).
- Celery is already wired: **`uploads.tasks` routes to queue `uploads`** ([`src/pollydub/settings.py`](c:\Users\Anthony\Documents\Development\pollydub\src\pollydub\settings.py) ~582–594). [`src/uploads/tasks.py`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\tasks.py) today only schedules cleanup; comments already note uploads should move to tasks.

**Deliberate scope choice:** Celery workers are **not** a substitute for accepting raw HTTP multipart/chunk payloads at scale—that remains the reverse proxy plus Django/views (or future object-storage multipart uploads). “Using Celery for uploads” here means **offloading CPU/IO-heavy finalization** so completion returns quickly and web workers stay available under parallel uploads.

## Target architecture

```mermaid
sequenceDiagram
  participant Browser
  participant Web as Django_web
  participant Disk
  participant CeleryUploads as Celery_uploads_queue
  participant CeleryHeavy as celery_tasks_queue

  Browser->>Web: chunk uploads (up to 5 per user)
  Browser->>Web: POST complete
  Web->>Web: claim_session_atomic_enqueue
  Web-->>Browser: 202 task_id finalize_status_URL
  Browser->>Web: GET finalize-status (poll)
  Web->>CeleryUploads: finalize_chunked_upload_task
  CeleryUploads->>Disk: validate_move_create_Media
  CeleryUploads->>CeleryHeavy: checksum_and_extract_chain
```

## 1. Model and lifecycle

**Extend `ChunkedUpload.Status`** in [`models.py`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\models.py):

- Add something like **`FINALIZING` / `PROCESSING_BACKEND`** between “all bytes received” and `COMPLETED` / `FAILED` (pick one canonical name—e.g. `FINALIZING`).

**Optional but production-useful columns** on `ChunkedUpload`:

- **`finalize_task_id`** (CharField, blank): Celery UUID for reconciliation and support.
- **`finalize_error`** (TextField, blank): last failure message from worker.
- **`media_id`** (FK to `files.Media`, null=True): link created media back to originating upload session (helps UI and auditing without scanning `Completed` blobs).

Migrate existing rows trivially (`null` FKs OK).

## 2. Extract finalization logic (single source of truth)

Move the body of **`ChunkedUploadCompleteView`** (validation → move → `Media` creation → rename → enqueue downstream tasks) into a **`services.py` (recommended) module** callable as:

`finalize_uploaded_chunk_session(*, chunked_upload_pk: UUID) -> dict` raising structured exceptions (`ValidationFailed`, `FileSystemError`) for the Celery wrapper to map into `FAILED` + user-facing messages.

**Inside the Celery task, use**:

- **`transaction.atomic()`** and **`ChunkedUpload.objects.select_for_update().get(...)`** so only one finalizer succeeds.
- Reload `owner_id` from DB; **never trust** user id passed from queue without matching the FK on the session.
- Preserve path safety: **`Path.resolve()`** relative to **`MEDIA_ROOT`**; reject escapes.

Move imports of `files.tasks`, `transcriptions.tasks`, `ffmpeg` utils into this path so the web view stays thin.

## 3. New Celery task

In [`uploads/tasks.py`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\tasks.py):

- Add `@shared_task(bind=True, ...) def finalize_chunked_upload_task(self, chunked_upload_id: str)` routed to **`uploads` queue** (already covered by `CELERY_TASK_ROUTES` wildcard on `uploads.tasks`).
- **Idempotency / double-submit:**
  - If status is **`COMPLETED`**, exit success and return `{ "media_id", "skipped": true }` if `media_id` known.
  - If **`FINALIZING`** and **`finalize_task_id` matches current `self.request.id`**, continue; else return “already claimed” safely.
  - Transition **`UPLOADING` → FINALIZING` only inside the lock**.
- **Retries:** `autoretry_for=(OSError,)` with small backoff for transient FS; **do not blindly retry** on ffprobe/format failures (those should permanently `FAILED` with cleanup).

**Correlation:** structured logs with **`upload_id`**, **`task_id`**, and resulting **`media_id`**.

## 4. Thin `ChunkedUploadCompleteView`

After quick checks (**session owned by user**, not `COMPLETED/CANCELLED`, temp path exists):

- **Attempt atomic claim:** `UPDATE` from `UPLOADING` (`and bytes match expected if you keep server-side sanity check`) to `FINALIZING`; set **`finalize_task_id`**.
- **`finalize_chunked_upload_task.delay(str(upload_session.id))`**
- Respond **`HTTP 202 Accepted`** JSON:

  `{ "upload_id", "finalize_task_id", "status": "finalizing", "poll_url": "/api/chunked-upload/<id>/finalize-status/" }`

If claim fails because already finalizing/completed, return **200 or 409** with stable JSON reflecting current state—browser safe for double-clicks.

**Optional:** minimal synchronous **checksum of declared size vs `stat`** only; expensive ffprobe stays in Celery.

## 5. New poll endpoint / contract

Add **`ChunkedUploadFinalizeStatusView`** (GET) returning:

- **`ChunkedUpload.status`**, `validation_error`
- **`AsyncResult(task_id)`** state from Celery (`PENDING`, `STARTED`, `SUCCESS`, `FAILURE`) backed by **`django-db`** result backend ([`CELERY_RESULT_BACKEND`](c:\Users\Anthony\Documents\Development\pollydub\src\pollydub\settings.py))
- On **`SUCCESS`**: include **`media_id`**, **`media_detail_url`** (reverse `files` URLs if stable), and optionally whether downstream Whisper chain IDs exist

Document that **polling interval** ~1–3s max; stop on terminal states.

Also fix **`ChunkedUploadStatusView` bug**: today, when Redis cache hits, `upload_session` may be unset but the JSON still references it ([~338–387](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\views.py)—plan to always `get_object_or_404` once for metadata while still preferring cached byte progress).

## 6. Enforce five concurrent uploads per user

Define **active session** set as statuses in **`INITIATED`, `UPLOADING`, `FINALIZING`** (exclude `COMPLETED`, `FAILED`, `CANCELLED`).

Implementation:

- **`get_active_upload_count(user)`** with a single indexed query on `(owner_id, status)`.
- In **`ChunkedUploadInitView.post`**, if **`count >= 5`**, **`HTTP 429`** with `{ "error", "retry_after_hint" }` and log.
- Optionally re-check **`ChunkedUploadView.post`** once per chunk batch (cheap with cache) so “abandoned” sessions cannot race past limit—usually unnecessary if cleanup job runs regularly.

Wire constant **`MAX_CONCURRENT_UPLOADS = 5`** in `settings.py` or `uploads/constants.py`.

## 7. Frontend: parallel uploads within the UI

Today [`chunked_upload.html`](c:\Users\Anthony\Documents\Development\pollydub\src\templates\uploads\chunked_upload.html) + [`static_files/js/chunked_upload.js`](c:\Users\Anthony\Documents\Development\pollydub\src\static_files\js\chunked_upload.js) implement **single-file** sequential chunking (`ChunkedUploader`).

Plan:

- **Replace single file input UX** with a **queue/table of up to 5 rows** (`<input multiple>` capped at five client-side plus server-side 429 enforcement).
- For each accepted file row: **`new ChunkedUploader({ uploadApi: ... })`**, share CSRF/token helper.
- After **202 from complete**, **`pollFinalizeStatus(uploadId)`** until **`COMPLETED` or terminal failure**.
- Messaging: differentiate **“transfer complete” vs “processing on server”** (user doesn’t wait on ffmpeg on the HTTP thread anymore).
- Align **documented max size** (`context max_file_size`, template copy “2GB” vs JS “2GB”) with server (`DATA_UPLOAD_MAX_MEMORY_SIZE`/`FILE_UPLOAD_*`—today init uses **`DATA_UPLOAD_MAX_MEMORY_SIZE`** for max bytes which may be unintended; optionally fix as part of the same rollout by introducing **`UPLOAD_MAX_FILE_BYTES`** explicitly).

## 8. Signals cleanup (recommended in same rollout)

[`signals.py`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\signals.py) references **`instance.media_file`**, which does not exist on `ChunkedUpload`—these receivers are ineffective / risky if fields change. Either **delete** incompatible receivers or re-scope them once `ChunkedUpload` gets a **`FileField`**.

## 9. Operational / production checklist

- **Workers:** run at least one Celery consumer subscribed to **`uploads`** alongside existing consumers for `celery_tasks` (heavy Whisper workloads should remain separate from upload finalization concurrency decisions).
  - Tune **`CELERY_WORKER_CONCURRENCY`** for workers bound to uploads if FFprobe + disk dominates.
  - Keep **`CELERY_TASK_ACKS_LATE = True`**; ensure finalize task is **safe to retry** until first irreversible filesystem move succeeds (implement “commit point” semantics).
- **Beat:** uncomment or add **`cleanup_incomplete_uploads_task`** in `CELERY_BEAT_SCHEDULE` if not already administered via Django Beat DB schedules ([commented reference](c:\Users\Anthony\Documents\Development\pollydub\src\pollydub\settings.py)).
- **Nginx/`DATA_UPLOAD_*`/`client_max_body_size`:** chunked POSTs bypass large body limits individually, but timeouts may need tuning under **5 parallel chunk streams per user**.
- **Security unchanged:** retain CSRF, auth mixins, filename sanitization, extension allowlists from [`ChunkedUploadInitView`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\views.py).

## 10. Tests

Expand [`uploads/tests.py`](c:\Users\Anthony\Documents\Development\pollydub\src\uploads\tests.py):

- Init returns **429** when fifth active upload exists and user tries a sixth (create five `ChunkedUpload` fixtures).
- Complete returns **202** once and **idempotent** behavior on replay.
- Task unit test **`CELERY_TASK_ALWAYS_EAGER=True`** harness: mocks for `ffmpeg` utilities and `.delay`/`.chain` children; assert **`Media`** row + downstream `.delay` invocations occur once.
- Regression test **`ChunkedUploadStatusView`** cached branch returns valid JSON.
