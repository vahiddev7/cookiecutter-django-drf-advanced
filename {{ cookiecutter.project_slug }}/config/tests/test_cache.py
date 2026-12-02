import pytest
from django.conf import settings
from django.core.cache import cache


{% if cookiecutter.use_drf == "y" %}
def test_default_cache_is_database_backed():
    assert settings.CACHES["default"]["BACKEND"] == (
        "django.core.cache.backends.db.DatabaseCache"
    )
    assert settings.CACHES["default"]["LOCATION"] == "django_cache"
{% else %}
def test_default_cache_is_local_memory_without_drf():
    assert settings.CACHES["default"]["BACKEND"] == (
        "django.core.cache.backends.locmem.LocMemCache"
    )
{% endif %}


@pytest.mark.django_db
def test_default_cache_supports_cache_operations():
    cache.set("cache-smoke-test", "available", timeout=30)

    assert cache.get("cache-smoke-test") == "available"
