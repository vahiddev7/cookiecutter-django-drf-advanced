from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ConsumedRefreshToken(models.Model):
    id = models.BigAutoField(primary_key=True)
    """Persist consumed JWT IDs so refresh-token replay protection survives cache eviction."""

    jti = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "consumed_refresh_tokens"
        verbose_name = "consumed refresh token"
        verbose_name_plural = "consumed refresh tokens"

    def __str__(self):
        return self.jti
