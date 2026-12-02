from django.contrib.auth import authenticate

from apps.authentication.exceptions import InvalidCredentialsError


def authenticate_user(*, username: str, password: str, request=None):
    """Authenticate credentials using Django's configured authentication backends."""
    user = authenticate(request=request, username=username, password=password)
    if user is None:
        raise InvalidCredentialsError("Invalid username or password.")
    return user
