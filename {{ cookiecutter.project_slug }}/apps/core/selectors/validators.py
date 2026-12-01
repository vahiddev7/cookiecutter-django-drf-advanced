from django.core.exceptions import FieldDoesNotExist
from django.db import models

from .exceptions import InvalidFilterError, InvalidQueryOptionError


def _get_model_field(model, name):
    """Return a model field by its name, primary-key alias, or database attname."""
    if name == "pk":
        return model._meta.pk

    try:
        return model._meta.get_field(name)
    except FieldDoesNotExist:
        for field in model._meta.get_fields():
            if getattr(field, "attname", None) == name:
                return field
    return None


def validate_field_path(model, path, *, allow_lookup=True):
    """Validate a Django ORM field path, including relations and lookup transforms."""
    if not isinstance(path, str) or not path or path.startswith("__") or path.endswith("__"):
        raise InvalidFilterError(f"Invalid field path: {path!r}")

    parts = path.split("__")
    current_model = model

    for index, part in enumerate(parts):
        field = _get_model_field(current_model, part)
        if field is not None:
            if field.is_relation:
                related_model = getattr(field, "related_model", None)
                if related_model is None:
                    if index != len(parts) - 1:
                        raise InvalidFilterError(f"Cannot traverse non-model relation in {path!r}.")
                    return

                remaining = parts[index + 1:]
                if remaining and len(remaining) == 1 and allow_lookup:
                    if field.get_lookup(remaining[0]) is not None:
                        return

                current_model = related_model
                continue

            remaining = parts[index + 1:]
            if not remaining:
                return
            if not allow_lookup:
                raise InvalidQueryOptionError(
                    f"{path!r} must end at a model field, not a lookup or transform."
                )

            output_field = field
            for suffix_index, suffix in enumerate(remaining):
                is_last = suffix_index == len(remaining) - 1
                lookup = output_field.get_lookup(suffix)
                if is_last and lookup is not None:
                    return

                transform = output_field.get_transform(suffix)
                if transform is not None:
                    output_field = transform(output_field)
                    continue

                raise InvalidFilterError(
                    f"Unknown lookup or transform {suffix!r} in field path {path!r}."
                )
            return

        raise InvalidFilterError(
            f"Unknown field or relation {part!r} in path {path!r} "
            f"for model {current_model._meta.label}."
        )


def validate_relation_path(model, path, *, allow_many=True):
    """Validate that a path contains only traversable model relations."""
    if not isinstance(path, str) or not path:
        raise InvalidQueryOptionError(f"Invalid relation path: {path!r}")

    current_model = model
    for part in path.split("__"):
        field = _get_model_field(current_model, part)
        if field is None or not field.is_relation:
            raise InvalidQueryOptionError(
                f"{part!r} in relation path {path!r} is not a valid relation "
                f"on {current_model._meta.label}."
            )
        if not allow_many and (field.many_to_many or field.one_to_many):
            raise InvalidQueryOptionError(
                f"Relation path {path!r} contains a multi-valued relation; "
                "use prefetch_related instead."
            )
        current_model = getattr(field, "related_model", None)
        if current_model is None:
            raise InvalidQueryOptionError(f"Cannot traverse relation path {path!r}.")

    return current_model


def validate_projection_path(model, path):
    """Validate a field path accepted by QuerySet.only() or QuerySet.defer()."""
    validate_field_path(model, path, allow_lookup=False)
