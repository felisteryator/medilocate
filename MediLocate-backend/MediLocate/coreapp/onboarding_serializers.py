from rest_framework import serializers
from django.utils import timezone
from django.contrib.auth.password_validation import validate_password as django_validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from hospitalsapp.counties import county_base_name

from .models import HospitalApplication


class HospitalApplicationSubmissionSerializer(serializers.Serializer):
    facility_name = serializers.CharField(max_length=200)
    facility_category = serializers.CharField(max_length=100)
    facility_level = serializers.CharField(max_length=30, required=False, allow_blank=True)
    ownership = serializers.ChoiceField(choices=HospitalApplication.Ownership.choices)
    legal_entity_type = serializers.CharField(max_length=80, required=False, allow_blank=True)
    newly_constructed = serializers.BooleanField(required=False, default=False)
    county = serializers.CharField(max_length=100)
    sub_county = serializers.CharField(max_length=100)
    town = serializers.CharField(max_length=100, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255)
    landmark = serializers.CharField(max_length=200, required=False, allow_blank=True)
    official_phone = serializers.CharField(max_length=30)
    official_email = serializers.EmailField()
    applicant_name = serializers.CharField(max_length=160)
    applicant_title = serializers.CharField(max_length=120)
    applicant_email = serializers.EmailField()
    applicant_phone = serializers.CharField(max_length=30)
    applicant_is_director = serializers.BooleanField()
    regulator_name = serializers.CharField(max_length=160)
    regulatory_registration_number = serializers.CharField(max_length=120)
    regulatory_licence_number = serializers.CharField(max_length=120)
    regulatory_licence_expiry = serializers.DateField()

    def validate_county(self, value):
        county = county_base_name(value)
        if not county:
            raise serializers.ValidationError("Select one of Kenya's 47 counties.")
        return county

    def validate(self, attrs):
        if attrs["regulatory_licence_expiry"] < timezone.localdate():
            raise serializers.ValidationError({"regulatory_licence_expiry": "Enter the expiry date shown on the current licence."})
        return attrs


class HospitalApplicationListSerializer(serializers.ModelSerializer):
    document_count = serializers.SerializerMethodField()

    def get_document_count(self, obj):
        # The list view annotates the count in its single query; fall back to
        # counting (from the prefetch cache in the detail view) otherwise.
        annotated = getattr(obj, "document_count", None)
        return annotated if annotated is not None else obj.documents.count()

    class Meta:
        model = HospitalApplication
        fields = [
            "id", "reference", "status", "facility_name", "facility_category",
            "facility_level", "ownership", "county", "sub_county", "applicant_name",
            "applicant_email", "official_email", "created_at", "updated_at",
            "document_count", "regulatory_verified",
        ]


class ApplicationDocumentSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    document_type = serializers.CharField()
    label = serializers.CharField()
    original_filename = serializers.CharField()
    size_bytes = serializers.IntegerField()
    review_status = serializers.CharField()
    review_comment = serializers.CharField()
    uploaded_at = serializers.DateTimeField()
    reviewed_at = serializers.DateTimeField(allow_null=True)
    download_url = serializers.CharField(read_only=True)


class InvitationActivationSerializer(serializers.Serializer):
    token = serializers.CharField()
    username = serializers.RegexField(r"^[\w.@+-]+$", max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Password confirmation does not match."})
        try:
            django_validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs
