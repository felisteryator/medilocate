from rest_framework import serializers

from .counties import normalize_county
from .models import (
    AvailabilityStatus,
    CapabilityUpdate,
    Equipment,
    Facility,
    Hospital,
    Service,
)


class HospitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospital
        fields = [
            "id",
            "name",
            "description",
            "phone",
            "email",
            "address",
            "city",
            "region",
            "latitude",
            "longitude",
            "emergency_services",
            "is_active",
            "is_verified",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if (
            request is None
            or not request.user.is_authenticated
            or request.user.role != "SYSTEM_ADMIN"
        ):
            self.fields["is_active"].read_only = True
            self.fields["is_verified"].read_only = True

    def validate_region(self, value):
        return normalize_county(value)

    def validate(self, attrs):
        latitude = attrs.get("latitude", getattr(self.instance, "latitude", None))
        longitude = attrs.get("longitude", getattr(self.instance, "longitude", None))
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                "Latitude and longitude must be provided together."
            )
        if self.instance is None:
            request = self.context["request"]
            if Hospital.objects.filter(admin=request.user).exists():
                raise serializers.ValidationError(
                    "Your account already has a hospital profile."
                )
        return attrs


class CapabilitySerializer(serializers.ModelSerializer):
    class Meta:
        fields = [
            "id",
            "name",
            "description",
            "availability",
            "last_updated",
            "created_at",
        ]
        read_only_fields = ["id", "last_updated", "created_at"]


USABLE_STATUSES = (AvailabilityStatus.AVAILABLE, AvailabilityStatus.LIMITED)


class FacilitySerializer(CapabilitySerializer):
    class Meta(CapabilitySerializer.Meta):
        model = Facility
        fields = CapabilitySerializer.Meta.fields + ["total_beds", "available_beds"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        total = attrs.get("total_beds", getattr(self.instance, "total_beds", None))
        available = attrs.get(
            "available_beds",
            getattr(self.instance, "available_beds", None),
        )
        if (total is None) != (available is None):
            raise serializers.ValidationError(
                {"available_beds": "Enter both total beds and free beds, or leave both empty."}
            )
        if total is not None and available > total:
            raise serializers.ValidationError(
                {"available_beds": "Free beds cannot be more than total beds."}
            )
        availability = attrs.get(
            "availability",
            getattr(self.instance, "availability", AvailabilityStatus.UNKNOWN),
        )
        if availability in USABLE_STATUSES and available == 0:
            raise serializers.ValidationError(
                {
                    "available_beds": (
                        "A facility marked available or limited needs at least one "
                        "free bed. Update the beds or change the status."
                    )
                }
            )
        return attrs


class EquipmentSerializer(CapabilitySerializer):
    class Meta(CapabilitySerializer.Meta):
        model = Equipment
        fields = CapabilitySerializer.Meta.fields + [
            "total_quantity",
            "available_quantity",
            "maintenance_quantity",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        total = attrs.get(
            "total_quantity",
            getattr(self.instance, "total_quantity", 0),
        )
        available = attrs.get(
            "available_quantity",
            getattr(self.instance, "available_quantity", 0),
        )
        maintenance = attrs.get(
            "maintenance_quantity",
            getattr(self.instance, "maintenance_quantity", 0),
        )
        if available > total:
            raise serializers.ValidationError(
                {"available_quantity": "Cannot exceed the total quantity."}
            )
        if available + maintenance > total:
            raise serializers.ValidationError(
                {
                    "maintenance_quantity": (
                        "Free units plus units under maintenance cannot be more "
                        "than the total."
                    )
                }
            )
        availability = attrs.get(
            "availability",
            getattr(self.instance, "availability", AvailabilityStatus.UNKNOWN),
        )
        if (
            availability in (AvailabilityStatus.AVAILABLE, AvailabilityStatus.LIMITED)
            and available == 0
        ):
            raise serializers.ValidationError(
                {
                    "available_quantity": (
                        "Equipment marked available or limited needs at least one "
                        "available unit. Enter the quantity or change the status."
                    )
                }
            )
        return attrs


class ServiceSerializer(CapabilitySerializer):
    class Meta(CapabilitySerializer.Meta):
        model = Service


class CapabilityUpdateSerializer(serializers.ModelSerializer):
    changed_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = CapabilityUpdate
        fields = [
            "id",
            "capability_type",
            "capability_id",
            "capability_name",
            "availability",
            "total_quantity",
            "available_quantity",
            "maintenance_quantity",
            "changed_by",
            "changed_at",
        ]
