from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.expressions import RawSQL
from django.db.models.functions import Collate, Lower, Trim


class User(AbstractUser):
    email = models.EmailField(unique=True, verbose_name="email address")

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    {% if cookiecutter.database_engine == "mysql" %}
                    email=Collate(Lower(Trim("email")), "utf8mb4_bin"),
                    {% elif cookiecutter.database_engine == "sqlserver" %}
                    RawSQL(
                        "CONVERT(varbinary(max), [email]) = CONVERT(varbinary(max), LOWER(LTRIM(RTRIM([email]))))",
                        params=[],
                        output_field=models.BooleanField(),
                    ),
                    {% else %}
                    email=Lower(Trim("email")),
                    {% endif %}
                ),
                name="users_email_normalized",
            )
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)
