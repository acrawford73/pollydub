# PostgreSQL Database

For production, consider using a managed PostgreSQL database with automated backups.

## Installation

```bash
sudo apt-get install postgresql
```

## Verify

Verify that the PostgreSQL database is running.

```bash
sudo systemctl status postgresql
```

The output should appear similar to this:

```bash
● postgresql.service - PostgreSQL RDBMS
     Loaded: loaded (/lib/systemd/system/postgresql.service; enabled; vendor preset: enabled)
     Active: active (exited) since Fri 2026-06-12 20:38:43 UTC; 2 days ago
   Main PID: 1497 (code=exited, status=0/SUCCESS)
        CPU: 1ms

Jun 12 20:38:43 pollydubdev systemd[1]: Starting PostgreSQL RDBMS...
Jun 12 20:38:43 pollydubdev systemd[1]: Finished PostgreSQL RDBMS.
```

## Configuration

Set the password for the `postgres` user.

```bash
sudo passwd postgres
```

Switch to 'postgres' user.

```bash
su - postgres
```

Create database and assign user `pollydub` to it. Use database name that represents your project.

These commands relate to PostgreSQL 14. If a newer version of PostgreSQL is used, additional privilege commands are required.

```bash
createdb pollydub
createuser -P pollydub

psql -d pollydub

GRANT ALL PRIVILEGES ON DATABASE pollydub TO pollydub;
ALTER ROLE pollydub SET client_encoding TO 'UTF8';
ALTER ROLE pollydub SET default_transaction_isolation TO 'read committed';
ALTER ROLE pollydub SET timezone TO 'UTC';
```

### PostgreSQL 15+

PostgreSQL from version 15 onward requires additional PSQL commands.

```bash
GRANT USAGE ON SCHEMA public TO pollydub;
GRANT ALL PRIVILEGES ON SCHEMA public TO pollydub;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO pollydub;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO pollydub;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO pollydub;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO pollydub;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO pollydub;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON FUNCTIONS TO pollydub;

\q
```

## Encryption

Transcription and Translation text is not encrypted at this time. Support for this is intended in a future release.