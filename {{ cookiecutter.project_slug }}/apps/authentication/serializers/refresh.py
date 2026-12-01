"""SQL Server refresh-token replay protection without SimpleJWT blacklist migrations."""

from django.core.cache import cache
from django.utils import timezone
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer


class SQLServerTokenRefreshSerializer(TokenRefreshSerializer):
    """Rotate refresh tokens and atomically consume each previous JTI once.

    SQL Server projects use Django's shared database cache for the consumed-JTI
    marker because the upstream SimpleJWT blacklist migration is not supported
    by the selected mssql-django backend. The cache key expires with the token.
    """

    def validate(self, attrs):
        try:
            refresh = self.token_class(attrs["refresh"])
        except TokenError as exc:
            raise InvalidToken(str(exc)) from exc

        jti = refresh[self.token_class.jti_claim] if hasattr(self.token_class, "jti_claim") else refresh["jti"]
        expires_at = int(refresh["exp"])
        remaining_seconds = expires_at - int(timezone.now().timestamp())
        if remaining_seconds <= 0:
            raise InvalidToken("Refresh token has expired.")

        consumed_key = f"jwt:refresh:consumed:{jti}"
        if not cache.add(consumed_key, "1", timeout=remaining_seconds):
            raise InvalidToken("Refresh token has already been used.")

        try:
            return super().validate(attrs)
        except Exception:
            # Do not burn a valid token if the normal refresh validation fails.
            cache.delete(consumed_key)
            raise
