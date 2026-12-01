import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import connection, models
from django.db.models import Exists, OuterRef, Prefetch, Q

from apps.core.selectors import DynamicSelector, InvalidFilterError, InvalidQueryOptionError

User = get_user_model()


class SelectorParent(models.Model):
    """Temporary model used to exercise reverse relation validation."""

    name = models.CharField(max_length=50)

    class Meta:
        app_label = "core"
        db_table = "selector_test_parent"


class SelectorChild(models.Model):
    """Temporary reverse foreign-key relation for selector tests."""

    parent = models.ForeignKey(
        SelectorParent,
        related_name="children",
        on_delete=models.CASCADE,
    )
    name = models.CharField(max_length=50)

    class Meta:
        app_label = "core"
        db_table = "selector_test_child"


class SelectorProfile(models.Model):
    """Temporary reverse one-to-one relation for selector tests."""

    parent = models.OneToOneField(
        SelectorParent,
        related_name="profile",
        on_delete=models.CASCADE,
    )
    nickname = models.CharField(max_length=50)

    class Meta:
        app_label = "core"
        db_table = "selector_test_profile"


@pytest.fixture
def selector_related_models(db):
    """Create temporary relation models without adding permanent migrations."""
    with connection.schema_editor() as schema_editor:
        schema_editor.create_model(SelectorParent)
        schema_editor.create_model(SelectorChild)
        schema_editor.create_model(SelectorProfile)

    yield

    with connection.schema_editor() as schema_editor:
        schema_editor.delete_model(SelectorProfile)
        schema_editor.delete_model(SelectorChild)
        schema_editor.delete_model(SelectorParent)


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



@pytest.mark.django_db
def test_selector_traverses_reverse_foreign_key_and_one_to_one(selector_related_models):
    """Validate and filter across reverse FK and reverse OneToOne relations."""
    parent = SelectorParent.objects.create(name="parent")
    SelectorChild.objects.create(parent=parent, name="child")
    SelectorProfile.objects.create(parent=parent, nickname="profile")

    assert list(
        DynamicSelector(SelectorParent).get_queryset(
            filters={"children__name": "child"}
        )
    ) == [parent]
    assert list(
        DynamicSelector(SelectorParent).get_queryset(
            filters={"profile__nickname": "profile"}
        )
    ) == [parent]


@pytest.mark.django_db
def test_selector_traverses_a_deep_many_to_many_path():
    """Validate a many-to-many relation followed by a foreign-key relation."""
    group = Group.objects.create(name="Deep relation")
    content_type = ContentType.objects.get_for_model(User)
    permission = Permission.objects.create(
        name="Selector test permission",
        codename="selector_test_permission",
        content_type=content_type,
    )
    group.permissions.add(permission)

    assert DynamicSelector(Group).get_queryset(
        filters={"permissions__content_type__app_label": "users"}
    ).filter(pk=group.pk).exists()


@pytest.mark.django_db
def test_selector_supports_only_defer_and_distinct(django_assert_num_queries):
    """Apply field projection and remove duplicates introduced by multi-valued joins."""
    user = User.objects.create_user(
        username="projected", email="projected@example.com", password="test-pass"
    )
    first = Group.objects.create(name="First")
    second = Group.objects.create(name="Second")
    user.groups.add(first, second)

    projected = DynamicSelector(User).get_queryset(
        filters={"username": "projected"},
        only=["id", "username"],
        order_by="username",
    ).get()
    with django_assert_num_queries(1):
        assert projected.email == "projected@example.com"

    deferred = DynamicSelector(User).get_queryset(
        filters={"username": "projected"},
        defer=["email"],
        order_by="username",
    ).get()
    with django_assert_num_queries(1):
        assert deferred.email == "projected@example.com"

    duplicated = DynamicSelector(User).get_queryset(
        filters={"groups__name__in": ["First", "Second"]},
        order_by="username",
    )
    distinct = DynamicSelector(User).get_queryset(
        filters={"groups__name__in": ["First", "Second"]},
        order_by="username",
        distinct=True,
    )
    assert list(duplicated).count(user) == 2
    assert list(distinct).count(user) == 1


def test_selector_rejects_prefetch_querysets_for_the_wrong_model():
    """Reject custom Prefetch querysets that cannot serve the requested relation."""
    invalid_prefetch = Prefetch("groups", queryset=User.objects.all())

    with pytest.raises(InvalidQueryOptionError, match="target relation model"):
        DynamicSelector(User).get_queryset(prefetch_related=invalid_prefetch)


def test_selector_bounds_in_lookup_values_for_mappings_and_q_objects():
    """Reject oversized IN lists regardless of the filter input representation."""
    values = list(range(DynamicSelector.MAX_IN_VALUES + 1))

    with pytest.raises(InvalidFilterError, match="IN lookups"):
        DynamicSelector(User).get_queryset(filters={"id__in": values})

    with pytest.raises(InvalidFilterError, match="IN lookups"):
        DynamicSelector(User).get_queryset(filters=Q(id__in=values))


def test_selector_bounds_offset_and_relation_option_count():
    """Bound offsets and the number of relation optimization paths."""
    with pytest.raises(InvalidQueryOptionError, match="offset cannot exceed"):
        DynamicSelector(User).get_queryset(order_by="username", offset=100001)

    with pytest.raises(InvalidQueryOptionError, match="select_related cannot contain"):
        DynamicSelector(User).get_queryset(select_related=["id"] * 21)
