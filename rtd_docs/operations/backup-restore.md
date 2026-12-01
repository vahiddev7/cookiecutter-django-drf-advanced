# Backup and restore

A Docker volume is persistent storage, not a backup. Production backups must be stored outside the host or failure domain that contains the running database, encrypted at rest, access-controlled, monitored, and periodically restored in a separate environment.

Choose the backup mechanism that matches the database service you operate. For managed databases, prefer the provider's automated backup and point-in-time recovery features, and verify retention and restore behavior with the provider.

## PostgreSQL

Create a custom-format logical backup using a dedicated backup identity with read access:

```bash
pg_dump --format=custom --no-owner --file="$BACKUP_DIR/database.dump" "$DB_NAME"
```

Inspect the archive before a restore:

```bash
pg_restore --list "$BACKUP_DIR/database.dump"
```

Restore into a new, empty database first:

```bash
createdb "$RESTORE_DB"
pg_restore --no-owner --dbname="$RESTORE_DB" "$BACKUP_DIR/database.dump"
```

Use a secret manager or protected password file for credentials; do not put passwords in command-line arguments or shell history.

## MySQL

For InnoDB databases, create a transactionally consistent logical backup:

```bash
mysqldump --single-transaction --routines --triggers --databases "$DB_NAME" > "$BACKUP_DIR/database.sql"
```

Restore into an isolated database/server and verify schema, row counts, and application behavior:

```bash
mysql < "$BACKUP_DIR/database.sql"
```

Use a dedicated backup account and inject its credentials securely.

## SQL Server

Prefer native SQL Server backups or the managed SQL Server service's automated backup and point-in-time restore. A full backup can be created by an appropriately privileged operator using:

```sql
BACKUP DATABASE [application_database]
TO DISK = N'/var/opt/mssql/backup/application_database.bak'
WITH CHECKSUM, COMPRESSION, INIT;
```

Verify the backup before relying on it:

```sql
RESTORE VERIFYONLY
FROM DISK = N'/var/opt/mssql/backup/application_database.bak'
WITH CHECKSUM;
```

The target backup directory must be mounted and protected separately from the database data volume. Restore to an isolated SQL Server instance and validate logins, permissions, and application migrations. Do not run backup commands using the Django runtime login.

## SQLite

Use SQLite's online backup API rather than copying a live database file while writes are occurring:

```bash
sqlite3 "$DATABASE_PATH" ".backup '$BACKUP_DIR/database.sqlite3'"
sqlite3 "$BACKUP_DIR/database.sqlite3" "PRAGMA integrity_check;"
```

Keep the backup outside the host's application data volume and test restoring it into a fresh generated project.

## Object storage

For S3-compatible, Google Cloud Storage, and Azure Blob Storage:

- Enable object versioning or the provider's equivalent where supported.
- Configure retention and lifecycle rules deliberately.
- Consider cross-region or cross-account replication for important data.
- Back up bucket/container configuration, access policies, CORS, encryption settings, and lifecycle rules.
- Confirm whether versioning protects against accidental deletion and whether a separate identity can permanently delete versions.
- Test restoring representative media and static objects, including metadata and content-type behavior.

For Silo deployments, back up the underlying object data volume using a storage-consistent method and keep the backup off-host. Do not treat the live Docker named volume as a second copy.

## Restore drills

At least periodically:

1. Restore the database and required object data into an isolated environment.
2. Apply the exact application release and configuration that will consume the restored data.
3. Run integrity checks, migrations, and representative application tests.
4. Verify user access, media URLs, permissions, and background-task behavior.
5. Record the achieved recovery time and recovery point, then adjust retention and backup frequency.

Backups are not proven until a restore has succeeded. Define recovery point objective (RPO), recovery time objective (RTO), encryption, retention, and access ownership for each deployment.
