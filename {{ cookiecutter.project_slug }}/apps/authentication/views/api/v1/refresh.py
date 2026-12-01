from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenRefreshView

{% if cookiecutter.database_engine == "sqlserver" %}
from apps.authentication.serializers.refresh import SQLServerTokenRefreshSerializer
{% endif %}


class RefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "refresh"
    {% if cookiecutter.database_engine == "sqlserver" %}
    serializer_class = SQLServerTokenRefreshSerializer
    {% endif %}
