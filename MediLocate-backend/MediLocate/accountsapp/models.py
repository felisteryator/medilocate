from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["role"] = self.model.Role.SYSTEM_ADMIN
        extra_fields.setdefault("is_email_verified", True)
        return super().create_superuser(
            username,
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):
    objects = UserManager()

    email = models.EmailField(unique=True)
    is_email_verified = models.BooleanField(default=False)

    class Role(models.TextChoices):
        SYSTEM_ADMIN = 'SYSTEM_ADMIN', 'System Administrator'
        HOSPITAL_ADMIN = 'HOSPITAL_ADMIN', 'Hospital Administrator'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.HOSPITAL_ADMIN
    )

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.SYSTEM_ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username