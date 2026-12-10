from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "MediLocate",
            {
                "fields": ("role", "is_email_verified"),
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "email",
                    "usable_password",
                    "password1",
                    "password2",
                ),
            },
        ),
        (
            "MediLocate",
            {
                "fields": ("role", "is_email_verified"),
            },
        ),
    )

    list_display = (
        "username",
        "email",
        "role",
        "is_email_verified",
        "is_staff",
        "is_active",
    )
    list_filter = (
        "role",
        "is_email_verified",
        "is_staff",
        "is_active",
    )