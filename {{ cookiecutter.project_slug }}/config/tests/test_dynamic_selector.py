import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Q

from apps.core.selectors import DynamicSelector, InvalidFilterError, InvalidQueryOptionError

User = get_user_model()


@pytest.mark.django_db
def test_selector_without_filters_returns_all_objects():
    """Return every model instance when no filters are supplied."""
    User.objects.create_user(username="first", email="first@example.com", password="test-pass")
    User.objects.create_user(username="second", email="second@example.com", password="test-pass")

    assert DynamicSelector(User).get().count() == 2


@pytest.mark.django_db
def test_selector_validates_and_filters_nested_relations():
    """Apply lookups across many-to-many relations and validate relation lookups."""
    user = User.objects.create_user(
        username="admin", email="admin@example.com", password="test-pass"
    )
    group = Group.objects.create(name="Administrators")
    user.groups.add(group)

    queryset = DynamicSelector(User).get(
        filters={"groups__name__icontains": "admin"}
    )

    assert list(queryset) == [user]
    assert DynamicSelector(User).get(filters={"groups__isnull": True}).count() == 0


@pytest.mark.django_db
def test_selector_supports_nested_boolean_conditions_and_q_objects():
    """Combine nested AND, OR, NOT mappings and native Django Q expressions."""
    active = User.objects.create_user(
        username="active", email="active@example.com", password="test-pass", is_active=True
    )
    User.objects.create_user(
        username="inactive", email="inactive@example.com", password="test-pass", is_active=False
    )

    queryset = DynamicSelector(User).get(
        filters={
            "OR": [
                {"username": "active"},
                {"NOT": {"is_active": True}},
            ]
        }
    )
    assert set(queryset) == {active, User.objects.get(username="inactive")}
    assert DynamicSelector(User).get(filters=Q(username="active")).get() == active


@pytest.mark.django_db
def test_selector_applies_exclude_ordering_and_slicing():
    """Apply exclusions, deterministic ordering, and offset/limit slicing."""
    for username in ("charlie", "alice", "bob"):
        User.objects.create_user(
            username=username, email=f"{username}@example.com", password="test-pass"
        )

    queryset = DynamicSelector(User).get(
        exclude={"username": "bob"},
        order_by=["username"],
        offset=1,
        limit=1,
    )

    assert list(queryset.values_list("username", flat=True)) == ["charlie"]


@pytest.mark.django_db
def test_selector_prefetches_many_to_many_relations():
    """Accept Django Prefetch paths for multi-valued relations."""
    user = User.objects.create_user(
        username="member", email="member@example.com", password="test-pass"
    )
    group = Group.objects.create(name="Members")
    user.groups.add(group)

    result = DynamicSelector(User).get(prefetch_related=["groups"]).get()
    assert list(result.groups.all()) == [group]


def test_selector_rejects_unknown_fields_and_invalid_relation_optimizations():
    """Raise clear selector exceptions for invalid field and relation paths."""
    with pytest.raises(InvalidFilterError):
        DynamicSelector(User).get(filters={"profile__missing_field": "x"})

    with pytest.raises(InvalidQueryOptionError):
        DynamicSelector(User).get(select_related=["groups"])
