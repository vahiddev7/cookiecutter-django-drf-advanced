# Celery operations

Celery is optional in the generated project. Enabling it creates a worker and broker configuration; production deployments still need workload-specific retry, timeout, monitoring, and failure-handling policies.

## Make tasks idempotent

A task may be delivered more than once after a worker crash, broker redelivery, timeout, or retry. Design task effects so repeating the same task does not duplicate payments, emails, records, or external actions. Use a stable business idempotency key and enforce uniqueness in the database for critical operations.

## Retry transient failures only

Retry temporary network errors, provider throttling, or short-lived service outages. Do not retry permanent validation errors or programming errors indefinitely.

Example:

```python
from celery import shared_task


@shared_task(
    autoretry_for=(TimeoutError, ConnectionError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5,
    soft_time_limit=240,
    time_limit=300,
)
def synchronize_customer(customer_id):
    # Fetch the customer and perform an idempotent synchronization.
    ...
```

Choose retryable exceptions, retry count, and time limits based on the external service's contract. A retry policy is not a substitute for idempotency.

## Handle exhausted tasks

- Monitor task failures and retry counts.
- Decide how failed tasks are inspected, replayed, or manually reconciled.
- Configure dead-letter handling for RabbitMQ workloads where losing or repeatedly requeuing poison messages is unacceptable.
- Keep task payloads small and pass database identifiers rather than serializing model instances or secrets.
- Do not store credentials or personal data in task arguments unless strictly required and protected.

## Broker and result-backend operations

- Keep Redis and RabbitMQ private; do not publish broker ports publicly.
- Configure persistence, memory/disk limits, and backup/restore according to the selected broker's operational requirements.
- Set result expiration and avoid storing results for tasks that do not need them.
- Monitor broker queue depth, consumer count, worker availability, task runtime, retry volume, and oldest-message age.
- Use Flower only as an operator interface. Keep its generated basic-auth credentials secret and expose it only through a trusted private route or authenticated HTTPS proxy.

## Deployment

Deploy workers separately from web processes when their resource needs differ. Ensure workers run the same application release and compatible configuration as the web service. Apply database migrations once before starting workers that depend on the new schema.
