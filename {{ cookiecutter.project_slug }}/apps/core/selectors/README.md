# Dynamic selectors

`DynamicSelector` builds a lazy Django `QuerySet` for any model. It validates
field paths, relation traversals, lookups, and query optimization paths before
passing them to the ORM.

## Basic usage

```python
from apps.core.selectors import DynamicSelector
from apps.users.models.user import User

users = DynamicSelector(User).get_queryset(
    filters={"is_active": True, "email__icontains": "@example.com"},
    exclude={"is_staff": True},
    order_by=["-date_joined", "username"],
    limit=20,
    offset=0,
)
```

With no filters, all objects from the model's default manager are returned:

```python
users = DynamicSelector(User).build()
```

## Related fields and boolean conditions

Use Django's standard double-underscore syntax for related fields, lookups,
and transforms:

```python
users = DynamicSelector(User).get(
    filters={
        "profile__city__name__icontains": "Milan",
        "groups__name__in": ["Editors", "Administrators"],
    },
    distinct=True,
)
```

Nested `AND`, `OR`, and `NOT` mappings are also supported. Native Django
`Q` expressions can be passed directly as well:

```python
users = DynamicSelector(User).get(
    filters={
        "OR": [
            {"is_staff": True},
            {"NOT": {"is_active": True}},
        ]
    }
)
```

## Query optimization

Pass `select_related` for single-valued relations and `prefetch_related` for
many-valued relations. Django `Prefetch` objects are supported:

```python
from django.db.models import Prefetch

users = DynamicSelector(User).get(
    select_related=["profile"],
    prefetch_related=["groups"],
    only=["id", "username", "profile__id"],
)
```

The selector deliberately does not guess which relations should be loaded.
Choose related loading based on how the returned objects will be used. Also
remember that accessing deferred fields can trigger additional queries.
`distinct=True` is available for joins that can duplicate base rows; it is
not enabled automatically because it can add database work and has backend-
specific behavior when field names are supplied.

## Supported options

- `filters` and `exclude`: mappings with Django lookup syntax, nested boolean
  mappings, or Django `Q` objects. Expressions inside `Q` are trusted Python inputs, not user-supplied filter data.
- `order_by`: one field path or a sequence of field paths; prefix with `-`
  for descending order. Django's `?` random ordering is passed through.
- `select_related`: validated single-valued relation paths.
- `prefetch_related`: validated relation paths or Django `Prefetch` objects.
- `only` and `defer`: validated field projection paths.
- `distinct`: a boolean or a sequence of distinct field paths.
- `limit` and `offset`: non-negative integer slicing options.

The returned value is always a lazy `QuerySet`, so callers can further filter,
annotate, paginate, or evaluate it. The selector does not implement
authorization: apply tenant/user visibility constraints in the calling
application's selector or service before exposing results.

Validation checks ORM metadata and registered lookups; it cannot guarantee
that a particular database backend supports every lookup or `distinct(field)`
combination. Database execution errors remain Django/database errors.
\n\n`get_queryset()` and `build()` are the preferred entry points. `get()` remains as a compatibility alias, but is intentionally not named as the primary API because it does not retrieve a single model instance.\n

## When not to use DynamicSelector

Treat this class as an optional utility for trusted, genuinely dynamic query requirements—not as the default way to query every model. For ordinary application reads, prefer a small, named selector using the Django ORM:

```python
def get_active_users():
    return User.objects.filter(is_active=True)
```

A named selector makes visibility rules, tenant scoping, annotations, and business intent explicit. Do not pass request dictionaries directly into DynamicSelector; translate external input through an allow-listed API filter or serializer first. Native Q expressions and Prefetch objects are trusted Python inputs and must never be constructed from untrusted input.

Keep this utility only where its validation and dynamic composition provide measurable value. Do not add new options without a concrete use case, a documented backend compatibility decision, and focused regression tests.
