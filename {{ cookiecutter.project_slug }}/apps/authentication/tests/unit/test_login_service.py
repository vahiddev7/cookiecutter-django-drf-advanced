import pytest

from apps.authentication.exceptions import InvalidCredentialsError
from apps.authentication.services.login import authenticate_user


@pytest.mark.django_db
def test_authenticate_user_raises_application_exception_for_invalid_credentials():
    with pytest.raises(InvalidCredentialsError, match="Invalid username or password"):
        authenticate_user(username="missing-user", password="wrong-password")
