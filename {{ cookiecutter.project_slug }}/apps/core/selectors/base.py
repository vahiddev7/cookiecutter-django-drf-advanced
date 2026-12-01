from collections.abc import Mapping
from django.db import models
from django.db.models import Prefetch, Q, QuerySet
from django.db.models.expressions import BaseExpression

from .exceptions import InvalidFilterError, InvalidQueryOptionError
from .validators import (
    validate_field_path,
    validate_projection_path,
    validate_relation_path,
)


class DynamicSelector:
    """Build validated, bounded, composable Django QuerySets for a model."""

    LOGICAL_OPERATORS = {"AND", "OR", "NOT"}
    MAX_FILTERS = 100
    MAX_CONDITION_DEPTH = 10
    MAX_RELATION_DEPTH = 5
    MAX_QUERY_OPTIONS = 20
    MAX_IN_VALUES = 1000
    MAX_LIMIT = 1000
    MAX_OFFSET = 100000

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

    def get_queryset(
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
        """Return a lazy QuerySet after validating paths and bounding query complexity."""
        queryset = self.queryset.all()

        if filters is not None:
            queryset = queryset.filter(self._build_condition(filters))
        if exclude is not None:
            queryset = queryset.exclude(self._build_condition(exclude))

        if order_by is not None:
            ordering = self._normalize_string_sequence(order_by, "order_by")
            self._validate_option_count(ordering, "order_by")
            for item in ordering:
                field_path = item[1:] if item.startswith("-") else item
                if field_path == "?":
                    continue
                self._validate_path_depth(field_path, "order_by")
                validate_field_path(self.model, field_path, allow_lookup=False)
            queryset = queryset.order_by(*ordering)

        if select_related is not None:
            relations = self._normalize_string_sequence(select_related, "select_related")
            self._validate_option_count(relations, "select_related")
            for relation in relations:
                self._validate_path_depth(relation, "select_related")
                validate_relation_path(self.model, relation, allow_many=False)
            if relations:
                queryset = queryset.select_related(*relations)

        if prefetch_related is not None:
            lookups = self._normalize_prefetch(prefetch_related)
            self._validate_option_count(lookups, "prefetch_related")
            for lookup in lookups:
                if isinstance(lookup, str):
                    self._validate_path_depth(lookup, "prefetch_related")
                    validate_relation_path(self.model, lookup)
                elif isinstance(lookup, Prefetch):
                    self._validate_path_depth(lookup.prefetch_through, "prefetch_related")
                    related_model = validate_relation_path(
                        self.model, lookup.prefetch_through
                    )
                    if (
                        lookup.queryset is not None
                        and lookup.queryset.model is not related_model
                    ):
                        raise InvalidQueryOptionError(
                            "Prefetch queryset model must match the target relation model."
                        )
                else:
                    raise InvalidQueryOptionError(
                        "prefetch_related items must be relation paths or Prefetch objects."
                    )
            if lookups:
                queryset = queryset.prefetch_related(*lookups)

        if only is not None:
            fields = self._normalize_string_sequence(only, "only")
            self._validate_option_count(fields, "only")
            for field in fields:
                self._validate_path_depth(field, "only")
                validate_projection_path(self.model, field)
            if fields:
                queryset = queryset.only(*fields)

        if defer is not None:
            fields = self._normalize_string_sequence(defer, "defer")
            self._validate_option_count(fields, "defer")
            for field in fields:
                self._validate_path_depth(field, "defer")
                validate_projection_path(self.model, field)
            if fields:
                queryset = queryset.defer(*fields)

        if distinct is True:
            queryset = queryset.distinct()
        elif isinstance(distinct, (list, tuple)):
            fields = self._normalize_string_sequence(distinct, "distinct")
            self._validate_option_count(fields, "distinct")
            if not fields:
                raise InvalidQueryOptionError("distinct field sequence cannot be empty.")
            for field in fields:
                self._validate_path_depth(field, "distinct")
                validate_field_path(self.model, field, allow_lookup=False)
            queryset = queryset.distinct(*fields)
        elif distinct is not False:
            raise InvalidQueryOptionError("distinct must be a boolean or a non-empty sequence of fields.")

        self._validate_slice(limit, "limit", allow_none=True)
        self._validate_slice(offset, "offset", allow_none=False)
        if limit is not None and limit > self.MAX_LIMIT:
            raise InvalidQueryOptionError(f"limit cannot exceed {self.MAX_LIMIT}.")
        if offset > self.MAX_OFFSET:
            raise InvalidQueryOptionError(f"offset cannot exceed {self.MAX_OFFSET}.")
        if limit is not None or offset:
            if not queryset.ordered:
                raise InvalidQueryOptionError(
                    "Slicing requires an ordered QuerySet for deterministic results."
                )
            ordering = list(queryset.query.order_by)
            if not ordering and queryset.query.default_ordering:
                ordering = list(queryset.model._meta.ordering)
            if any(item == "?" for item in ordering):
                raise InvalidQueryOptionError(
                    "Random ordering cannot be combined with deterministic slicing."
                )
            primary_key_names = {
                "pk",
                queryset.model._meta.pk.name,
                queryset.model._meta.pk.attname,
            }
            has_primary_key_ordering = any(
                isinstance(item, str) and item.lstrip("-") in primary_key_names
                for item in ordering
            )
            if not has_primary_key_ordering:
                ordering.append("pk")
            queryset = queryset.order_by(*ordering)

        if limit is not None:
            queryset = queryset[offset:offset + limit]
        elif offset:
            queryset = queryset[offset:]

        return queryset

    def build(self, **options):
        """Alias for get_queryset(), emphasizing that the result is a lazy QuerySet."""
        return self.get_queryset(**options)

    def get(self, **options):
        """Deprecated compatibility alias; use get_queryset() or build() instead."""
        return self.get_queryset(**options)

    def _build_condition(self, condition, *, depth=0, budget=None):
        """Convert a mapping or trusted Django Q expression into a validated Q tree."""
        if budget is None:
            budget = [0]
        if depth > self.MAX_CONDITION_DEPTH:
            raise InvalidFilterError(
                f"Condition nesting cannot exceed {self.MAX_CONDITION_DEPTH} levels."
            )

        if isinstance(condition, Q):
            self._validate_q(condition, depth=depth, budget=budget)
            return condition
        if not isinstance(condition, Mapping):
            raise InvalidFilterError("Filters must be a mapping or a Django Q object.")

        result = Q()
        ordinary = {}
        for key, value in condition.items():
            budget[0] += 1
            if budget[0] > self.MAX_FILTERS:
                raise InvalidFilterError(f"A condition cannot contain more than {self.MAX_FILTERS} entries.")
            if not isinstance(key, str) or not key:
                raise InvalidFilterError("Filter keys must be non-empty strings.")

            operator = key.upper()
            if operator in self.LOGICAL_OPERATORS:
                if operator == "NOT":
                    result &= ~self._build_condition(value, depth=depth + 1, budget=budget)
                    continue
                if not isinstance(value, (list, tuple)) or not value:
                    raise InvalidFilterError(f"{operator} expects a non-empty list or tuple.")
                children = [
                    self._build_condition(item, depth=depth + 1, budget=budget)
                    for item in value
                ]
                combined = children[0]
                for child in children[1:]:
                    combined = child | combined if operator == "OR" else child & combined
                result &= combined
            else:
                self._validate_path_depth(key, "filter")
                validate_field_path(self.model, key)
                ordinary[key] = value

        for lookup, value in ordinary.items():
            if (
                lookup.split("__")[-1] == "in"
                and isinstance(value, (list, tuple, set, frozenset))
                and len(value) > self.MAX_IN_VALUES
            ):
                raise InvalidFilterError(
                    f"IN lookups cannot contain more than {self.MAX_IN_VALUES} values."
                )
        if ordinary:
            result &= Q(**ordinary)
        return result

    def _validate_q(self, expression, *, depth=0, budget=None):
        """Validate lookup keys in Q trees; Django expressions are trusted Python inputs."""
        if budget is None:
            budget = [0]
        if depth > self.MAX_CONDITION_DEPTH:
            raise InvalidFilterError(
                f"Condition nesting cannot exceed {self.MAX_CONDITION_DEPTH} levels."
            )
        for child in expression.children:
            budget[0] += 1
            if budget[0] > self.MAX_FILTERS:
                raise InvalidFilterError(f"A condition cannot contain more than {self.MAX_FILTERS} entries.")
            if isinstance(child, Q):
                self._validate_q(child, depth=depth + 1, budget=budget)
            elif isinstance(child, tuple) and len(child) == 2 and isinstance(child[0], str):
                self._validate_path_depth(child[0], "filter")
                validate_field_path(self.model, child[0])
                value = child[1]
                if (
                    child[0].split("__")[-1] == "in"
                    and isinstance(value, (list, tuple, set, frozenset))
                    and len(value) > self.MAX_IN_VALUES
                ):
                    raise InvalidFilterError(
                        f"IN lookups cannot contain more than {self.MAX_IN_VALUES} values."
                    )
            elif isinstance(child, BaseExpression):
                # Expressions may contain correlated subqueries and references whose
                # field scope is not this model. They must be constructed by trusted code.
                continue
            else:
                raise InvalidFilterError(f"Unsupported Q expression child: {child!r}")

    def _validate_path_depth(self, path, option):
        """Reject excessively deep ORM paths before Django builds a SQL query."""
        if len(path.split("__")) > self.MAX_RELATION_DEPTH + 1:
            raise InvalidQueryOptionError(
                f"{option} paths cannot exceed {self.MAX_RELATION_DEPTH} relation traversals."
            )

    def _validate_option_count(self, values, option):
        """Limit the number of query optimization paths supplied in one call."""
        if len(values) > self.MAX_QUERY_OPTIONS:
            raise InvalidQueryOptionError(
                f"{option} cannot contain more than {self.MAX_QUERY_OPTIONS} entries."
            )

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
