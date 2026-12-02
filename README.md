# Django DRF Advanced Cookiecutter

A configurable **Django Cookiecutter template** for generating maintainable Python backend projects with optional Django REST Framework (DRF), Docker, Celery, multiple database backends, cloud object storage, and a modular application architecture.

Use this repository as a **Django REST Framework project template** when you want a repeatable starting point for APIs without rebuilding the same project structure and infrastructure configuration for every service.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Docker](https://img.shields.io/badge/Docker-supported-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Cookiecutter](https://img.shields.io/badge/Cookiecutter-template-d4aa00)](https://cookiecutter.readthedocs.io/)
[![Latest release](https://img.shields.io/github/v/release/vahiddev7/cookiecutter-django-drf-advanced?display_name=tag)](https://github.com/vahiddev7/cookiecutter-django-drf-advanced/releases)
[![Release workflow](https://github.com/vahiddev7/cookiecutter-django-drf-advanced/actions/workflows/release.yml/badge.svg)](https://github.com/vahiddev7/cookiecutter-django-drf-advanced/actions/workflows/release.yml)

The Read the Docs site is the canonical documentation source. Legacy GitHub Pages documentation URLs redirect to the corresponding Read the Docs pages.

[**Read the documentation**](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/) · [Quick start](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/getting-started/quickstart/) · [Configuration](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/configuration/options/) · [Architecture](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/architecture/overview/) · [Releases](https://github.com/vahiddev7/cookiecutter-django-drf-advanced/releases)

## Why use this Django Cookiecutter?

Starting a Django backend involves repeatedly making the same foundational decisions. This Cookiecutter packages those decisions into a configurable scaffold, so developers can spend more time on application behavior and less time on initial setup.

The template is designed for developers building Django applications, Django REST Framework APIs, and Python backend services. It emphasizes:

- **Modularity:** organize Django applications around clear responsibilities.
- **Optional layers:** add services and selectors when they provide real value; avoid empty architectural placeholders.
- **Configurable foundations:** choose database, API, documentation, Docker, and task-queue options during project generation.
- **Testability:** organize unit, integration, and end-to-end tests inside each Django app.
- **Operational foundations:** start with environment-based settings, container configuration, logging, and optional monitoring.

## Features

- Django project scaffold with separated base, development, and production settings.
- Optional Django REST Framework integration for API development.
- Optional API documentation configuration.
- Configurable database selection: PostgreSQL, MySQL, SQLite, or SQL Server.
- Optional Docker setup for local development.
- Optional Celery integration with Redis or RabbitMQ as the broker, including Flower task monitoring.
- Console logging with a dedicated, environment-configurable logging configuration.
- Optional Sentry error monitoring with configurable environment and performance sampling.
- Optional object storage for media and static assets (AWS S3, Silo, Google Cloud Storage, or Azure Blob Storage).
- App-generation script that creates and registers a new Django application.
- Per-app test layout for unit, integration, and end-to-end tests.
- Optional authentication app when DRF is enabled.

## Quick start

### 1. Install Cookiecutter

```bash
python -m pip install --upgrade cookiecutter
```

### 2. Generate a Django project

```bash
cookiecutter https://github.com/vahiddev7/cookiecutter-django-drf-advanced
```

Cookiecutter asks for the project name and configuration options. It then creates a new Django project directory using your answers. For reproducible generation from a published release, follow the [version-pinning instructions](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/project/releasing/#using-a-pinned-template-version).

### 3. Configure environment variables

The generated project includes an `.env.example`. The post-generation hook creates a local `.env` file and generates a Django secret key when appropriate. Review the generated values—especially database credentials and service URLs—before starting the application.

Do not commit your real `.env` file or production secrets.

### 4. Start the project

For local development with Docker, use the development override:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

The base docker-compose.yml is the production-oriented Gunicorn/Nginx stack. Run it explicitly when you intend to exercise that deployment topology:

```bash
docker compose -f docker-compose.yml up --build
```

For projects generated without Docker, install the development dependencies, apply migrations, and start Django:

```bash
python -m pip install -r requirements/develop.txt
python manage.py migrate
python manage.py runserver
```

When DRF is enabled, the core migration creates the shared database cache table used by throttling. Projects without DRF use a local-memory cache and do not create an unused cache table.

## Configuration options

The Cookiecutter prompts let you tailor the generated project:

| Option | Choices / behavior |
| --- | --- |
| Django REST Framework | Enable or disable DRF |
| API documentation | Select whether to include the configured Swagger/OpenAPI support |
| Docker | Enable or disable the Docker setup |
| Database | PostgreSQL, MySQL, SQLite, or SQL Server |
| Celery | Enable or disable background task processing |
| Celery broker | Redis or RabbitMQ, when Celery is enabled |
| Sentry | Enable or disable Sentry error monitoring |
| Cloud storage | Local filesystem, AWS S3, Silo (self-hosted S3-compatible), Google Cloud Storage, or Azure Blob Storage |

The authentication application is generated only when DRF is enabled. SQL Server refresh-token replay protection uses an authentication-owned database table and migration, generated only for SQL Server projects with DRF enabled. Optional features should be selected based on the requirements of the project being generated. See the [complete configuration reference](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/configuration/options/).

When Celery is enabled, Docker Compose also starts Flower at `http://localhost:5555`. The generated `.env` includes a unique `FLOWER_BASIC_AUTH` credential (`admin` plus a generated password). Flower provides worker/task monitoring and supported task controls; its state is persisted in the `flower_data` volume. The port is bound to `127.0.0.1` by default and should not be exposed publicly without HTTPS and an access-controlled reverse proxy. Flower is not generated when Celery is disabled.

## Django backend architecture

The template encourages a clear separation between HTTP handling, application behavior, and data access without forcing every layer into every app.

### Command / write flow

```text
Request -> View -> Serializer -> Service -> Model / ORM -> Database
```

### Query / read flow

```text
Request -> View -> Selector -> ORM -> Database
```

- **Views** handle HTTP concerns and coordinate the request/response lifecycle.
- **Serializers** validate and represent API data when DRF is enabled.
- **Services** hold application or business operations when the logic benefits from being separated from the view.
- **Selectors** encapsulate reusable or sufficiently complex read queries.
- **Models** represent persisted domain data and Django ORM behavior.

Services and selectors are conventions, not mandatory layers. Keep simple behavior simple; introduce an abstraction when it improves clarity, reuse, or testability. Read the [Django backend architecture guide](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/architecture/overview/) for more detail.

## Generated project structure

The exact structure depends on the selected options. A typical generated project follows this general layout:

```text
.
├── apps/
│   ├── users/
│   └── authentication/       # generated when DRF is enabled
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── prod.py
│   └── ...
├── docker/
├── requirements/
├── scripts/
├── .env.example
├── docker-compose.yml       # production-oriented stack
├── docker-compose.dev.yml   # local development override
└── manage.py
```

Treat this as an overview rather than a promise that every optional directory exists in every generated configuration.

## Create a new Django app

Generated projects include an app-generation script:

```bash
./scripts/start_app.sh blog
```

The script creates the Django app essentials, registers the app in `INSTALLED_APPS`, and includes its URL module under the API routing structure. Add models, endpoints, migrations, and any additional modules required by the app.

Create `services/`, `selectors/`, `serializers/`, `permissions/`, or `views/` only when the app needs them. These modules are not required just to satisfy a directory convention.

## Authentication

When DRF is enabled, the generated authentication app provides the configured registration and JWT authentication endpoints. The current scaffold includes:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/register/` | Register an account |
| `POST` | `/api/auth/login/` | Obtain an access/refresh token pair |
| `POST` | `/api/auth/token/` | Token-obtain compatibility endpoint |
| `POST` | `/api/auth/token/refresh/` | Refresh an access token |

Registration validates the submitted account data and password using the generated Django configuration. Review the generated authentication settings and permissions before exposing an application publicly.

## Logging and error monitoring

Logging is configured in `config/settings/logging_config.py` and imported by the base settings module. Set `LOG_LEVEL` in the environment to adjust console verbosity. The default is `INFO`.

Sentry is opt-in at project generation (`use_sentry=y`). When enabled, `config/settings/sentry.py` is included and the base settings module initializes it conditionally. Install the generated dependencies and set `SENTRY_DSN` in the deployment environment. An empty DSN leaves Sentry disabled. Configure `SENTRY_ENVIRONMENT`, `SENTRY_TRACES_SAMPLE_RATE`, and `SENTRY_PROFILES_SAMPLE_RATE` to match your monitoring and quota requirements. `SENTRY_SEND_DEFAULT_PII` defaults to `False`. When `use_sentry=n`, the Sentry settings file is omitted entirely.

## Cloud storage

Choose `none` to keep uploaded media and collected static files on the local filesystem, or select `s3`, `silo`, `gcloud`, or `azure` during project generation. When a cloud provider is selected, the generated `config/settings/storage.py` keeps provider configuration separate from the base settings module and configures media and static files independently. With `none`, that file is not generated and Django uses its local filesystem defaults.

Set the provider-specific variables in the deployment environment (see `.env.example`). AWS S3, Google Cloud Storage, and Azure Blob Storage are managed external services, so Docker Compose does not start replacement containers for them; the Django application connects to the configured provider endpoint using environment credentials or workload identity. For local S3-compatible development, select `silo`: only this option adds a pinned Silo container to Docker Compose, persists its data in a named volume, and initializes the configured bucket before Django migrations. The S3 API is bound to `127.0.0.1:9000` and its administration console to `127.0.0.1:9001`; the generated `.env` contains unique local-development credentials. Both ports are reachable from the host for local development only and are not published on public interfaces. Set `AWS_S3_CUSTOM_DOMAIN` to the host and port reachable by browsers (default `localhost:9000`). For production, use TLS, private networking, dedicated least-privilege application credentials instead of root credentials, and managed secrets. Silo is an independent community-maintained MinIO fork, not an official MinIO product. Google Cloud Storage uses Application Default Credentials. Azure credentials should also be supplied through a secret manager or workload identity where supported.

Run `python manage.py collectstatic` after configuring the selected provider. Ensure the bucket/container permissions, CORS rules, and public/private access policy match your application. Do not commit cloud credentials.

## Testing

Tests live inside the application they cover and are grouped by scope:

```text
apps/
└── example/
    └── tests/
        ├── unit/
        ├── integration/
        └── e2e/
```

- **Unit tests** check focused behavior in isolation.
- **Integration tests** check interactions between components, such as services and database access.
- **End-to-end tests** exercise complete user-facing flows.

Run the test suite from the generated project root:

```bash
pytest
```

The available test configuration and dependencies depend on the selected project options.

## Dependency management

The generated project provides pip requirements and Poetry configuration. Use the development dependency set while working locally and the production dependency set for deployment. When changing dependencies or optional features, keep the pip and Poetry declarations consistent.

## Deployment and security notes

This template is a starting point, not a substitute for a deployment security review.

- Store secrets in environment variables or a dedicated secret manager; never commit credentials.
- Use HTTPS in production and configure trusted proxy headers only when the reverse proxy overwrites them.
- Keep database and message-broker ports private; expose only the services that must be reachable.
- Configure CORS and CSRF trusted origins explicitly for the frontend origins you operate.
- Review default API permissions, authentication settings, allowed hosts, cookie settings, and throttling before deployment.
- Apply migrations and test the selected database backend in an environment representative of production.

Some database backends have different capabilities and may require different authentication or migration behavior. Verify the generated settings for the database option you choose.

## Contributing

Issues, bug reports, and focused pull requests are welcome.

When proposing a change:

1. Explain the problem and the expected behavior.
2. Keep optional feature combinations working.
3. Add or update tests for changed behavior.
4. Update the documentation when prompts, generated files, or setup steps change.

## Roadmap

Potential areas for future improvement include:

- More example projects generated from different option combinations.
- Expanded deployment and observability documentation.
- Additional integration coverage for optional feature combinations.
- A first stable tagged release with a documented compatibility matrix.

## License

This repository currently does not contain a license file. Until a license is added, the project should not be assumed to grant permission to reuse, modify, or redistribute its contents. A license should be selected and added explicitly by the repository owner.

---

If this Django Cookiecutter template is useful, consider starring the repository and sharing feedback through GitHub Issues.

**Repository:** [vahiddev7/cookiecutter-django-drf-advanced](https://github.com/vahiddev7/cookiecutter-django-drf-advanced)

## Releases and version pinning

Published versions use Semantic Versioning (`vMAJOR.MINOR.PATCH`). For reproducible generation, pin Cookiecutter to a published tag:

```bash
cookiecutter https://github.com/vahiddev7/cookiecutter-django-drf-advanced --checkout v0.1.0
```

Use `v0.1.0` after its tag has been published; until then, use the default branch for preview generation. The release workflow validates minimal and full-featured generated projects before creating a GitHub Release. See the [release policy](https://cookiecutter-django-drf-advanced.readthedocs.io/en/latest/project/releasing/), [changelog](CHANGELOG.md), [contribution guide](CONTRIBUTING.md), and [security policy](SECURITY.md).

## Project governance

- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
