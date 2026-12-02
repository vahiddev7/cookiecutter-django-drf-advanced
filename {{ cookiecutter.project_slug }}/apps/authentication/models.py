{% if cookiecutter.database_engine == "sqlserver" %}
from django.db import models


class ConsumedRefreshToken(models.Model):
    """Persist consumed JWT IDs so refresh-token replay protection is durable."""

    jti = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "consumed_refresh_tokens"
        verbose_name = "consumed refresh token"
        verbose_name_plural = "consumed refresh tokens"

    def __str__(self):
        return self.jti
{% endif %}
