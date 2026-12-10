from django.contrib import admin

from .models import CapabilityUpdate, Equipment, Facility, Hospital, Service


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "city",
        "region",
        "admin",
        "is_active",
        "is_verified",
        "updated_at",
    )
    list_filter = ("is_active", "is_verified", "emergency_services", "region")
    search_fields = ("name", "city", "region", "address", "admin__username")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "hospital",
        "availability",
        "available_beds",
        "total_beds",
        "last_updated",
    )
    list_filter = ("availability",)
    search_fields = ("name", "hospital__name")
    readonly_fields = ("created_at", "last_updated", "updated_at")


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "hospital",
        "availability",
        "available_quantity",
        "maintenance_quantity",
        "total_quantity",
        "last_updated",
    )
    list_filter = ("availability",)
    search_fields = ("name", "hospital__name")
    readonly_fields = ("created_at", "last_updated", "updated_at")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "hospital", "availability", "last_updated")
    list_filter = ("availability",)
    search_fields = ("name", "hospital__name")
    readonly_fields = ("created_at", "last_updated", "updated_at")


@admin.register(CapabilityUpdate)
class CapabilityUpdateAdmin(admin.ModelAdmin):
    list_display = (
        "capability_name",
        "capability_type",
        "hospital",
        "availability",
        "changed_by",
        "changed_at",
    )
    list_filter = ("capability_type", "availability")
    search_fields = ("capability_name", "hospital__name", "changed_by__username")
    readonly_fields = (
        "hospital",
        "capability_type",
        "capability_id",
        "capability_name",
        "availability",
        "total_quantity",
        "available_quantity",
        "maintenance_quantity",
        "changed_by",
        "changed_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
