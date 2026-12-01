import pytest
from django.db import IntegrityError, transaction

from apps.users.models import User


@pytest.mark.django_db
def test_user_save_normalizes_email():
    user = User.objects.create_user(
        username="normalized-user",
        email="  Mixed.Case@Example.COM  ",
        password="test-password",
    )

    assert user.email == "mixed.case@example.com"


@pytest.mark.parametrize(
    "email",
    [
        "Mixed.Case@example.com",
        " mixed.case@example.com ",
    ],
)
@pytest.mark.django_db
def test_database_rejects_non_normalized_email_updates(email):
    """Sad path: database constraint rejects email values with non-normalized whitespace or casing."""
    user = User.objects.create_user(
        username="database-constraint-user",
        email="canonical@example.com",
        password="test-password",
    )

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.filter(pk=user.pk).update(email=email)


@pytest.mark.parametrize(
    "email",
    [
        "Mixed.Case@example.com",
        " mixed.case@example.com ",
    ],
)
@pytest.mark.django_db
def test_bulk_create_cannot_bypass_email_normalization(email):
    """Database constraints still apply when model.save() is bypassed."""
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.bulk_create(
                [
                    User(
                        username="bulk-invalid-email",
                        email=email,
                    )
                ]
            )


@pytest.mark.django_db
def test_save_with_update_fields_does_not_persist_unselected_email():
    user = User.objects.create_user(
        username="update-fields-user",
        email="original@example.com",
        password="test-password",
    )
    user.email = "Changed.Case@example.com"
    user.first_name = "Updated"

    user.save(update_fields={"first_name"})
    user.refresh_from_db()

    assert user.first_name == "Updated"
    assert user.email == "original@example.com"


@pytest.mark.django_db
def test_save_with_email_in_update_fields_normalizes_email():
    user = User.objects.create_user(
        username="update-email-user",
        email="original@example.com",
        password="test-password",
    )
    user.email = "  Changed.Case@Example.COM  "

    user.save(update_fields={"email"})
    user.refresh_from_db()

    assert user.email == "changed.case@example.com"
