import hashlib
import json
import logging
import secrets
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count
from django.http import FileResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.text import get_valid_filename
from rest_framework import permissions, status
from rest_framework.exceptions import APIException, NotFound, ValidationError as ApiValidationError
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accountsapp.models import User
from accountsapp.permissions import IsSystemAdmin
from hospitalsapp.counties import normalize_county
from hospitalsapp.models import Hospital
from .models import (
    ApplicationAuditEvent,
    ApplicationDocument,
    HospitalAdminInvitation,
    HospitalApplication,
)
from .onboarding_serializers import (
    HospitalApplicationListSerializer,
    HospitalApplicationSubmissionSerializer,
    InvitationActivationSerializer,
)

logger = logging.getLogger(__name__)


class EmailDeliveryFailed(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = (
        "The invitation email could not be sent, so no invitation was created. "
        "Check the server's email settings and try again."
    )
    default_code = "email_delivery_failed"
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
CORE_APPROVAL_DOCUMENTS = {
    "REGISTRATION_CERTIFICATE",
    "CURRENT_OPERATING_LICENSE",
    "LEGAL_ENTITY_PROOF",
    "APPLICANT_ID",
    "APPLICANT_AUTHORIZATION",
}
ALLOWED_DOCUMENT_TYPES = {
    "REGISTRATION_CERTIFICATE", "CURRENT_OPERATING_LICENSE", "LEGAL_ENTITY_PROOF",
    "APPLICANT_ID", "APPLICANT_AUTHORIZATION", "SANITATION_REPORT", "APPLICANT_PHOTO",
    "DIRECTORS_IDS", "COMPANY_CR12", "PERSONNEL_QUALIFICATIONS",
    "PERSONNEL_REGISTRATION_LICENSES", "OFFICER_IN_CHARGE_STATUS",
    "PERSONNEL_EMPLOYMENT_EVIDENCE", "ENVIRONMENTAL_COMPLIANCE", "MEDICAL_WASTE_CONTRACT",
    "EQUIPMENT_LIST", "DATA_CONTROLLER_CERTIFICATE", "APPROVED_ARCHITECTURAL_PLAN",
}


def token_digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def audit(application, actor, action, details=None):
    ApplicationAuditEvent.objects.create(
        application=application,
        actor=actor,
        action=action,
        details=details or {},
    )


def inspect_document(upload):
    extension = Path(upload.name).suffix.lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ApiValidationError({"documents": "Upload PDF, PNG, or JPEG files only."})
    if upload.size <= 0 or upload.size > MAX_DOCUMENT_BYTES:
        raise ApiValidationError({"documents": "Each document must be between 1 byte and 10 MB."})
    head = upload.read(16)
    upload.seek(0)
    if extension == ".pdf" and not head.startswith(b"%PDF-"):
        raise ApiValidationError({"documents": "The PDF file signature is invalid."})
    if extension == ".png" and not head.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ApiValidationError({"documents": "The PNG file signature is invalid."})
    if extension in {".jpg", ".jpeg"} and not head.startswith(b"\xff\xd8\xff"):
        raise ApiValidationError({"documents": "The JPEG file signature is invalid."})
    return {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}[extension]


def create_document(application, upload, document_type, label):
    content_type = inspect_document(upload)
    safe_name = get_valid_filename(Path(upload.name).name)[:255] or "document"
    return ApplicationDocument.objects.create(
        application=application,
        document_type=document_type,
        label=label[:180],
        file=upload,
        original_filename=safe_name,
        content_type=content_type,
        size_bytes=upload.size,
    )


def applicant_status_payload(application):
    latest_documents = {}
    for document in application.documents.all():
        if document.review_status == ApplicationDocument.ReviewStatus.REPLACED:
            continue
        latest_documents.setdefault(document.document_type, []).append({
            "document_type": document.document_type,
            "label": document.label,
            "review_status": document.review_status,
            "review_comment": document.review_comment,
            "uploaded_at": document.uploaded_at,
        })
    return {
        "reference": application.reference,
        "status": application.status,
        "facility_name": application.facility_name,
        "additional_information_message": application.additional_information_message,
        "decision_notes": application.decision_notes,
        "created_at": application.created_at,
        "updated_at": application.updated_at,
        "documents": latest_documents,
    }


class HospitalApplicationCreateView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "hospital_application"

    def post(self, request):
        try:
            raw_application = request.data.get("application", request.data)
            if isinstance(raw_application, str):
                raw_application = json.loads(raw_application)
            manifest = request.data.get("documents", "[]")
            if isinstance(manifest, str):
                manifest = json.loads(manifest)
        except (ValueError, TypeError):
            raise ApiValidationError({"detail": "The application or document list is not valid JSON."})

        if not isinstance(manifest, list) or len(manifest) > 30:
            raise ApiValidationError({"documents": "Provide a list of up to 30 individual documents."})
        serializer = HospitalApplicationSubmissionSerializer(data=raw_application)
        serializer.is_valid(raise_exception=True)
        if not manifest:
            raise ApiValidationError({"documents": "Upload the required institutional documents before submitting."})

        uploaded_types = set()
        pending_files = []
        for index, item in enumerate(manifest):
            if not isinstance(item, dict):
                raise ApiValidationError({"documents": "Each document entry must include its type, label, and file key."})
            document_type = str(item.get("document_type", "")).strip().upper()
            label = str(item.get("label", "")).strip()
            file_key = str(item.get("file_key", ""))
            upload = request.FILES.get(file_key)
            if document_type not in ALLOWED_DOCUMENT_TYPES or not label or not upload:
                raise ApiValidationError({"documents": f"Document entry {index + 1} is incomplete."})
            inspect_document(upload)
            pending_files.append((upload, document_type, label))
            uploaded_types.add(document_type)

        if sum(upload.size for upload, _, _ in pending_files) > 50 * 1024 * 1024:
            raise ApiValidationError({"documents": "The combined application upload must not exceed 50 MB."})

        missing = CORE_APPROVAL_DOCUMENTS - uploaded_types
        if missing:
            raise ApiValidationError({
                "documents": "Before submission include the current registration certificate, current operating licence, proof of legal entity, applicant identity, and authorization for the applicant to act for the institution."
            })

        access_token = secrets.token_urlsafe(32)
        with transaction.atomic():
            application = HospitalApplication.objects.create(
                **serializer.validated_data,
                tracking_token_hash=token_digest(access_token),
            )
            for upload, document_type, label in pending_files:
                create_document(application, upload, document_type, label)
            audit(application, None, "APPLICATION_SUBMITTED", {"document_count": len(pending_files)})

        tracking_url = f"{settings.FRONTEND_URL.rstrip('/')}/application-status"
        try:
            send_mail(
                f"MediLocate application received: {application.reference}",
                (
                    f"We received the hospital registration application for {application.facility_name}.\n\n"
                    f"Reference: {application.reference}\n"
                    f"Application access code: {access_token}\n\n"
                    f"Track the application at {tracking_url}. Keep the access code private.\n\n"
                    "A MediLocate application is separate from government registration or licensing."
                ),
                settings.DEFAULT_FROM_EMAIL,
                [application.applicant_email],
                fail_silently=False,
            )
        except Exception:
            logger.exception("Could not email application access information for %s", application.reference)

        return Response({
            "reference": application.reference,
            "status": application.status,
            "access_code": access_token,
            "detail": "Your application was submitted. Save this access code; it is also sent to the applicant email address.",
        }, status=status.HTTP_201_CREATED)


class HospitalApplicationTrackView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "application_tracking"

    def post(self, request):
        reference = str(request.data.get("reference", "")).strip().upper()
        access_code = str(request.data.get("access_code", ""))
        if not reference or not access_code:
            raise ApiValidationError({"detail": "Enter the application reference and access code."})
        application = HospitalApplication.objects.filter(
            reference=reference,
            tracking_token_hash=token_digest(access_code),
        ).first()
        if not application:
            raise NotFound("The application reference or access code is incorrect.")
        return Response(applicant_status_payload(application))


class HospitalApplicationReplaceDocumentView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "application_tracking"

    def post(self, request, reference):
        access_code = str(request.data.get("access_code", ""))
        application = HospitalApplication.objects.filter(
            reference=reference.upper(), tracking_token_hash=token_digest(access_code),
        ).first()
        if not application:
            raise NotFound("The application reference or access code is incorrect.")
        if application.status in (HospitalApplication.Status.APPROVED, HospitalApplication.Status.REJECTED):
            raise ApiValidationError({"detail": "This application is closed and cannot receive replacement documents."})
        has_replacement_requests = application.documents.filter(
            review_status__in=[ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED, ApplicationDocument.ReviewStatus.REJECTED],
        ).exists()
        if application.status != HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED and not has_replacement_requests:
            raise ApiValidationError({"detail": "Replacement documents can only be submitted when additional information has been requested."})
        document_type = str(request.data.get("document_type", "")).strip().upper()
        upload = request.FILES.get("file")
        if document_type not in ALLOWED_DOCUMENT_TYPES or not upload:
            raise ApiValidationError({"file": "Choose a document type and replacement file."})
        current = application.documents.filter(document_type=document_type).exclude(
            review_status=ApplicationDocument.ReviewStatus.REPLACED,
        ).order_by("-uploaded_at").first()
        if current and current.review_status not in (
            ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED,
            ApplicationDocument.ReviewStatus.REJECTED,
        ):
            raise ApiValidationError({"document_type": "This document has not been marked for replacement."})
        with transaction.atomic():
            if current:
                current.review_status = ApplicationDocument.ReviewStatus.REPLACED
                current.save(update_fields=["review_status"])
            document = create_document(application, upload, document_type, current.label if current else document_type.replace("_", " ").title())
            outstanding = application.documents.filter(
                review_status__in=[ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED, ApplicationDocument.ReviewStatus.REJECTED],
            ).exists()
            application.status = HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED if outstanding else HospitalApplication.Status.UNDER_REVIEW
            if not outstanding:
                application.additional_information_message = ""
            application.save(update_fields=["status", "additional_information_message", "updated_at"])
            audit(application, None, "DOCUMENT_REPLACED", {"document_id": document.id, "document_type": document_type})
        return Response({"detail": "Replacement document received.", "document_type": document_type}, status=status.HTTP_201_CREATED)


class SystemHospitalApplicationListView(APIView):
    permission_classes = [IsSystemAdmin]

    def get(self, request):
        queryset = HospitalApplication.objects.annotate(document_count=Count("documents"))
        current_status = request.query_params.get("status")
        if current_status in HospitalApplication.Status.values:
            queryset = queryset.filter(status=current_status)
        data = HospitalApplicationListSerializer(queryset, many=True).data
        return Response(data)


class SystemHospitalApplicationDetailView(APIView):
    permission_classes = [IsSystemAdmin]

    def get_application(self, pk):
        try:
            return HospitalApplication.objects.prefetch_related("documents", "audit_events__actor").get(pk=pk)
        except HospitalApplication.DoesNotExist as exc:
            raise NotFound("Hospital application not found.") from exc

    def get(self, request, pk):
        application = self.get_application(pk)
        documents = [{
            "id": item.id,
            "document_type": item.document_type,
            "label": item.label,
            "original_filename": item.original_filename,
            "size_bytes": item.size_bytes,
            "review_status": item.review_status,
            "review_comment": item.review_comment,
            "uploaded_at": item.uploaded_at,
            "reviewed_at": item.reviewed_at,
            "download_url": reverse("system-hospital-application-document-download", args=[item.id]),
        } for item in application.documents.all()]
        events = [{
            "action": event.action,
            "details": event.details,
            "actor": event.actor.username if event.actor else "Applicant",
            "created_at": event.created_at,
        } for event in application.audit_events.all()]
        return Response({
            **HospitalApplicationListSerializer(application).data,
            "facility_name": application.facility_name,
            "facility_category": application.facility_category,
            "facility_level": application.facility_level,
            "ownership": application.ownership,
            "legal_entity_type": application.legal_entity_type,
            "newly_constructed": application.newly_constructed,
            "county": application.county,
            "sub_county": application.sub_county,
            "town": application.town,
            "address": application.address,
            "landmark": application.landmark,
            "official_phone": application.official_phone,
            "official_email": application.official_email,
            "applicant_name": application.applicant_name,
            "applicant_title": application.applicant_title,
            "applicant_email": application.applicant_email,
            "applicant_phone": application.applicant_phone,
            "applicant_is_director": application.applicant_is_director,
            "regulator_name": application.regulator_name,
            "regulatory_registration_number": application.regulatory_registration_number,
            "regulatory_licence_number": application.regulatory_licence_number,
            "regulatory_licence_expiry": application.regulatory_licence_expiry,
            "regulatory_verified": application.regulatory_verified,
            "regulatory_check_method": application.regulatory_check_method,
            "regulatory_check_reference": application.regulatory_check_reference,
            "regulatory_check_notes": application.regulatory_check_notes,
            "additional_information_message": application.additional_information_message,
            "decision_notes": application.decision_notes,
            "documents": documents,
            "audit_events": events,
            "hospital_id": application.hospital_id,
            "hospital_admin_assigned": bool(application.hospital_id and application.hospital.admin_id),
            "invitation_sent": application.invitations.filter(used_at__isnull=True, expires_at__gt=timezone.now()).exists(),
        })


class SystemApplicationStatusView(APIView):
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk):
        try:
            application = HospitalApplication.objects.get(pk=pk)
        except HospitalApplication.DoesNotExist as exc:
            raise NotFound("Hospital application not found.") from exc
        new_status = request.data.get("status")
        allowed = {
            HospitalApplication.Status.UNDER_REVIEW,
            HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED,
            HospitalApplication.Status.REJECTED,
        }
        if new_status not in allowed:
            raise ApiValidationError({"status": "Use under review, additional information required, or rejected."})
        message = str(request.data.get("message", "")).strip()
        if application.status in (HospitalApplication.Status.APPROVED, HospitalApplication.Status.REJECTED):
            raise ApiValidationError({"detail": "A final application decision cannot be changed through this endpoint."})
        if new_status in (HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED, HospitalApplication.Status.REJECTED) and not message:
            raise ApiValidationError({"message": "Explain what information is needed or why the application is rejected."})
        old_status = application.status
        application.status = new_status
        application.additional_information_message = message if new_status == HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED else ""
        application.decision_notes = message if new_status == HospitalApplication.Status.REJECTED else application.decision_notes
        application.reviewed_by = request.user
        application.reviewed_at = timezone.now()
        application.save(update_fields=["status", "additional_information_message", "decision_notes", "reviewed_by", "reviewed_at", "updated_at"])
        audit(application, request.user, "APPLICATION_STATUS_CHANGED", {"from": old_status, "to": new_status, "message": message})
        send_applicant_update(application, "Application update", message or "Your application is under review.")
        return Response({"status": application.status})


def send_applicant_update(application, subject, message):
    try:
        send_mail(
            f"MediLocate {subject}: {application.reference}",
            f"Application {application.reference} for {application.facility_name}:\n\n{message}\n\nUse your application reference and access code to view the full status.",
            settings.DEFAULT_FROM_EMAIL,
            [application.applicant_email],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Could not send application update for %s", application.reference)


class SystemApplicationDocumentReviewView(APIView):
    permission_classes = [IsSystemAdmin]

    def post(self, request, document_id):
        try:
            document = ApplicationDocument.objects.select_related("application").get(pk=document_id)
        except ApplicationDocument.DoesNotExist as exc:
            raise NotFound("Application document not found.") from exc
        review_status = request.data.get("review_status")
        valid_statuses = {
            ApplicationDocument.ReviewStatus.VERIFIED,
            ApplicationDocument.ReviewStatus.REJECTED,
            ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED,
        }
        if review_status not in valid_statuses:
            raise ApiValidationError({"review_status": "Choose verified, rejected, or replacement required."})
        comment = str(request.data.get("comment", "")).strip()
        if document.application.status in (HospitalApplication.Status.APPROVED, HospitalApplication.Status.REJECTED):
            raise ApiValidationError({"detail": "Documents for a closed application cannot be changed."})
        if review_status != ApplicationDocument.ReviewStatus.VERIFIED and not comment:
            raise ApiValidationError({"comment": "Explain why this document needs attention."})
        old_status = document.review_status
        document.review_status = review_status
        document.review_comment = comment
        document.reviewed_by = request.user
        document.reviewed_at = timezone.now()
        document.save(update_fields=["review_status", "review_comment", "reviewed_by", "reviewed_at"])
        audit(document.application, request.user, "DOCUMENT_REVIEWED", {
            "document_id": document.id,
            "document_type": document.document_type,
            "from": old_status,
            "to": review_status,
            "comment": comment,
        })
        if review_status in (ApplicationDocument.ReviewStatus.REJECTED, ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED):
            application = document.application
            application.status = HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED
            application.additional_information_message = comment
            application.reviewed_by = request.user
            application.reviewed_at = timezone.now()
            application.save(update_fields=["status", "additional_information_message", "reviewed_by", "reviewed_at", "updated_at"])
            audit(application, request.user, "APPLICATION_INFORMATION_REQUESTED", {"document_id": document.id, "message": comment})
            send_applicant_update(application, "Additional information required", comment)
        return Response({"review_status": document.review_status, "review_comment": document.review_comment})


class SystemApplicationDocumentDownloadView(APIView):
    permission_classes = [IsSystemAdmin]

    def get(self, request, document_id):
        try:
            document = ApplicationDocument.objects.select_related("application").get(pk=document_id)
            file_handle = document.file.open("rb")
        except (ApplicationDocument.DoesNotExist, FileNotFoundError, OSError) as exc:
            raise NotFound("Application document not found.") from exc
        audit(document.application, request.user, "DOCUMENT_ACCESSED", {"document_id": document.id, "document_type": document.document_type})
        response = FileResponse(
            file_handle,
            as_attachment=True,
            filename=get_valid_filename(document.original_filename),
            content_type=document.content_type,
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response


class SystemApplicationRegulatoryCheckView(APIView):
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk):
        try:
            application = HospitalApplication.objects.get(pk=pk)
        except HospitalApplication.DoesNotExist as exc:
            raise NotFound("Hospital application not found.") from exc
        verified = request.data.get("verified") is True
        method = str(request.data.get("method", "")).strip()
        reference = str(request.data.get("reference", "")).strip()
        notes = str(request.data.get("notes", "")).strip()
        if verified and (not method or not reference or not notes):
            raise ApiValidationError({"detail": "Record the regulator, verification method, reference, and result before marking it verified."})
        application.regulatory_verified = verified
        application.regulatory_check_method = method
        application.regulatory_check_reference = reference
        application.regulatory_check_notes = notes
        application.regulatory_verified_by = request.user if verified else None
        application.regulatory_verified_at = timezone.now() if verified else None
        application.reviewed_by = request.user
        application.reviewed_at = timezone.now()
        application.save(update_fields=[
            "regulatory_verified", "regulatory_check_method", "regulatory_check_reference",
            "regulatory_check_notes", "regulatory_verified_by", "regulatory_verified_at",
            "reviewed_by", "reviewed_at", "updated_at",
        ])
        audit(application, request.user, "REGULATORY_CHECK_RECORDED", {
            "verified": verified,
            "regulator": application.regulator_name,
            "method": method,
            "reference": reference,
            "notes": notes,
        })
        return Response({"regulatory_verified": application.regulatory_verified})


class SystemApplicationApproveView(APIView):
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk):
        with transaction.atomic():
            try:
                application = HospitalApplication.objects.select_for_update().get(pk=pk)
            except HospitalApplication.DoesNotExist as exc:
                raise NotFound("Hospital application not found.") from exc
            if application.status == HospitalApplication.Status.APPROVED:
                raise ApiValidationError({"detail": "This application has already been approved."})
            if application.status == HospitalApplication.Status.REJECTED:
                raise ApiValidationError({"detail": "A rejected application cannot be approved."})
            if not application.regulatory_verified or not application.regulatory_check_reference or not application.regulatory_check_method or not application.regulatory_check_notes:
                raise ApiValidationError({"detail": "Verify the institution's active registration and licence with the relevant regulator before approval."})
            if not application.regulatory_registration_number or not application.regulatory_licence_number:
                raise ApiValidationError({"detail": "Registration and operating licence numbers are required."})
            if application.regulatory_licence_expiry and application.regulatory_licence_expiry < timezone.localdate():
                raise ApiValidationError({"detail": "The submitted regulator licence has expired."})
            required = application.documents.filter(document_type__in=CORE_APPROVAL_DOCUMENTS).values_list("document_type", "review_status")
            verified_types = {doc_type for doc_type, doc_status in required if doc_status == ApplicationDocument.ReviewStatus.VERIFIED}
            missing = CORE_APPROVAL_DOCUMENTS - verified_types
            if missing:
                raise ApiValidationError({"detail": "Review and verify the registration certificate, current operating licence, legal entity proof, applicant ID, and applicant authorization before approval."})
            if application.documents.filter(review_status__in=[ApplicationDocument.ReviewStatus.REJECTED, ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED]).exists():
                raise ApiValidationError({"detail": "Resolve all rejected or replacement-required documents before approval."})
            if application.hospital_id:
                raise ApiValidationError({"detail": "A hospital record is already linked to this application."})
            hospital = Hospital.objects.create(
                admin=None,
                name=application.facility_name,
                phone=application.official_phone,
                email=application.official_email,
                address=application.address,
                city=application.town or application.sub_county,
                region=normalize_county(application.county),
                is_active=True,
                is_verified=True,
            )
            application.hospital = hospital
            application.status = HospitalApplication.Status.APPROVED
            application.decision_notes = str(request.data.get("notes", "")).strip()
            application.reviewed_by = request.user
            application.reviewed_at = timezone.now()
            application.save(update_fields=["hospital", "status", "decision_notes", "reviewed_by", "reviewed_at", "updated_at"])
            audit(application, request.user, "APPLICATION_APPROVED_AND_HOSPITAL_CREATED", {
                "hospital_id": hospital.id,
                "mediLocate_verification": True,
                "government_licence_issued": False,
                "notes": application.decision_notes,
            })
        send_applicant_update(application, "Application approved", "Your MediLocate application was approved. A system administrator can now invite the authorized representative to activate the hospital administrator account.")
        return Response({"status": application.status, "hospital_id": hospital.id}, status=status.HTTP_201_CREATED)


class SystemApplicationInviteView(APIView):
    permission_classes = [IsSystemAdmin]

    def post(self, request, pk):
        try:
            application = HospitalApplication.objects.select_related("hospital").get(pk=pk)
        except HospitalApplication.DoesNotExist as exc:
            raise NotFound("Hospital application not found.") from exc
        if application.status != HospitalApplication.Status.APPROVED or not application.hospital_id:
            raise ApiValidationError({"detail": "Approve the application and create its hospital record before inviting an administrator."})
        if application.hospital.admin_id:
            raise ApiValidationError({"detail": "This hospital already has an administrator."})
        if get_user_model().objects.filter(email__iexact=application.applicant_email).exists():
            raise ApiValidationError({"detail": "An account already uses this email. Resolve the existing account before sending an invitation."})
        raw_token = secrets.token_urlsafe(40)
        with transaction.atomic():
            HospitalAdminInvitation.objects.filter(application=application, used_at__isnull=True).update(expires_at=timezone.now())
            invitation = HospitalAdminInvitation.objects.create(
                hospital=application.hospital,
                application=application,
                email=application.applicant_email,
                token_hash=token_digest(raw_token),
                expires_at=timezone.now() + timedelta(days=7),
                created_by=request.user,
            )
            activation_url = f"{settings.FRONTEND_URL.rstrip('/')}/activate-hospital-admin?token={raw_token}"
            try:
                send_mail(
                    "Activate your MediLocate hospital administrator account",
                    (
                        f"A system administrator has invited you to manage {application.facility_name} on MediLocate.\n\n"
                        f"Activate your account and set your password using this single-use link (expires in 7 days):\n{activation_url}\n\n"
                        "MediLocate approval is not a government registration or operating licence."
                    ),
                    settings.DEFAULT_FROM_EMAIL,
                    [invitation.email],
                    fail_silently=False,
                )
            except Exception as exc:
                # Raising inside the transaction rolls back the unsent invitation.
                logger.exception("Could not email the administrator invitation for %s", application.reference)
                raise EmailDeliveryFailed() from exc
            audit(application, request.user, "HOSPITAL_ADMIN_INVITATION_SENT", {"email": invitation.email, "expires_at": invitation.expires_at.isoformat()})
        return Response({"detail": "Invitation email sent.", "expires_at": invitation.expires_at}, status=status.HTTP_201_CREATED)


class HospitalAdminInvitationActivationView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "invitation_activation"

    def post(self, request):
        serializer = InvitationActivationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        with transaction.atomic():
            invitation = HospitalAdminInvitation.objects.select_for_update().select_related("application", "hospital").filter(
                token_hash=token_digest(values["token"]),
            ).first()
            if not invitation or invitation.used_at or invitation.is_expired:
                raise ApiValidationError({"token": "This invitation is invalid, expired, or already used."})
            if invitation.hospital.admin_id:
                raise ApiValidationError({"token": "This hospital already has an administrator. Contact the system administrator."})
            UserModel = get_user_model()
            if UserModel.objects.filter(username__iexact=values["username"]).exists():
                raise ApiValidationError({"username": "This username is already taken."})
            if UserModel.objects.filter(email__iexact=invitation.email).exists():
                raise ApiValidationError({"email": "An account already uses this email. Contact the system administrator."})
            applicant_name = invitation.application.applicant_name.split()
            user = UserModel.objects.create_user(
                username=values["username"],
                email=invitation.email,
                first_name=applicant_name[0] if applicant_name else "",
                last_name=" ".join(applicant_name[1:]),
                password=values["password"],
                role=User.Role.HOSPITAL_ADMIN,
                is_email_verified=True,
            )
            invitation.hospital.admin = user
            invitation.hospital.save(update_fields=["admin"])
            invitation.activated_user = user
            invitation.used_at = timezone.now()
            invitation.save(update_fields=["activated_user", "used_at"])
            audit(invitation.application, user, "HOSPITAL_ADMIN_ACCOUNT_ACTIVATED", {"hospital_id": invitation.hospital_id, "user_id": user.id})
        return Response({"detail": "Hospital administrator account activated. You can now sign in.", "username": user.username}, status=status.HTTP_201_CREATED)
