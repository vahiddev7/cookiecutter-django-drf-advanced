from rest_framework.permissions import AllowAny\nfrom rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenRefreshView


class RefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "refresh"
