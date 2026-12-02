from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from apps.authentication.exceptions import InvalidCredentialsError
from apps.authentication.services.login import authenticate_user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        try:
            user = authenticate_user(
                username=attrs["username"],
                password=attrs["password"],
                request=self.context.get("request"),
            )
        except InvalidCredentialsError as exc:
            raise AuthenticationFailed(str(exc)) from exc
        refresh = RefreshToken.for_user(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }
