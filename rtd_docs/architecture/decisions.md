# Architecture decisions

This template uses a modular monolith built on Django's application model. It does not impose microservices or a mandatory multi-layer structure on every app.

## Application ownership

Each Django app owns its models, migrations, API endpoints, and application behavior. A model belongs to the app that owns the concept it represents. Cross-cutting modules are reserved for genuinely shared primitives.

## Dependency direction

HTTP and framework-specific concerns remain at the boundary:

- Views and serializers translate HTTP input and output.
- Services express application operations and raise application-level exceptions.
- API adapters translate those exceptions into DRF responses.
- Selectors encapsulate named or reusable read queries.
- Models and the ORM own persistence.

Services should not import DRF exceptions. Avoid circular app dependencies; communicate through stable public interfaces.

## Queries

Use direct QuerySets or small named selectors for ordinary static reads. The optional DynamicSelector is reserved for allow-listed, trusted dynamic query composition. It is not an authorization layer and must not receive arbitrary request dictionaries or untrusted Q expressions.

## Optional infrastructure

Generate optional components only when the corresponding feature is enabled. Shared cache storage is needed for DRF throttling in multi-worker deployments; projects without DRF use local-memory cache by default. SQL Server refresh-token replay protection is owned by the authentication app and uses a unique database constraint.

## Testing expectations

Test generated output, not only the template source. Validate the selected database engine, optional-feature combinations, migrations, API behavior, and both Compose configurations. A successful CI matrix is evidence for the tested combinations, not proof of every possible combination.
