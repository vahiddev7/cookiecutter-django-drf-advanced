from django.db import migrations

{% if cookiecutter.database_engine == "sqlserver" %}
from django.db import models
{% endif %}


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    {% if cookiecutter.database_engine == "sqlserver" %}
    operations = [
        migrations.CreateModel(
            name="ConsumedRefreshToken",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("jti", models.CharField(max_length=255, unique=True)),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("consumed_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "db_table": "consumed_refresh_tokens",
                "verbose_name": "consumed refresh token",
                "verbose_name_plural": "consumed refresh tokens",
            },
        ),
    ]
    {% else %}
    operations = []
    {% endif %}
