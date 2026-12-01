from django.db.models import QuerySet

from apps.users.models import User


def get_user_by_id(
    user_id: int,
    *,
    queryset: QuerySet[User] | None = None,
) -> User:
    """Return a user by primary key from the supplied or default queryset.

    Args:
        user_id: Integer primary key of the requested user.
        queryset: Optional pre-filtered queryset, useful for tenant or visibility
            constraints. When omitted, the user's default manager is used.

    Returns:
        The matching user instance.

    Raises:
        TypeError: If user_id is not an integer (booleans are rejected).
        User.DoesNotExist: If no visible user matches user_id.
        User.MultipleObjectsReturned: If the supplied queryset returns duplicates.
    """
    if isinstance(user_id, bool) or not isinstance(user_id, int):
        raise TypeError("user_id must be an integer.")

    base_queryset = queryset if queryset is not None else User._default_manager.all()
    if not isinstance(base_queryset, QuerySet) or base_queryset.model is not User:
        raise TypeError("queryset must be a QuerySet for the User model.")

    return base_queryset.get(pk=user_id)
