# Production checklist

The generated project is a starting point. Review these areas before deploying it.

## Configuration and secrets

- Set a unique, secret `SECRET_KEY` using a secret manager or secure environment injection.
- Set `DEBUG=False` and configure `ALLOWED_HOSTS` explicitly.
- Keep production credentials out of source control, images, and logs.
- Use separate credentials for application, database, broker, and object storage access.

## Network and transport

- Serve public traffic over HTTPS; do not expose the generated HTTP-only Nginx listener directly to the public internet without a TLS-terminating load balancer or reverse proxy.
- Set `SECURE_SSL_REDIRECT=True` after HTTPS is correctly configured end to end. When TLS terminates before Django, set `TRUST_PROXY_SSL_HEADER=True` only if the trusted proxy strips client-supplied forwarding headers and writes its own `X-Forwarded-Proto` value.
- Keep `SECURE_HSTS_SECONDS=0` during initial TLS rollout. Enable HSTS only after every relevant hostname is HTTPS-capable; add subdomains or preload only after a separate review.
- Keep database, cache, and message-broker ports on private networks.
- Configure trusted proxy headers only when the reverse proxy overwrites them safely.
- Set CORS and CSRF trusted origins to the exact origins that require access.

## Database and background work

- Run schema migrations once per deployment, before starting or scaling application replicas. Do not run migrations concurrently from every web or worker process.
- The generated Compose stack uses the one-shot `migrate` service as the migration/collectstatic owner; the web service waits for it to complete. Keep this as a single service and do not scale it.
- The production container entrypoint does not run migrations or collectstatic by default. Set `RUN_MIGRATIONS=True` or `RUN_COLLECTSTATIC=True` only for a deliberately single-instance workflow; for orchestrated deployments, use a dedicated release/migration job.
- Use backward-compatible, expand/contract migrations when deploying multiple application versions.
- Test migrations against the production database engine.
- Back up persistent data and periodically test restoration.
- Configure Celery worker concurrency, retries, timeouts, and monitoring for the workload.
- Restrict Flower and other operational interfaces to authorized operators.

## Storage

- Use TLS and private networking for object storage where available.
- Grant the application only the permissions it needs.
- Review bucket/container public access, CORS, retention, and backup policies.
- Prefer workload identity or short-lived credentials where supported.

## Application security and observability

- The generated project exposes a minimal GET-only `/health/` liveness endpoint. Keep it free of secrets, dependency versions, database details, and other diagnostic internals; add a separate authenticated operational diagnostics surface only if the deployment requires one.


- Review default API permissions, authentication, throttling, and object-level access. For SQL Server projects, retain the shared database cache and initialize its table: the custom refresh-token replay protection depends on that shared cache.
- Avoid logging secrets, tokens, or unnecessary personal information.
- Configure error monitoring and alerting appropriate to the service.
- Keep dependencies updated and review security advisories.

Complete a deployment-specific security review; this checklist is not a guarantee that an application is secure.
