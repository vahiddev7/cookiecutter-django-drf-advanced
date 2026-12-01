"""Shared pytest fixtures for generated-project integration tests."""

import pytest
from django.core.management import call_command


@pytest.fixture(scope="session", autouse=True)
def create_database_cache_table(django_db_setup, django_db_blocker):
    """Create the DatabaseCache table in pytest's isolated test database."""
    with django_db_blocker.unblock():
        call_command("createcachetable", "django_cache", verbosity=0)
