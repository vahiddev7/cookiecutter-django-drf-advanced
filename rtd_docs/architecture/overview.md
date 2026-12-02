# Architecture overview

The template aims to provide a clear separation between HTTP handling, application behavior, and data access without forcing every Django app to contain every possible layer.

## Request flow

A typical write request can follow this flow:

```text
HTTP Request
    |
    v
View / API View
    |
    v
Serializer validation
    |
    v
Service (when useful)
    |
    v
Model / ORM
    |
    v
Database
```

A read request may use a selector for a reusable or sufficiently complex query:

```text
HTTP Request
    |
    v
View / API View
    |
    v
Selector (when useful)
    |
    v
ORM
    |
    v
Database
```

## Responsibilities

- **Views:** handle HTTP concerns and coordinate request/response behavior.
- **Serializers:** validate and represent API data when DRF is enabled.
- **Services:** encapsulate application operations and business workflows when separation improves clarity or testability.
- **Selectors:** keep reusable or complex read queries out of views.
- **Models:** represent persisted data and Django ORM behavior.
- **Tests:** verify behavior at unit, integration, API, and end-to-end levels as appropriate.

Services and selectors are conventions, not mandatory layers. Keep simple behavior simple. Avoid creating empty modules solely to satisfy a folder convention.

## Application boundaries

Keep code close to the Django application that owns the behavior. Prefer explicit interfaces and clear ownership over broad shared modules that become difficult to change safely.

## Test organization

Tests belong inside the application they cover and are grouped by scope. See the [testing strategy](../development/testing.md) for examples and guidance.

 
## Transaction boundaries and side effects

Use `transaction.atomic` when a business operation must persist several related database changes together. Keep external side effects—email delivery, broker publication, webhooks, and cache invalidation—outside the uncommitted transaction. For a task that should run only after the database commit succeeds, use `transaction.on_commit`:

```python
from django.db import transaction


def create_invoice(*, customer, amount):
    with transaction.atomic():
        invoice = Invoice.objects.create(customer=customer, amount=amount)
        transaction.on_commit(
            lambda: send_invoice_email.delay(invoice.pk)
        )
    return invoice
```

This prevents a worker from observing rows that later roll back. It does not make a database commit and broker publish one atomic operation: for business-critical event delivery, use a transactional outbox and an idempotent publisher/consumer.

## When to introduce a service or selector

A service should represent a cohesive application operation or business workflow, not merely wrap a single ORM call. A selector is useful for a reusable query, a query with meaningful joins/annotations, or a read policy that deserves a named interface. Keep straightforward ORM operations in their natural layer when an extra module would add indirection without improving testability or ownership.


## Dependency direction

Keep framework and transport concerns at the edges of the application:

- Services may depend on Django's domain/application facilities, but should not raise DRF or HTTP exceptions.
- API serializers and views translate application exceptions into HTTP responses.
- A selector returns a QuerySet or read result; it does not own business decisions or authorization policy by accident.
- Each Django app owns its models and migrations. Shared modules should contain only genuinely cross-cutting primitives.

Prefer a direct ORM query over a generic query engine when the query is static. Use the optional DynamicSelector only for allow-listed, trusted dynamic query requirements; see the selector guide in the generated project.


See the [architecture decisions](decisions.md) for the ownership rules and trade-offs this template standardizes.
