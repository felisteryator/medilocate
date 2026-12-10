from rest_framework import serializers

from .care_needs import CARE_NEEDS
from .models import ContactInquiry


class ContactInquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactInquiry
        fields = ["id", "name", "email", "subject", "message", "submitted_at"]
        read_only_fields = ["id", "submitted_at"]

    def validate_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_subject(self, value):
        return value.strip()

    def validate_message(self, value):
        return value.strip()


class CapabilitySearchQuerySerializer(serializers.Serializer):
    q = serializers.CharField(max_length=200, required=False, allow_blank=True)
    needs = serializers.ListField(
        child=serializers.ChoiceField(choices=[item["key"] for item in CARE_NEEDS]),
        required=False,
        max_length=10,
    )
    facilities = serializers.ListField(
        child=serializers.CharField(max_length=200, allow_blank=False),
        required=False,
        max_length=10,
    )
    equipment = serializers.ListField(
        child=serializers.CharField(max_length=200, allow_blank=False),
        required=False,
        max_length=10,
    )
    services = serializers.ListField(
        child=serializers.CharField(max_length=200, allow_blank=False),
        required=False,
        max_length=10,
    )
    city = serializers.CharField(max_length=100, required=False, allow_blank=False)
    region = serializers.CharField(max_length=100, required=False, allow_blank=False)
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-90,
        max_value=90,
        required=False,
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=-180,
        max_value=180,
        required=False,
    )

    def validate(self, attrs):
        requested = sum(
            len(attrs.get(field, []))
            for field in ("needs", "facilities", "equipment", "services")
        )
        if requested > 20:
            raise serializers.ValidationError(
                "A search can include at most 20 kinds of care."
            )
        if ("latitude" in attrs) != ("longitude" in attrs):
            raise serializers.ValidationError(
                "Latitude and longitude must be provided together."
            )
        return attrs


class CapabilityMatchSerializer(serializers.Serializer):
    capability_type = serializers.CharField()
    requested = serializers.CharField()
    name = serializers.CharField()
    availability = serializers.CharField()
    last_updated = serializers.DateTimeField()
    total_quantity = serializers.IntegerField(required=False)
    available_quantity = serializers.IntegerField(required=False)
    maintenance_quantity = serializers.IntegerField(required=False)
    total_beds = serializers.IntegerField(required=False)
    available_beds = serializers.IntegerField(required=False)


class HospitalSearchResultSerializer(serializers.Serializer):
    hospital_id = serializers.IntegerField()
    name = serializers.CharField()
    phone = serializers.CharField()
    address = serializers.CharField()
    city = serializers.CharField()
    region = serializers.CharField()
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        allow_null=True,
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        allow_null=True,
    )
    emergency_services = serializers.BooleanField()
    distance_km = serializers.FloatField(allow_null=True)
    confirmation_note = serializers.CharField()
    matches = CapabilityMatchSerializer(many=True)
