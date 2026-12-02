# Configuration reference

The Cookiecutter prompts let you select the capabilities needed by the generated project. Exact prompts and generated files are defined by the template's `cookiecutter.json` and template directory.

## Django REST Framework

DRF is optional. When enabled, the generated project includes the API foundation and related configuration. The authentication application is generated only when DRF is enabled.

Enable only the API and authentication features the project actually needs. Review default permissions and authentication behavior before exposing endpoints.

## Database

The template supports selecting a database backend, including:

- PostgreSQL
- MySQL
- SQLite
- SQL Server

Configure the corresponding environment variables and install the dependencies required by the selected backend. Validate migrations and database-specific behavior against the same engine used in production.

## Docker

Docker generates two Compose configurations. Use `docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build` for development (source bind mount and Django development server). The base `docker-compose.yml` runs the production-oriented Gunicorn/Nginx stack. Compose assigns container names automatically from the project name; avoid fixed container_name values so projects can be isolated and scaled. Keep database and broker ports private unless external access is explicitly required.

## Celery and brokers

Celery can be enabled with Redis or RabbitMQ as the broker. When enabled, the development Compose configuration also includes Flower for task monitoring.

Flower is an operational interface, not a public-facing application endpoint. Keep it access-controlled and do not expose it directly to the internet without an authenticated HTTPS reverse proxy.

## Logging and Sentry

Console logging is configured in the generated project and can be adjusted through the environment.

Sentry is optional. When enabled, configure the DSN and environment-specific sampling settings through environment variables. Keep personally identifiable information disabled unless there is a reviewed requirement to collect it. When Sentry is disabled during generation, its optional settings module is omitted.

## Object storage

The template supports local filesystem storage and optional cloud/object-storage integrations:

| Option | Intended use |
| --- | --- |
| Local filesystem | Development or deployments that intentionally use local persistent storage |
| AWS S3 | Managed S3 object storage |
| Silo | Self-hosted S3-compatible development or deployment |
| Google Cloud Storage | Google Cloud object storage |
| Azure Blob Storage | Microsoft Azure object storage |

Provider credentials must be supplied through environment variables, workload identity, or a secret manager. Do not commit credentials. Configure bucket/container permissions, CORS, TLS, and public/private access policy deliberately.

Silo is a community-maintained S3-compatible service and is not an official MinIO product.

## Generated files

Optional features may add or omit settings modules, dependencies, services, and application code. After generation, inspect the resulting project rather than assuming every optional component exists.

## Cloud-storage networking

When AWS S3, Silo, Google Cloud Storage, or Azure Blob Storage is selected, Django's storage backend generates provider URLs for media and static assets. The generated Docker Compose stack therefore does not mount local static/media volumes, and Nginx does not expose local `/static/` or `/media/` aliases. Local filesystem storage retains the shared volumes and Nginx aliases.

Silo is intended for local/self-hosted S3-compatible storage. Its S3 API is published to the host only at `127.0.0.1:9000`, and its administration console only at `127.0.0.1:9001`; Django containers reach it through the private Compose network. Do not publish these ports on public interfaces. For production object storage, use TLS, private networking, least-privilege application credentials, and managed secrets.


## SQL Server refresh-token replay protection

SQL Server projects enable refresh-token rotation without installing SimpleJWT's blacklist app, because the upstream blacklist migration that changes its primary key is incompatible with the supported `mssql-django` backend. The generated SQL Server refresh serializer atomically records each consumed refresh-token JTI in the authentication app's ConsumedRefreshToken table. A unique database constraint ensures a token can be consumed only once across workers and restarts. This is separate from Django's cache backend. The model and migration are generated only for SQL Server projects with DRF enabled.

## Dependency locking

The Cookiecutter answers change the generated dependency graph, so one lock file in the template repository cannot accurately lock every possible configuration. After generating a project managed with Poetry, run `poetry lock` and commit the resulting project-specific `poetry.lock`. For pip-based deployments, create and commit a fully pinned lock/constraints file from the rendered requirements. The template's version constraints and upper bounds reduce accidental major-version upgrades but do not lock transitive dependencies by themselves.
