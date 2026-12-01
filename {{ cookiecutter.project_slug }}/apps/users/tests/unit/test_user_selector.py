import pytest

from apps.users.models import User
from apps.users.selectors import get_user_by_id


@pytest.mark.django_db
def test_get_user_by_id_returns_the_matching_user():
    """Return the user matching the requested primary key."""
    user = User.objects.create_user(
        username="selector-user",
        email="selector@example.com",
        password="test-pass",
    )

    assert get_user_by_id(user.pk) == user


@pytest.mark.django_db
def test_get_user_by_id_respects_a_pre_filtered_queryset():
    """Keep caller-provided visibility constraints when selecting a user."""
    user = User.objects.create_user(
        username="visible",
        email="visible@example.com",
        password="test-pass",
    )
    User.objects.create_user(
        username="hidden",
        email="hidden@example.com",
        password="test-pass",
    )

    queryset = User.objects.filter(username="visible")
    assert get_user_by_id(user.pk, queryset=queryset) == user

    with pytest.raises(User.DoesNotExist):
        get_user_by_id(user.pk + 1, queryset=queryset)


@pytest.mark.django_db
def test_get_user_by_id_raises_does_not_exist_for_unknown_user():
    """Preserve Django's DoesNotExist behavior for missing records."""
    with pytest.raises(User.DoesNotExist):
        get_user_by_id(999999)


@pytest.mark.parametrize("invalid_id", [True, False, "1", None, 1.5])
def test_get_user_by_id_rejects_non_integer_identifiers(invalid_id):
    """Reject identifiers that do not match the user primary-key contract."""
    with pytest.raises(TypeError, match="user_id must be an integer"):
        get_user_by_id(invalid_id)
