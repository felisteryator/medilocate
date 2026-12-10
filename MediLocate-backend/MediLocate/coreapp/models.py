import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from .storage import PrivateDocumentStorage


def application_upload_path(instance, filename):
    return f"hospital-applications/{instance.application.reference}/{uuid.uuid4().hex}"


class ContactInquiry(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=180)
    message = models.TextField(max_length=5000)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at", "-id"]

    def __str__(self):
        return f"{self.subject} from {self.name}"


class HospitalApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        ADDITIONAL_INFORMATION_REQUIRED = "ADDITIONAL_INFORMATION_REQUIRED", "Additional information required"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    class Ownership(models.TextChoices):
        NATIONAL_GOVERNMENT = "NATIONAL_GOVERNMENT", "National government"
        COUNTY_GOVERNMENT = "COUNTY_GOVERNMENT", "County government"
        PRIVATE = "PRIVATE", "Private"
        FAITH_BASED = "FAITH_BASED", "Faith based"
        NGO = "NGO", "NGO"
        OTHER = "OTHER", "Other"

    reference = models.CharField(max_length=24, unique=True, editable=False)
    status = models.CharField(max_length=40, choices=Status.choices, default=Status.SUBMITTED)
    facility_name = models.CharField(max_length=200)
    facility_category = models.CharField(max_length=100)
    facility_level = models.CharField(max_length=30, blank=True)
    ownership = models.CharField(max_length=24, choices=Ownership.choices)
    legal_entity_type = models.CharField(max_length=80, blank=True)
    newly_constructed = models.BooleanField(default=False)
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100)
    town = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=255)
    landmark = models.CharField(max_length=200, blank=True)
    official_phone = models.CharField(max_length=30)
    official_email = models.EmailField()
    applicant_name = models.CharField(max_length=160)
    applicant_title = models.CharField(max_length=120)
    applicant_email = models.EmailField()
    applicant_phone = models.CharField(max_length=30)
    applicant_is_director = models.BooleanField(default=False)
    regulator_name = models.CharField(max_length=160, default="Kenya Medical Practitioners and Dentists Council")
    regulatory_registration_number = models.CharField(max_length=120, blank=True)
    regulatory_licence_number = models.CharField(max_length=120, blank=True)
    regulatory_licence_expiry = models.DateField(null=True, blank=True)
    regulatory_check_method = models.CharField(max_length=200, blank=True)
    regulatory_check_reference = models.CharField(max_length=200, blank=True)
    regulatory_check_notes = models.TextField(blank=True)
    regulatory_verified = models.BooleanField(default=False)
    regulatory_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="verified_hospital_applications",
    )
    regulatory_verified_at = models.DateTimeField(null=True, blank=True)
    tracking_token_hash = models.CharField(max_length=64)
    additional_information_message = models.TextField(blank=True)
    decision_notes = models.TextField(blank=True)
    hospital = models.OneToOneField(
        "hospitalsapp.Hospital", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="source_application",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="reviewed_hospital_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"MLH-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference}: {self.facility_name}"


class ApplicationDocument(models.Model):
    class ReviewStatus(models.TextChoices):
        PENDING = "PENDING", "Pending review"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"
        REPLACEMENT_REQUIRED = "REPLACEMENT_REQUIRED", "Replacement required"
        REPLACED = "REPLACED", "Replaced"

    application = models.ForeignKey(HospitalApplication, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=80)
    label = models.CharField(max_length=180)
    file = models.FileField(upload_to=application_upload_path, storage=PrivateDocumentStorage())
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    size_bytes = models.PositiveIntegerField()
    review_status = models.CharField(max_length=24, choices=ReviewStatus.choices, default=ReviewStatus.PENDING)
    review_comment = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["document_type", "-uploaded_at"]

    def __str__(self):
        return f"{self.label} ({self.application.reference})"


class ApplicationAuditEvent(models.Model):
    application = models.ForeignKey(HospitalApplication, on_delete=models.CASCADE, related_name="audit_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=80)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class HospitalAdminInvitation(models.Model):
    hospital = models.ForeignKey("hospitalsapp.Hospital", on_delete=models.CASCADE, related_name="admin_invitations")
    application = models.ForeignKey(HospitalApplication, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sent_hospital_invitations")
    activated_user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="hospital_admin_invitation")
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_expired(self):
        return self.expires_at <= timezone.now()
