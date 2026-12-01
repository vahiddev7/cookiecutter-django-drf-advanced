import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Exists, OuterRef, Prefetch, Q

from apps.core.selectors import DynamicSelector, InvalidFilterError, InvalidQueryOptionError

User = get_user_model()


@pytest.mark.django_db
def test_selector_returns_all_objects_and_build_is_a_queryset():
    """Build a lazy QuerySet when no filters are provided."""
    user = User.objects.create_user(
        username="first", email="first@example.com", password="test-pass"
    )

    queryset = DynamicSelector(User).build()

    assert queryset.model is User
    assert list(queryset) == [user]


@pytest.mark.django_db
def test_selector_validates_nested_relation_and_transform_lookups():
    """Validate nested relation fields and Django transforms."""
    user = User.objects.create_user(
        username="admin", email="admin@example.com", password="test-pass"
    )
    group = Group.objects.create(name="Administrators")
    user.groups.add(group)

    assert list(
        DynamicSelector(User).get_queryset(
            filters={"groups__name__icontains": "admin"}
        )
    ) == [user]
    assert DynamicSelector(User).get_queryset(
        filters={"date_joined__year": user.date_joined.year}
    ).exists()


@pytest.mark.django_db
def test_selector_supports_nested_boolean_conditions_and_q_expressions():
    """Combine mapping operators, Q objects, and trusted conditional expressions."""
    active = User.objects.create_user(
        username="active", email="active@example.com", password="test-pass", is_active=True
    )
    inactive = User.objects.create_user(
        username="inactive", email="inactive@example.com", password="test-pass", is_active=False
    )
    group = Group.objects.create(name="Operators")
    active.groups.add(group)

    queryset = DynamicSelector(User).get_queryset(
        filters={"OR": [{"username": "active"}, {"NOT": {"is_active": True}}]}
    )
    assert set(queryset) == {active, inactive}

    group_membership = Group.objects.filter(user=OuterRef("pk"))
    expression_queryset = DynamicSelector(User).get_queryset(
        filters=Q(Exists(group_membership))
    )
    assert list(expression_queryset) == [active]


@pytest.mark.django_db
def test_selector_applies_exclude_ordering_and_deterministic_slicing():
    """Apply exclusions and stable ordering before slicing."""
    for username in ("charlie", "alice", "bob"):
        User.objects.create_user(
            username=username, email=f"{username}@example.com", password="test-pass"
        )

    queryset = DynamicSelector(User).get_queryset(
        exclude={"username": "bob"},
        order_by=["username"],
        offset=1,
        limit=1,
    )
    assert list(queryset.values_list("username", flat=True)) == ["charlie"]


@pytest.mark.django_db
def test_selector_rejects_unordered_slicing_and_excessive_limits():
    """Require deterministic ordering and enforce the configured result cap."""
    with pytest.raises(InvalidQueryOptionError, match="ordered"):
        DynamicSelector(User).get_queryset(limit=10)

    with pytest.raises(InvalidQueryOptionError, match="cannot exceed"):
        DynamicSelector(User).get_queryset(order_by="username", limit=1001)


@pytest.mark.django_db
def test_selector_prefetches_relations_in_a_bounded_number_of_queries(django_assert_num_queries):
    """Prefetch many-to-many relations without per-object query growth."""
    users = [
        User.objects.create_user(
            username=f"user-{index}",
            email=f"user-{index}@example.com",
            password="test-pass",
        )
        for index in range(3)
    ]
    group = Group.objects.create(name="Members")
    for user in users:
        user.groups.add(group)

    queryset = DynamicSelector(User).get_queryset(
        filters={"username__startswith": "user-"},
        prefetch_related=Prefetch("groups", queryset=Group.objects.order_by("name")),
        order_by="username",
    )

    with django_assert_num_queries(2):
        results = list(queryset)
        [list(user.groups.all()) for user in results]


def test_selector_rejects_invalid_nested_fields_and_relation_optimizations():
    """Reject unknown fields after a valid relation and invalid select-related paths."""
    with pytest.raises(InvalidFilterError, match="not_a_real_field"):
        DynamicSelector(User).get_queryset(
            filters={"groups__not_a_real_field": "x"}
        )

    with pytest.raises(InvalidQueryOptionError):
        DynamicSelector(User).get_queryset(select_related=["groups"])


def test_selector_rejects_excessive_filter_complexity():
    """Reject oversized filter mappings before handing them to Django ORM."""
    filters = {"OR": [{"username": f"user-{index}"} for index in range(101)]}
    with pytest.raises(InvalidFilterError, match="more than 100"):
        DynamicSelector(User).get_queryset(filters=filters)
