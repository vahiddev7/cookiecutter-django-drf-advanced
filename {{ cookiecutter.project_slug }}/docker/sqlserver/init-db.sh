#!/bin/bash
set -Eeuo pipefail

: "${DB_NAME:?DB_NAME must be set in .env}"
: "${DB_SA_PASSWORD:?DB_SA_PASSWORD must be set in .env}"
: "${DB_USER:?DB_USER must be set in .env}"
: "${DB_PASSWORD:?DB_PASSWORD must be set in .env}"
: "${DB_MIGRATION_USER:?DB_MIGRATION_USER must be set in .env}"
: "${DB_MIGRATION_PASSWORD:?DB_MIGRATION_PASSWORD must be set in .env}"

# Identifiers are deliberately restricted before being interpolated into SQL.
for identifier in "$DB_NAME" "$DB_USER" "$DB_MIGRATION_USER"; do
  if [[ ! "$identifier" =~ ^[A-Za-z0-9_]+$ ]]; then
    echo "Database and login names may contain only letters, numbers, and underscores." >&2
    exit 2
  fi
  identifier_length=$(printf '%s' "$identifier" | wc -c)
  if (( identifier_length > 128 )); then
    echo "Database and login names must be at most 128 characters." >&2
    exit 2
  fi
done

# Keep generated SQL passwords within a deliberately safe alphabet so they can
# be embedded as SQL string literals without shell/SQL quoting ambiguity.
for password in "$DB_SA_PASSWORD" "$DB_PASSWORD" "$DB_MIGRATION_PASSWORD"; do
  if [[ ! "$password" =~ ^[A-Za-z0-9_-]{24,}$ ]]; then
    echo "SQL Server passwords must be at least 24 characters and use only letters, numbers, _ or -." >&2
    exit 2
  fi
done

SQLCMD="/opt/mssql-tools18/bin/sqlcmd"
until "$SQLCMD" -S db -U sa -P "$DB_SA_PASSWORD" -C -Q "SELECT 1" >/dev/null 2>&1; do
  echo "Waiting for SQL Server to accept connections..."
  sleep 2
done

"$SQLCMD" -b -S db -U sa -P "$DB_SA_PASSWORD" -C \
  -v DB_NAME="$DB_NAME" APP_USER="$DB_USER" APP_PASSWORD="$DB_PASSWORD" \
     MIGRATION_USER="$DB_MIGRATION_USER" MIGRATION_PASSWORD="$DB_MIGRATION_PASSWORD" \
  -Q "
IF DB_ID(N'\$(DB_NAME)') IS NULL
BEGIN
    EXEC(N'CREATE DATABASE [\$(DB_NAME)]');
END;

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'\$(APP_USER)')
    CREATE LOGIN [\$(APP_USER)] WITH PASSWORD = '\$(APP_PASSWORD)';
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'\$(MIGRATION_USER)')
    CREATE LOGIN [\$(MIGRATION_USER)] WITH PASSWORD = '\$(MIGRATION_PASSWORD)';
"

# Run database-scoped grants in a separate connection so CREATE DATABASE is
# never followed by USE in the same SQLCMD batch.
"$SQLCMD" -b -S db -U sa -P "$DB_SA_PASSWORD" -C -d "$DB_NAME" \
  -v APP_USER="$DB_USER" MIGRATION_USER="$DB_MIGRATION_USER" \
  -Q "
IF DATABASE_PRINCIPAL_ID(N'\$(APP_USER)') IS NULL
    CREATE USER [\$(APP_USER)] FOR LOGIN [\$(APP_USER)];
IF DATABASE_PRINCIPAL_ID(N'\$(MIGRATION_USER)') IS NULL
    CREATE USER [\$(MIGRATION_USER)] FOR LOGIN [\$(MIGRATION_USER)];

IF NOT EXISTS (SELECT 1 FROM sys.database_role_members WHERE role_principal_id = DATABASE_PRINCIPAL_ID(N'db_datareader') AND member_principal_id = DATABASE_PRINCIPAL_ID(N'\$(APP_USER)'))
    ALTER ROLE [db_datareader] ADD MEMBER [\$(APP_USER)];
IF NOT EXISTS (SELECT 1 FROM sys.database_role_members WHERE role_principal_id = DATABASE_PRINCIPAL_ID(N'db_datawriter') AND member_principal_id = DATABASE_PRINCIPAL_ID(N'\$(APP_USER)'))
    ALTER ROLE [db_datawriter] ADD MEMBER [\$(APP_USER)];
IF NOT EXISTS (SELECT 1 FROM sys.database_role_members WHERE role_principal_id = DATABASE_PRINCIPAL_ID(N'db_datareader') AND member_principal_id = DATABASE_PRINCIPAL_ID(N'\$(MIGRATION_USER)'))
    ALTER ROLE [db_datareader] ADD MEMBER [\$(MIGRATION_USER)];
IF NOT EXISTS (SELECT 1 FROM sys.database_role_members WHERE role_principal_id = DATABASE_PRINCIPAL_ID(N'db_datawriter') AND member_principal_id = DATABASE_PRINCIPAL_ID(N'\$(MIGRATION_USER)'))
    ALTER ROLE [db_datawriter] ADD MEMBER [\$(MIGRATION_USER)];
IF NOT EXISTS (SELECT 1 FROM sys.database_role_members WHERE role_principal_id = DATABASE_PRINCIPAL_ID(N'db_ddladmin') AND member_principal_id = DATABASE_PRINCIPAL_ID(N'\$(MIGRATION_USER)'))
    ALTER ROLE [db_ddladmin] ADD MEMBER [\$(MIGRATION_USER)];
"

echo "Database '$DB_NAME' and least-privilege application/migration logins are ready."
