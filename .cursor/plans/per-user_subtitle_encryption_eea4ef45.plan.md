---
name: Per-User Subtitle Encryption
overview: Implement per-user envelope encryption (AES-256-GCM) for all subtitle-derived text fields, using a master key in environment secrets to wrap per-user data encryption keys (DEKs), with Django custom fields and request/task context so Celery workers and views decrypt transparently.
todos:
  - id: crypto-core
    content: Add core/crypto.py (AES-256-GCM), settings env vars, and UserEncryptionKey model + signup signal
    status: pending
  - id: context-fields
    content: Add crypto_context (ContextVar + middleware + task decorator) and PerUserEncryptedTextField
    status: pending
  - id: model-migrations
    content: Swap text fields on 7 models; migrate word CharField(100) to TextField-backed encrypted field
    status: pending
  - id: wire-runtime
    content: Wrap Celery tasks and fix encodes/tasks.py .values() bypass; scrub __str__ plaintext leaks
    status: pending
  - id: backfill-command
    content: Build idempotent encrypt_subtitle_data management command with dry-run and per-user filter
    status: pending
  - id: tests-docs
    content: Add core crypto tests; update postgresql.md; align FAQ after deployment
    status: pending
isProject: false
---

# Per-User Subtitle Text Encryption

## Current state

Subtitle text is stored as plaintext in PostgreSQL:

| Model | Field | Used by |
|-------|-------|---------|
| [`TranscriptionSegment`](src/transcriptions/models.py) | `text` | transcribe task, exports, encodes, Ollama |
| [`TranscriptionWord`](src/transcriptions/models.py) | `text` | transcribe task (word timings) |
| [`TranslationSegment`](src/translations/models.py) | `text` | translate tasks, exports, encodes, dubs |
| [`TranslationWord`](src/translations/models.py) | `text` | whisper translate path |
| [`TranslationSentence`](src/translations/models.py) | `text` | model exists; imported in tasks but not yet written |
| [`Summary`](src/ollamaai/models.py) | `summary_text` | Ollama summary task |
| [`Keyword`](src/ollamaai/models.py) | `keyword` | Ollama keyword bulk_create |

Docs and marketing are ahead of implementation: [`docs/services/postgresql.md`](docs/services/postgresql.md) states text is not encrypted; [`src/templates/core/faq.html`](src/templates/core/faq.html) claims AES-256 DB encryption.

**Critical code path:** [`src/encodes/tasks.py`](src/encodes/tasks.py) reads segment text via `.values('idx', 'start', 'end', 'text')`, which bypasses Django field descriptors and would return ciphertext unless fixed.

**Dependency already present:** `cryptography==48.0.1` in [`requirements.txt`](requirements.txt).

---

## Recommended architecture: per-user envelope encryption

You chose **per-user** encryption. Because Pollydub runs transcription, translation, dubbing, and encoding in **Celery workers** (no user password in memory), true end-to-end encryption (DEK derived only from user password, server never holds key) is **not compatible** with background processing.

The production-ready per-user pattern for this app is **envelope encryption**:

```mermaid
flowchart TB
  subgraph secrets [Server secrets - outside repo]
    MasterKEK["FIELD_ENCRYPTION_MASTER_KEY"]
  end
  subgraph db [PostgreSQL]
    UserKey["UserEncryptionKey.wrapped_dek"]
    Segments["Encrypted segment/word/summary text"]
  end
  subgraph runtime [Django / Celery]
    Context["user_crypto_context owner_id"]
    DEK["Per-user DEK in memory cache"]
  end
  MasterKEK -->|"unwrap"| DEK
  UserKey -->|"wrapped DEK blob"| DEK
  Context --> DEK
  DEK -->|"AES-256-GCM + user_id AAD"| Segments
```

**Threat model this satisfies:**
- **DB-only breach:** attacker sees ciphertext + wrapped DEKs; cannot decrypt without master key from env/secrets manager.
- **Per-user isolation:** each user's content encrypted with a unique DEK; swapping ciphertext between users fails AAD verification.
- **Master key rotation:** re-wrap all `wrapped_dek` values only — no need to re-encrypt every segment row.

**What it does not provide:** protection against a compromised app server that has both DB access and `FIELD_ENCRYPTION_MASTER_KEY`. That requires true E2E (client-side encryption), which would break offline Whisper/Argos/Kokoro pipelines.

---

## Core components to add

### 1. Crypto module — [`src/core/crypto.py`](src/core/crypto.py) (new)

Use **AES-256-GCM** via `cryptography` (matches FAQ claim; stronger than Fernet's AES-128).

- `generate_dek() -> bytes` — 32 random bytes per user
- `wrap_dek(master_key, dek) -> str` — encrypt DEK for storage
- `unwrap_dek(master_key, wrapped) -> bytes`
- `encrypt_text(dek, plaintext, aad: str) -> str` — prefix format e.g. `pd1:<base64(nonce|ciphertext|tag)>`
- `decrypt_text(dek, ciphertext, aad: str) -> str`
- **AAD (additional authenticated data):** bind ciphertext to `str(user_id)` so rows cannot be copied across users
- **Legacy detection:** values not starting with `pd1:` treated as plaintext during migration (decrypt returns as-is; encrypt on next write)

Settings in [`src/pollydub/settings.py`](src/pollydub/settings.py):

```python
FIELD_ENCRYPTION_MASTER_KEY = config('FIELD_ENCRYPTION_MASTER_KEY')  # urlsafe base64, 32 bytes decoded
FIELD_ENCRYPTION_MASTER_KEY_FALLBACK = config('FIELD_ENCRYPTION_MASTER_KEY_FALLBACK', default='')  # rotation
```

Generate keys with `python -c "import secrets, base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"`.

### 2. Per-user key model — [`src/core/models.py`](src/core/models.py) or [`src/custom_auth/models.py`](src/custom_auth/models.py)

```python
class UserEncryptionKey(models.Model):
    user = models.OneToOneField(AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='encryption_key')
    key_version = models.PositiveSmallIntegerField(default=1)
    wrapped_dek = models.TextField()  # master-key-wrapped DEK
    created_at = models.DateTimeField(auto_now_add=True)
    rotated_at = models.DateTimeField(null=True, blank=True)
```

- Create key on user signup via signal on [`User`](src/custom_auth/models.py) (`post_save` when `created`)
- `get_user_dek(user_id)` with short TTL cache (Redis or `functools.lru_cache` + explicit invalidation on rotation)

### 3. Request/task context — [`src/core/crypto_context.py`](src/core/crypto_context.py) (new)

```python
_owner_id: ContextVar[UUID | None] = ContextVar('crypto_owner_id', default=None)

@contextmanager
def user_crypto_context(owner_id):
    token = _owner_id.set(owner_id)
    try:
        yield
    finally:
        _owner_id.reset(token)
```

Wire into:
- **Middleware** for authenticated web requests: `user_crypto_context(request.user.id)`
- **Every Celery task** that reads/writes encrypted fields: wrap body in `user_crypto_context(user_id)` — at minimum [`transcriptions/tasks.py`](src/transcriptions/tasks.py), [`translations/tasks.py`](src/translations/tasks.py), [`encodes/tasks.py`](src/encodes/tasks.py), [`dubs/tasks.py`](src/dubs/tasks.py), [`dubs/utils/kokoro.py`](src/dubs/utils/kokoro.py), [`ollamaai/tasks.py`](src/ollamaai/tasks.py)

Optional: a small `@with_user_crypto` task decorator in [`src/core/tasks.py`](src/core/tasks.py) to reduce repetition.

### 4. Custom Django fields — [`src/core/fields.py`](src/core/fields.py) (new)

`PerUserEncryptedTextField(models.TextField)`:
- `get_prep_value`: encrypt using DEK from context + AAD from `_owner_id.get()`
- `from_db_value`: decrypt (or pass through legacy plaintext)
- Raise `EncryptionContextError` if context missing — fail closed, never store plaintext accidentally

**Schema note:** [`TranscriptionWord.text`](src/transcriptions/models.py) and [`TranslationWord.text`](src/translations/models.py) are `CharField(max_length=100)`. Encrypted blobs exceed 100 chars. Migrate both to `PerUserEncryptedTextField` (backed by `TextField` at DB level). Enforce 100-char plaintext limit in application code before encryption if still desired.

Replace `text` / `summary_text` / `keyword` on all seven models listed above.

---

## Code touchpoints (beyond model definitions)

| Area | Change |
|------|--------|
| [`encodes/tasks.py`](src/encodes/tasks.py) | Replace `.values(..., 'text')` with queryset iteration over model instances (or `.only('idx','start','end','text')`) so `from_db_value` runs |
| [`transcriptions/tasks.py`](src/transcriptions/tasks.py) / [`translations/tasks.py`](src/translations/tasks.py) | Wrap atomic blocks in `user_crypto_context(media.owner_id)` before `bulk_create` |
| [`ollamaai/tasks.py`](src/ollamaai/tasks.py) | Context using `transcription.owner_id` before reading segments / writing summary |
| Export views ([`transcriptions/views.py`](src/transcriptions/views.py), [`translations/views.py`](src/translations/views.py)) | Middleware covers reads; verify any API views bypassing middleware |
| Model `__str__` methods | Remove plaintext from [`TranscriptionSegment.__str__`](src/transcriptions/models.py) etc. — currently logs full text if objects are stringified |
| Whisper debug logs | [`whisper_local.py`](src/transcriptions/utils/whisper_local.py) logs `seg['text']` pre-persist — acceptable (pre-encryption pipeline), but avoid logging DB-loaded decrypted text post-encryption |

No changes needed in export view loops that use `segment.text` on model instances — custom fields handle decryption.

---

## Migration strategy

**Phase 1 — Infrastructure (no data change)**
1. Add `UserEncryptionKey` model + signup signal
2. Add crypto module, context, custom fields (fields not yet on models)
3. Add env vars to deployment secrets (document in [`docs/services/postgresql.md`](docs/services/postgresql.md))

**Phase 2 — Schema**
1. Alter model fields to `PerUserEncryptedTextField`; migration changes word fields from `varchar(100)` to `text`
2. No automatic data transform in schema migration

**Phase 3 — Backfill management command** — [`src/core/management/commands/encrypt_subtitle_data.py`](src/core/management/commands/encrypt_subtitle_data.py)

For each user (batch by `owner_id`):
1. Ensure `UserEncryptionKey` exists (create if missing)
2. Enter `user_crypto_context(user_id)`
3. For each encrypted model, iterate rows in chunks (e.g. 500):
   - Read current DB value raw via `.values_list('pk', 'text')` or `defer()` trick
   - Skip if already `pd1:` prefixed
   - `UPDATE` via ORM `.save()` or bulk update with encrypted value

Run during maintenance window; idempotent; supports `--user-id` and `--dry-run`.

**Phase 4 — Enforcement**
1. Deploy middleware + task contexts
2. Run backfill on production
3. Add startup check: refuse to boot in production if `FIELD_ENCRYPTION_MASTER_KEY` missing

---

## Key rotation

| Event | Procedure |
|-------|-----------|
| **Master key rotation** | Set `FIELD_ENCRYPTION_MASTER_KEY_FALLBACK` to old key, new key as primary; run `rewrap_user_keys` command; remove fallback after |
| **Per-user DEK rotation** | Generate new DEK, re-encrypt all user rows, update `wrapped_dek` — heavy; run on demand (compromise) |
| **User deletion** | CASCADE deletes `UserEncryptionKey` and all content — no orphan key material |

---

## Testing

Add tests in [`src/core/tests/test_crypto.py`](src/core/tests/test_crypto.py) (new):

- Round-trip encrypt/decrypt with AAD mismatch failure
- Custom field: save/load via ORM inside `user_crypto_context`
- `bulk_create` encrypts at rest (verify raw SQL / `.values()` on encrypted column shows `pd1:` prefix)
- Legacy plaintext row decrypts correctly after field swap
- `encodes` SRT builder receives decrypted text from queryset instances
- Missing context raises on save

[`transcriptions/tests.py`](src/transcriptions/tests.py) is empty — core crypto tests are the right home.

---

## Alternatives considered (and why not primary)

| Approach | Pros | Cons for Pollydub |
|----------|------|-------------------|
| **Single app-level key** (simpler) | Minimal code; no context needed | Not per-user; you rejected this |
| **django-cryptography / Fernet fields** | Less custom code | Fernet = AES-128; no per-user AAD; `.values()` bypass remains |
| **PostgreSQL pgcrypto** | DB-native | Key still needed in app; `.values()` returns ciphertext; harder to test locally |
| **Password-derived DEK only** | True E2E | Celery cannot transcribe/translate/dub without user online |
| **TDE / disk encryption** | Transparent | Protects disks, not DB admin SELECT |

---

## Operational checklist

- Store `FIELD_ENCRYPTION_MASTER_KEY` in production secrets (same tier as `PROD_SECRET_KEY`), never in repo
- Back up master key separately from DB backups
- Update FAQ only after backfill completes (currently overstates protection)
- Document key generation and rotation in [`docs/services/postgresql.md`](docs/services/postgresql.md)
- Consider rate-limited admin action to re-encrypt a single user if compromise suspected

---

## Estimated file changes

**New:** `core/crypto.py`, `core/crypto_context.py`, `core/fields.py`, `core/management/commands/encrypt_subtitle_data.py`, `core/tests/test_crypto.py`, migration for `UserEncryptionKey`, migrations altering 7 text fields

**Modified:** `pollydub/settings.py`, `custom_auth` signals or `core/signals.py`, `core/middleware.py`, 5 Celery task modules, `encodes/tasks.py`, 3 model files (`transcriptions`, `translations`, `ollamaai`), docs
