from django.db.models import Q
from rest_framework.permissions import BasePermission, SAFE_METHODS

from accountsapp.models import User
from .models import Hospital


class HospitalProfilePermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method == "POST":
            return False
        return user.role in (User.Role.HOSPITAL_ADMIN, User.Role.SYSTEM_ADMIN)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        user = request.user
        return bool(
            user.is_authenticated
            and (
                user.role == User.Role.SYSTEM_ADMIN
                or obj.admin_id == user.id
            )
        )


class HospitalCapabilityPermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role
            in (User.Role.HOSPITAL_ADMIN, User.Role.SYSTEM_ADMIN)
        )

    def has_object_permission(self, request, view, obj):
        hospital = obj.hospital
        if request.method in SAFE_METHODS:
            return bool(hospital.is_active and hospital.is_verified) or (
                request.user.is_authenticated
                and (
                    request.user.role == User.Role.SYSTEM_ADMIN
                    or hospital.admin_id == request.user.id
                )
            )

        user = request.user
        return bool(
            user.is_authenticated
            and (
                user.role == User.Role.SYSTEM_ADMIN
                or hospital.admin_id == user.id
            )
        )


def visible_hospitals_for(user):
    queryset = Hospital.objects.all()
    if user.is_authenticated and user.role == User.Role.SYSTEM_ADMIN:
        return queryset
    if user.is_authenticated:
        return queryset.filter(
            Q(is_active=True, is_verified=True) | Q(admin=user)
        )
    return queryset.filter(is_active=True, is_verified=True)
