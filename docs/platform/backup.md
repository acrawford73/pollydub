# Backup

## Database Cron

TODO: needs review

1. Update the backup script `scripts/backupdb.sh` for your setup.

```bash
#!/bin/bash
DB_NAME="pollydub"
DB_USER="pollydub"
BACKUP_DIR="/home/django/backups"
TIMESTAMP=$(date +"%Y%m%d%H%M")

export PGPASSFILE=/home/django/.pgpass
export PGDATA=/var/lib/postgresql/15/main

# Dump the database with pg_dump and compress the output
pg_dump -U $DB_USER $DB_NAME -F c -b | gzip > "$BACKUP_DIR/${DB_NAME}_${TIMESTAMP}.sql.gz"

# Delete backup files older than 15 days
find $BACKUP_DIR -type f -name "${DB_NAME}_*.sql.gz" -mtime +15 -exec rm {} \;
```

2. Set the script permissions.

```bash
chmod 750 backupdb.sh
```

3. Add configuration to crontab. Adjust the cron timing as required.

```bash
crontab -e

0 6 * * * /home/user/project_folder/scripts/backupdb.sh >> /home/user/backups/backup.log 2>&1
```

## Proxmox Backup

Create a VM snapshot prior to deploying each production release. Rollback there are any issues.