"""SQL Server refresh-token replay protection without SimpleJWT blacklist migrations."""

from datetime import datetime, timezone as datetime_timezone

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings

from apps.authentication.models import ConsumedRefreshToken


class SQLServerTokenRefreshSerializer(TokenRefreshSerializer):
    """Rotate refresh tokens and atomically consume each previous JTI once.

    SQL Server projects use a dedicated database table instead of Django's cache.
    The unique JTI constraint makes consumption safe across workers and survives
    cache eviction/restarts. Expired rows are opportunistically cleaned up.
    """

    def validate(self, attrs):
        try:
            refresh = self.token_class(attrs["refresh"])
        except TokenError as exc:
            raise InvalidToken(str(exc)) from exc

        jti = refresh[api_settings.JTI_CLAIM]
        expires_at = int(refresh["exp"])
        remaining_seconds = expires_at - int(timezone.now().timestamp())
        if remaining_seconds <= 0:
            raise InvalidToken("Refresh token has expired.")

        now = timezone.now()
        expiry = datetime.fromtimestamp(expires_at, tz=datetime_timezone.utc)

        try:
            with transaction.atomic():
                # Keep the table bounded even when no external cleanup scheduler exists.
                ConsumedRefreshToken.objects.filter(expires_at__lte=now).delete()
                ConsumedRefreshToken.objects.create(jti=jti, expires_at=expiry)
                # If normal SimpleJWT validation fails, the transaction rolls back
                # the JTI insert so a valid token is not permanently consumed.
                return super().validate(attrs)
        except IntegrityError as exc:
            raise InvalidToken("Refresh token has already been used.") from exc
