from collections.abc import Mapping
from typing import Optional

from django.db import models
from django.db.models import Prefetch, Q, QuerySet

from .exceptions import InvalidFilterError, InvalidQueryOptionError
from .validators import (
    validate_field_path,
    validate_projection_path,
    validate_relation_path,
)


class DynamicSelector:
    """Build validated, composable Django QuerySets for any model."""

    LOGICAL_OPERATORS = {"AND", "OR", "NOT"}

    def __init__(self, model, queryset=None):
        """Initialize the selector with a model and an optional base QuerySet."""
        if not isinstance(model, type) or not issubclass(model, models.Model):
            raise TypeError("model must be a Django model class.")
        if queryset is not None and not isinstance(queryset, QuerySet):
            raise TypeError("queryset must be a Django QuerySet.")
        if queryset is not None and queryset.model is not model:
            raise ValueError("queryset.model must match the supplied model.")

        self.model = model
        self.queryset = queryset if queryset is not None else model._default_manager.all()

    def get(
        self,
        *,
        filters=None,
        exclude=None,
        order_by=None,
        select_related=None,
        prefetch_related=None,
        only=None,
        defer=None,
        distinct=False,
        limit=None,
        offset=0,
    ):
        """Return a lazily evaluated QuerySet with validated filters and optimizations."""
        queryset = self.queryset.all()

        if filters is not None:
            queryset = queryset.filter(self._build_condition(filters))
        if exclude is not None:
            queryset = queryset.exclude(self._build_condition(exclude))

        if order_by is not None:
            ordering = self._normalize_string_sequence(order_by, "order_by")
            for item in ordering:
                field_path = item[1:] if item.startswith("-") else item
                if field_path == "?":
                    continue
                validate_field_path(self.model, field_path, allow_lookup=False)
            queryset = queryset.order_by(*ordering)

        if select_related:
            relations = self._normalize_string_sequence(select_related, "select_related")
            for relation in relations:
                validate_relation_path(self.model, relation, allow_many=False)
            queryset = queryset.select_related(*relations)

        if prefetch_related:
            lookups = self._normalize_prefetch(prefetch_related)
            for lookup in lookups:
                if isinstance(lookup, str):
                    validate_relation_path(self.model, lookup)
                elif isinstance(lookup, Prefetch):
                    validate_relation_path(self.model, lookup.prefetch_through)
                else:
                    raise InvalidQueryOptionError(
                        "prefetch_related items must be relation paths or Prefetch objects."
                    )
            queryset = queryset.prefetch_related(*lookups)

        if only is not None:
            fields = self._normalize_string_sequence(only, "only")
            for field in fields:
                validate_projection_path(self.model, field)
            queryset = queryset.only(*fields)

        if defer is not None:
            fields = self._normalize_string_sequence(defer, "defer")
            for field in fields:
                validate_projection_path(self.model, field)
            queryset = queryset.defer(*fields)

        if distinct:
            if distinct is True:
                queryset = queryset.distinct()
            elif isinstance(distinct, (list, tuple)):
                fields = self._normalize_string_sequence(distinct, "distinct")
                for field in fields:
                    validate_field_path(self.model, field, allow_lookup=False)
                queryset = queryset.distinct(*fields)
            else:
                raise InvalidQueryOptionError("distinct must be a boolean or a sequence of fields.")

        self._validate_slice(limit, "limit", allow_none=True)
        self._validate_slice(offset, "offset", allow_none=False)
        if limit is not None:
            queryset = queryset[offset:offset + limit]
        elif offset:
            queryset = queryset[offset:]

        return queryset

    def _build_condition(self, condition):
        """Convert a mapping or Q object into a validated Django Q expression."""
        if isinstance(condition, Q):
            self._validate_q(condition)
            return condition
        if not isinstance(condition, Mapping):
            raise InvalidFilterError("Filters must be a mapping or a Django Q object.")

        result = Q()
        ordinary = {}
        for key, value in condition.items():
            operator = key.upper() if isinstance(key, str) else key
            if operator in self.LOGICAL_OPERATORS:
                if operator == "NOT":
                    result &= ~self._build_condition(value)
                    continue
                if not isinstance(value, (list, tuple)) or not value:
                    raise InvalidFilterError(f"{operator} expects a non-empty list or tuple.")
                children = [self._build_condition(item) for item in value]
                combined = children[0]
                for child in children[1:]:
                    combined = combined | child if operator == "OR" else combined & child
                result &= combined
            else:
                ordinary[key] = value

        for lookup in ordinary:
            validate_field_path(self.model, lookup)
        if ordinary:
            result &= Q(**ordinary)
        return result

    def _validate_q(self, expression):
        """Validate every lookup nested inside a Django Q expression."""
        for child in expression.children:
            if isinstance(child, Q):
                self._validate_q(child)
            elif isinstance(child, tuple) and len(child) == 2:
                validate_field_path(self.model, child[0])
            else:
                raise InvalidFilterError(f"Unsupported Q expression child: {child!r}")

    @staticmethod
    def _normalize_string_sequence(value, option):
        """Normalize a string or sequence of strings and reject invalid option values."""
        if isinstance(value, str):
            values = [value]
        elif isinstance(value, (list, tuple)):
            values = list(value)
        else:
            raise InvalidQueryOptionError(f"{option} must be a string or a sequence of strings.")
        if not all(isinstance(item, str) and item for item in values):
            raise InvalidQueryOptionError(f"{option} must contain only non-empty strings.")
        return values

    @staticmethod
    def _normalize_prefetch(value):
        """Normalize prefetch lookups while preserving Django Prefetch objects."""
        if isinstance(value, (str, Prefetch)):
            return [value]
        if isinstance(value, (list, tuple)):
            return list(value)
        raise InvalidQueryOptionError(
            "prefetch_related must be a relation path, Prefetch object, or a sequence."
        )

    @staticmethod
    def _validate_slice(value, option, *, allow_none):
        """Ensure limit and offset are non-negative integers."""
        if value is None and allow_none:
            return
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise InvalidQueryOptionError(f"{option} must be a non-negative integer.")
