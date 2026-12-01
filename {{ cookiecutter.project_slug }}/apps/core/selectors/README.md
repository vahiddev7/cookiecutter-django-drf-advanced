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