{% if cookiecutter.database_engine == "sqlserver" %}
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.authentication.serializers.refresh import SQLServerTokenRefreshSerializer
from apps.authentication.models import ConsumedRefreshToken


@pytest.mark.django_db
def test_sqlserver_refresh_replay_protection_is_database_backed():
    user = get_user_model().objects.create_user(
        username="durable-refresh-user",
        email="durable-refresh@example.com",
        password="Unique-Strong-Password-927!",
    )
    refresh = str(RefreshToken.for_user(user))

    with patch.object(
        TokenRefreshSerializer,
        "validate",
        return_value={"access": "access-token", "refresh": "rotated-token"},
    ):
        serializer = SQLServerTokenRefreshSerializer(data={"refresh": refresh})
        assert serializer.is_valid(), serializer.errors

        jti = RefreshToken(refresh)["jti"]
        record = ConsumedRefreshToken.objects.get(jti=jti)
        assert record.expires_at > record.consumed_at

        # Clearing Django's cache must not make an already-consumed token reusable.
        cache.clear()
        replay = SQLServerTokenRefreshSerializer(data={"refresh": refresh})
        with pytest.raises(InvalidToken, match="already been used"):
            replay.is_valid()


@pytest.mark.django_db
def test_sqlserver_refresh_replay_protection_removes_expired_records():
    from django.utils import timezone
    from datetime import timedelta

    ConsumedRefreshToken.objects.create(
        jti="expired-jti",
        expires_at=timezone.now() - timedelta(seconds=1),
    )
    user = get_user_model().objects.create_user(
        username="cleanup-refresh-user",
        email="cleanup-refresh@example.com",
        password="Unique-Strong-Password-927!",
    )
    refresh = str(RefreshToken.for_user(user))

    with patch.object(
        TokenRefreshSerializer,
        "validate",
        return_value={"access": "access-token", "refresh": "rotated-token"},
    ):
        serializer = SQLServerTokenRefreshSerializer(data={"refresh": refresh})
        assert serializer.is_valid(), serializer.errors

    assert not ConsumedRefreshToken.objects.filter(jti="expired-jti").exists()

{% endif %}
