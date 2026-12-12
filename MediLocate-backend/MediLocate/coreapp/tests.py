import json
import re
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accountsapp.models import User
from hospitalsapp.models import (
    AvailabilityStatus,
    Equipment,
    Facility,
    Hospital,
    Service,
)
from coreapp.models import ApplicationDocument, ContactInquiry, HospitalAdminInvitation, HospitalApplication


TEST_PRIVATE_MEDIA = Path(tempfile.gettempdir()) / "medilocate-onboarding-tests"


class HospitalCapabilitySearchTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        admin = User.objects.create_user(
            username="searchadmin",
            email="searchadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        second_admin = User.objects.create_user(
            username="secondsearchadmin",
            email="secondsearchadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        unverified_admin = User.objects.create_user(
            username="unverifiedsearchadmin",
            email="unverifiedsearchadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )

        cls.matching_hospital = Hospital.objects.create(
            admin=admin,
            name="Alpha Medical Center",
            phone="+15551110001",
            address="1 Search Street",
            city="Springfield",
            region="North",
            latitude="10.000000",
            longitude="20.000000",
            is_verified=True,
        )
        cls.partial_hospital = Hospital.objects.create(
            admin=second_admin,
            name="Beta Medical Center",
            phone="+15551110002",
            address="2 Search Street",
            city="Springfield",
            region="North",
            latitude="10.100000",
            longitude="20.100000",
            is_verified=True,
        )
        cls.unverified_hospital = Hospital.objects.create(
            admin=unverified_admin,
            name="Hidden Medical Center",
            phone="+15551110003",
            address="3 Search Street",
            city="Springfield",
            region="North",
        )

        Facility.objects.create(
            hospital=cls.matching_hospital,
            name="Intensive Care Unit",
            availability=AvailabilityStatus.AVAILABLE,
        )
        Facility.objects.create(
            hospital=cls.matching_hospital,
            name="Emergency Department",
            availability=AvailabilityStatus.LIMITED,
        )
        Equipment.objects.create(
            hospital=cls.matching_hospital,
            name="Ventilator",
            availability=AvailabilityStatus.LIMITED,
            total_quantity=4,
            available_quantity=2,
        )
        Service.objects.create(
            hospital=cls.matching_hospital,
            name="Emergency Surgery",
            availability=AvailabilityStatus.AVAILABLE,
        )

        Facility.objects.create(
            hospital=cls.partial_hospital,
            name="Intensive Care Unit",
            availability=AvailabilityStatus.AVAILABLE,
        )
        Equipment.objects.create(
            hospital=cls.partial_hospital,
            name="Ventilator",
            availability=AvailabilityStatus.UNKNOWN,
            total_quantity=3,
            available_quantity=3,
        )
        Service.objects.create(
            hospital=cls.partial_hospital,
            name="Emergency Surgery",
            availability=AvailabilityStatus.AVAILABLE,
        )

        Facility.objects.create(
            hospital=cls.unverified_hospital,
            name="Intensive Care Unit",
            availability=AvailabilityStatus.AVAILABLE,
        )
        Equipment.objects.create(
            hospital=cls.unverified_hospital,
            name="Ventilator",
            availability=AvailabilityStatus.AVAILABLE,
            total_quantity=2,
            available_quantity=2,
        )

    def test_requires_all_requested_capabilities(self):
        response = self.client.get(
            reverse("hospital-capability-search"),
            {
                "facilities": "Intensive Care Unit",
                "equipment": "Ventilator",
                "services": "Emergency Surgery",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        result = response.data[0]
        self.assertEqual(result["hospital_id"], self.matching_hospital.id)
        self.assertEqual(
            result["confirmation_note"],
            "Availability can change; please call the hospital to confirm before traveling.",
        )
        self.assertEqual(
            [match["capability_type"] for match in result["matches"]],
            ["FACILITY", "EQUIPMENT", "SERVICE"],
        )
        equipment_match = result["matches"][1]
        self.assertEqual(equipment_match["availability"], AvailabilityStatus.LIMITED)
        self.assertEqual(equipment_match["available_quantity"], 2)
        self.assertEqual(equipment_match["total_quantity"], 4)
        self.assertTrue(equipment_match["last_updated"])

    def test_unknown_and_unverified_hospital_capabilities_do_not_match(self):
        response = self.client.get(
            reverse("hospital-capability-search"),
            {
                "facilities": "Intensive Care Unit",
                "equipment": "Ventilator",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [result["hospital_id"] for result in response.data],
            [self.matching_hospital.id],
        )

    def test_limited_equipment_counts_as_match_and_reports_quantity(self):
        response = self.client.get(
            reverse("hospital-capability-search"),
            {"equipment": "ventilator"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        match = response.data[0]["matches"][0]
        self.assertEqual(match["availability"], AvailabilityStatus.LIMITED)
        self.assertEqual(match["available_quantity"], 2)

    def test_unavailable_unknown_and_zero_quantity_equipment_are_excluded(self):
        Equipment.objects.create(
            hospital=self.matching_hospital,
            name="Oxygen Cylinder",
            availability=AvailabilityStatus.AVAILABLE,
            total_quantity=4,
            available_quantity=0,
        )
        Equipment.objects.create(
            hospital=self.matching_hospital,
            name="Portable X-Ray",
            availability=AvailabilityStatus.UNAVAILABLE,
            total_quantity=1,
            available_quantity=0,
        )

        for requested in ("Oxygen Cylinder", "Portable X-Ray"):
            response = self.client.get(
                reverse("hospital-capability-search"),
                {"equipment": requested},
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data, [])

    def test_maintenance_and_full_facilities_are_excluded(self):
        Facility.objects.create(
            hospital=self.matching_hospital,
            name="Maternity Ward",
            availability=AvailabilityStatus.UNAVAILABLE,
            total_beds=12,
            available_beds=0,
        )
        Equipment.objects.create(
            hospital=self.matching_hospital,
            name="CT Scanner",
            availability=AvailabilityStatus.MAINTENANCE,
            total_quantity=1,
            available_quantity=0,
            maintenance_quantity=1,
        )
        for params in ({"facilities": "Maternity Ward"}, {"equipment": "CT Scanner"}):
            response = self.client.get(reverse("hospital-capability-search"), params)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data, [])

    def test_facility_beds_are_returned_with_matches(self):
        Facility.objects.create(
            hospital=self.matching_hospital,
            name="High Dependency Unit",
            availability=AvailabilityStatus.LIMITED,
            total_beds=8,
            available_beds=2,
        )
        response = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "High Dependency Unit"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        match = response.data[0]["matches"][0]
        self.assertEqual((match["available_beds"], match["total_beds"]), (2, 8))

    def test_comma_separated_capabilities_require_each_match(self):
        response = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "Intensive Care Unit, Emergency Department"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(len(response.data[0]["matches"]), 2)

    def test_location_filters_are_applied(self):
        matching = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "Intensive Care Unit", "city": "springfield"},
        )
        nonmatching = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "Intensive Care Unit", "city": "Shelbyville"},
        )

        self.assertEqual(matching.status_code, status.HTTP_200_OK)
        self.assertEqual(len(matching.data), 2)
        self.assertEqual(nonmatching.status_code, status.HTTP_200_OK)
        self.assertEqual(nonmatching.data, [])

    def test_coordinates_sort_matches_nearest_first_and_return_distance(self):
        response = self.client.get(
            reverse("hospital-capability-search"),
            {
                "facilities": "Intensive Care Unit",
                "latitude": "10.110000",
                "longitude": "20.110000",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [result["hospital_id"] for result in response.data],
            [self.partial_hospital.id, self.matching_hospital.id],
        )
        nearest_distance = response.data[0]["distance_km"]
        farther_distance = response.data[1]["distance_km"]
        self.assertIsNotNone(nearest_distance)
        self.assertGreater(farther_distance, nearest_distance)

    def test_search_without_coordinates_returns_null_distance(self):
        response = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "Intensive Care Unit"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(
            all(result["distance_km"] is None for result in response.data)
        )

    def test_coordinate_search_requires_both_valid_coordinates(self):
        one_coordinate = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "Intensive Care Unit", "latitude": "10"},
        )
        out_of_range = self.client.get(
            reverse("hospital-capability-search"),
            {
                "facilities": "Intensive Care Unit",
                "latitude": "91",
                "longitude": "20",
            },
        )

        self.assertEqual(one_coordinate.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(out_of_range.status_code, status.HTTP_400_BAD_REQUEST)

    def search(self, **params):
        response = self.client.get(reverse("hospital-capability-search"), params)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return [result["hospital_id"] for result in response.data], response.data

    def test_empty_search_lists_every_approved_hospital(self):
        ids, _ = self.search()
        self.assertEqual(ids, [self.matching_hospital.id, self.partial_hospital.id])

    def test_county_works_on_its_own(self):
        ids, _ = self.search(region="North")
        self.assertEqual(len(ids), 2)
        ids, _ = self.search(region="South")
        self.assertEqual(ids, [])

    def test_need_is_met_by_a_facility_or_a_service(self):
        ids, data = self.search(needs="emergency")
        self.assertEqual(ids, [self.matching_hospital.id])
        self.assertEqual(data[0]["matches"][0]["requested"], "Emergency care")
        self.assertEqual(data[0]["matches"][0]["name"], "Emergency Department")

        Service.objects.create(
            hospital=self.partial_hospital,
            name="Emergency Care",
            availability=AvailabilityStatus.AVAILABLE,
        )
        ids, _ = self.search(needs="emergency")
        self.assertEqual(len(ids), 2)

    def test_every_selected_need_must_be_met(self):
        Equipment.objects.create(
            hospital=self.partial_hospital,
            name="Dialysis Machine",
            availability=AvailabilityStatus.AVAILABLE,
            total_quantity=1,
            available_quantity=1,
        )
        ids, _ = self.search(needs=["dialysis", "emergency"])
        self.assertEqual(ids, [])
        ids, _ = self.search(needs="dialysis")
        self.assertEqual(ids, [self.partial_hospital.id])

    def test_fully_available_hospitals_come_before_limited_ones(self):
        Facility.objects.create(
            hospital=self.matching_hospital,
            name="Intensive Care Unit (ICU)",
            availability=AvailabilityStatus.LIMITED,
        )
        Facility.objects.create(
            hospital=self.partial_hospital,
            name="Intensive Care Unit (ICU)",
            availability=AvailabilityStatus.AVAILABLE,
        )
        ids, _ = self.search(needs="icu")
        self.assertEqual(ids, [self.partial_hospital.id, self.matching_hospital.id])

    def test_free_text_matches_places_and_usable_care(self):
        ids, data = self.search(q="ventilator")
        self.assertEqual(ids, [self.matching_hospital.id])
        self.assertEqual(data[0]["matches"][0]["name"], "Ventilator")

        self.assertEqual(self.search(q="breathing machine springfield")[0], [self.matching_hospital.id])
        self.assertEqual(self.search(q="ventilator shelbyville")[0], [])
        self.assertEqual(self.search(q="Beta")[0], [self.partial_hospital.id])
        self.assertEqual(self.search(q="Hidden")[0], [])

    def test_hospital_named_like_the_search_comes_first(self):
        # Both match "nairobi" and "west"; only one is called that.
        address_match = Hospital.objects.create(
            name="Aardvark Teaching Hospital", phone="+254 20 1000001",
            address="Northern Bypass, Kahawa West", city="Nairobi",
            region="Nairobi County", is_verified=True,
        )
        named = Hospital.objects.create(
            name="Nairobi West Hospital", phone="+254 20 1000002",
            address="Gandhi Avenue", city="Nairobi",
            region="Nairobi County", is_verified=True,
        )
        ids, _ = self.search(q="Nairobi West Hospital")
        self.assertEqual(ids, [named.id, address_match.id])

    def test_resource_names_must_match_exactly(self):
        self.assertEqual(self.search(services="Surgery")[0], [])
        self.assertEqual(len(self.search(services="emergency surgery")[0]), 2)

    def test_unknown_need_is_rejected(self):
        response = self.client.get(reverse("hospital-capability-search"), {"needs": "teleportation"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_care_need_list_is_public(self):
        response = self.client.get(reverse("care-need-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        keys = {item["key"] for item in response.data["needs"]}
        self.assertTrue({"emergency", "icu", "dialysis", "ventilator"} <= keys)
        self.assertEqual(len(response.data["categories"]), 4)

    def test_county_filter_matches_with_or_without_county_suffix(self):
        Hospital.objects.filter(pk=self.matching_hospital.pk).update(region="Nairobi County")
        Hospital.objects.filter(pk=self.partial_hospital.pk).update(region="Nairobi")

        for county in ("Nairobi", "nairobi county", "Nairobi County"):
            response = self.client.get(
                reverse("hospital-capability-search"),
                {"facilities": "Intensive Care Unit", "region": county},
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(len(response.data), 2, county)

        other = self.client.get(
            reverse("hospital-capability-search"),
            {"facilities": "Intensive Care Unit", "region": "Mombasa"},
        )
        self.assertEqual(other.data, [])


class ContactInquiryTests(APITestCase):
    def test_public_user_can_submit_contact_inquiry(self):
        response = self.client.post(
            reverse("contact-inquiry"),
            {
                "name": "  Sam Example  ",
                "email": "  SAM@example.com  ",
                "subject": "  Availability question  ",
                "message": "  Please update the listing.  ",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        inquiry = ContactInquiry.objects.get()
        self.assertEqual(inquiry.name, "Sam Example")
        self.assertEqual(inquiry.email, "sam@example.com")
        self.assertEqual(inquiry.subject, "Availability question")
        self.assertEqual(inquiry.message, "Please update the listing.")

    def test_contact_inquiry_requires_valid_email_and_message(self):
        response = self.client.post(
            reverse("contact-inquiry"),
            {"name": "Sam", "email": "not-an-email", "subject": "Question", "message": ""},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertIn("message", response.data)
        self.assertFalse(ContactInquiry.objects.exists())


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    FRONTEND_URL="http://localhost:5173",
    MEDIA_ROOT=TEST_PRIVATE_MEDIA,
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework_simplejwt.authentication.JWTAuthentication",),
        "DEFAULT_THROTTLE_RATES": {
            "hospital_application": "1000/day",
            "application_tracking": "1000/hour",
            "invitation_activation": "1000/hour",
        },
    },
)
class HospitalOnboardingAPITests(APITestCase):
    def setUp(self):
        self.client.defaults["REMOTE_ADDR"] = f"198.51.100.{abs(hash(self.id())) % 250 + 1}"
        self.admin = User.objects.create_user(
            username="onboardingadmin",
            email="onboardingadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.SYSTEM_ADMIN,
            is_email_verified=True,
        )
        self.values = {
            "facility_name": "Coast General Hospital",
            "facility_category": "County referral hospital",
            "facility_level": "Level 5",
            "ownership": "COUNTY_GOVERNMENT",
            "legal_entity_type": "County institution",
            "newly_constructed": False,
            "county": "Mombasa",
            "sub_county": "Mvita",
            "town": "Mombasa",
            "address": "Hospital Road",
            "landmark": "Near the county offices",
            "official_phone": "+254700000001",
            "official_email": "office@coast.example",
            "applicant_name": "Jane Applicant",
            "applicant_title": "Hospital administrator",
            "applicant_email": "jane@coast.example",
            "applicant_phone": "+254700000002",
            "applicant_is_director": False,
            "regulator_name": "Kenya Medical Practitioners and Dentists Council",
            "regulatory_registration_number": "KMPDC-REG-123",
            "regulatory_licence_number": "KMPDC-LIC-456",
            "regulatory_licence_expiry": "2030-12-31",
        }

    def tearDown(self):
        super().tearDown()
        shutil.rmtree(TEST_PRIVATE_MEDIA, ignore_errors=True)

    def submission_data(self, document_types=None):
        document_types = document_types or [
            "REGISTRATION_CERTIFICATE", "CURRENT_OPERATING_LICENSE", "LEGAL_ENTITY_PROOF",
            "APPLICANT_ID", "APPLICANT_AUTHORIZATION",
        ]
        manifest = []
        data = {"application": json.dumps(self.values)}
        for index, document_type in enumerate(document_types):
            key = f"file_{index}"
            manifest.append({"document_type": document_type, "label": document_type.replace("_", " ").title(), "file_key": key})
            data[key] = SimpleUploadedFile(f"evidence-{index}.pdf", b"%PDF-1.7\nEvidence\n%%EOF", content_type="application/pdf")
        data["documents"] = json.dumps(manifest)
        return data

    def submit_application(self):
        response = self.client.post(reverse("hospital-application-create"), self.submission_data(), format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return response.data

    def test_application_submission_is_private_and_creates_no_account_or_hospital(self):
        result = self.submit_application()
        application = HospitalApplication.objects.get(reference=result["reference"])
        self.assertEqual(application.status, HospitalApplication.Status.SUBMITTED)
        self.assertEqual(application.documents.count(), 5)
        self.assertIsNone(application.hospital_id)
        self.assertFalse(User.objects.filter(email="jane@coast.example").exists())
        self.assertFalse(Hospital.objects.filter(name="Coast General Hospital").exists())
        self.assertTrue((TEST_PRIVATE_MEDIA / application.documents.first().file.name).exists())

    def test_submission_requires_core_identity_documents_and_validates_file_type(self):
        incomplete = self.client.post(
            reverse("hospital-application-create"),
            self.submission_data(["REGISTRATION_CERTIFICATE"]),
            format="multipart",
        )
        self.assertEqual(incomplete.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(HospitalApplication.objects.count(), 0)

        bad_data = self.submission_data()
        bad_data["file_0"] = SimpleUploadedFile("malware.pdf", b"not a PDF", content_type="application/pdf")
        invalid_file = self.client.post(reverse("hospital-application-create"), bad_data, format="multipart")
        self.assertEqual(invalid_file.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(HospitalApplication.objects.count(), 0)

    def test_submission_requires_a_kenyan_county(self):
        self.values["county"] = "Atlantis"
        response = self.client.post(reverse("hospital-application-create"), self.submission_data(), format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("county", response.data)
        self.assertEqual(HospitalApplication.objects.count(), 0)

    def test_tracking_requires_reference_and_private_access_code(self):
        result = self.submit_application()
        url = reverse("hospital-application-track")
        denied = self.client.post(url, {"reference": result["reference"], "access_code": "wrong"}, format="json")
        self.assertEqual(denied.status_code, status.HTTP_404_NOT_FOUND)
        allowed = self.client.post(url, {"reference": result["reference"], "access_code": result["access_code"]}, format="json")
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertEqual(allowed.data["status"], HospitalApplication.Status.SUBMITTED)

    def test_only_system_admin_can_view_application_and_download_documents(self):
        self.submit_application()
        application = HospitalApplication.objects.first()
        document = application.documents.first()
        detail_url = reverse("system-hospital-application-detail", args=[application.id])
        denied = self.client.get(detail_url)
        self.assertIn(denied.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))
        self.client.force_authenticate(self.admin)
        allowed = self.client.get(detail_url)
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        downloaded = self.client.get(reverse("system-hospital-application-document-download", args=[document.id]))
        self.assertEqual(downloaded.status_code, status.HTTP_200_OK)
        self.assertEqual(downloaded["Cache-Control"], "private, no-store")

    def test_approval_requires_verified_documents_and_regulator_check(self):
        self.submit_application()
        application = HospitalApplication.objects.first()
        self.client.force_authenticate(self.admin)
        approval_url = reverse("system-hospital-application-approve", args=[application.id])
        response = self.client.post(approval_url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(application.hospital_id)
        self.assertFalse(Hospital.objects.filter(name=application.facility_name).exists())

    def test_replacement_request_notifies_applicant_and_accepts_a_private_replacement(self):
        result = self.submit_application()
        application = HospitalApplication.objects.get(reference=result["reference"])
        document = application.documents.get(document_type="APPLICANT_ID")
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("system-hospital-application-document-review", args=[document.id]),
            {"review_status": ApplicationDocument.ReviewStatus.REPLACEMENT_REQUIRED, "comment": "The applicant ID is not legible. Please upload a clear scan."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        application.refresh_from_db()
        self.assertEqual(application.status, HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED)
        self.assertTrue(any("Additional information required" in message.subject for message in mail.outbox))

        self.client.force_authenticate(user=None)
        replacement = self.client.post(
            reverse("hospital-application-replace-document", args=[application.reference]),
            {
                "access_code": result["access_code"],
                "document_type": "APPLICANT_ID",
                "file": SimpleUploadedFile("clear-id.png", b"\x89PNG\r\n\x1a\nvalid-image", content_type="image/png"),
            },
            format="multipart",
        )
        self.assertEqual(replacement.status_code, status.HTTP_201_CREATED, replacement.data)
        application.refresh_from_db()
        document.refresh_from_db()
        self.assertEqual(application.status, HospitalApplication.Status.UNDER_REVIEW)
        self.assertEqual(document.review_status, ApplicationDocument.ReviewStatus.REPLACED)
        self.assertEqual(application.documents.filter(document_type="APPLICANT_ID").count(), 2)

    def approve_submitted_application(self):
        self.submit_application()
        application = HospitalApplication.objects.first()
        self.client.force_authenticate(self.admin)
        for document in application.documents.all():
            self.client.post(
                reverse("system-hospital-application-document-review", args=[document.id]),
                {"review_status": ApplicationDocument.ReviewStatus.VERIFIED, "comment": "Checked."},
                format="json",
            )
        self.client.post(
            reverse("system-hospital-application-regulatory-check", args=[application.id]),
            {"verified": True, "method": "Official regulator register", "reference": "KMPDC-1", "notes": "Confirmed."},
            format="json",
        )
        approved = self.client.post(reverse("system-hospital-application-approve", args=[application.id]), {"notes": "Approved."}, format="json")
        self.assertEqual(approved.status_code, status.HTTP_201_CREATED, approved.data)
        return application

    def test_application_list_and_document_links(self):
        self.submit_application()
        self.client.post(reverse("hospital-application-create"), self.submission_data(), format="multipart")
        self.client.force_authenticate(self.admin)

        with self.assertNumQueries(1):  # one query for the whole list, however long
            listing = self.client.get(reverse("system-hospital-application-list"))
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        rows = listing.data["results"] if isinstance(listing.data, dict) else listing.data
        application = HospitalApplication.objects.first()
        self.assertEqual(
            next(row for row in rows if row["id"] == application.id)["document_count"],
            application.documents.count(),
        )

        detail = self.client.get(reverse("system-hospital-application-detail", args=[application.id]))
        document = detail.data["documents"][0]
        self.assertEqual(
            document["download_url"],
            reverse("system-hospital-application-document-download", args=[document["id"]]),
        )
        self.assertTrue(document["download_url"].startswith("/api/"))

    def test_failed_invitation_email_creates_no_invitation(self):
        application = self.approve_submitted_application()
        with mock.patch("coreapp.onboarding_views.send_mail", side_effect=OSError("SMTP server unreachable")):
            invite = self.client.post(reverse("system-hospital-application-invite", args=[application.id]), {}, format="json")
        self.assertEqual(invite.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn("could not be sent", str(invite.data["detail"]))
        self.assertFalse(HospitalAdminInvitation.objects.filter(application=application).exists())

        retry = self.client.post(reverse("system-hospital-application-invite", args=[application.id]), {}, format="json")
        self.assertEqual(retry.status_code, status.HTTP_201_CREATED, retry.data)

    def test_document_review_approval_invitation_activation_assigns_only_approved_hospital(self):
        self.submit_application()
        application = HospitalApplication.objects.first()
        self.client.force_authenticate(self.admin)
        for document in application.documents.all():
            response = self.client.post(
                reverse("system-hospital-application-document-review", args=[document.id]),
                {"review_status": ApplicationDocument.ReviewStatus.VERIFIED, "comment": "Checked against submitted record."},
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        regulatory = self.client.post(
            reverse("system-hospital-application-regulatory-check", args=[application.id]),
            {"verified": True, "method": "Official regulator register", "reference": "KMPDC-LOOKUP-789", "notes": "Facility and current annual licence confirmed."},
            format="json",
        )
        self.assertEqual(regulatory.status_code, status.HTTP_200_OK, regulatory.data)
        approved = self.client.post(reverse("system-hospital-application-approve", args=[application.id]), {"notes": "Approved for platform listing."}, format="json")
        self.assertEqual(approved.status_code, status.HTTP_201_CREATED, approved.data)
        hospital = Hospital.objects.get(pk=approved.data["hospital_id"])
        self.assertTrue(hospital.is_verified)
        self.assertTrue(hospital.is_active)
        self.assertEqual(hospital.region, "Mombasa County")
        self.assertIsNone(hospital.admin_id)
        self.assertFalse(User.objects.filter(email=application.applicant_email).exists())

        invite = self.client.post(reverse("system-hospital-application-invite", args=[application.id]), {}, format="json")
        self.assertEqual(invite.status_code, status.HTTP_201_CREATED, invite.data)
        invite_email = next(message for message in mail.outbox if "Activate your MediLocate" in message.subject)
        token = re.search(r"activate-hospital-admin\?token=([^\s]+)", invite_email.body).group(1)
        activated = self.client.post(
            reverse("hospital-admin-invitation-activate"),
            {"token": token, "username": "coastmanager", "password": "AnotherStrongPassword42!", "password_confirm": "AnotherStrongPassword42!"},
            format="json",
        )
        self.assertEqual(activated.status_code, status.HTTP_201_CREATED, activated.data)
        hospital.refresh_from_db()
        self.assertEqual(hospital.admin.username, "coastmanager")
        self.assertEqual(hospital.admin.role, User.Role.HOSPITAL_ADMIN)
        self.assertTrue(hospital.admin.is_email_verified)
        replay = self.client.post(reverse("hospital-admin-invitation-activate"), {"token": token, "username": "coastagain", "password": "AnotherStrongPassword42!", "password_confirm": "AnotherStrongPassword42!"}, format="json")
        self.assertEqual(replay.status_code, status.HTTP_400_BAD_REQUEST)


class SystemDashboardTests(APITestCase):
    def setUp(self):
        self.system_admin = User.objects.create_user(
            username="dashboardadmin",
            email="dashboard@example.com",
            password="StrongPassword123!",
            role=User.Role.SYSTEM_ADMIN,
        )
        self.hospital_admin = User.objects.create_user(
            username="dashboardhospital",
            email="hospital-dashboard@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        Hospital.objects.create(
            admin=self.hospital_admin,
            name="Dashboard Hospital",
            phone="+15550000000",
            address="1 Dashboard Way",
            city="Nairobi",
            region="Nairobi",
            is_active=True,
        )

    def test_system_admin_can_view_platform_statistics(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.get(reverse("system-dashboard"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_hospitals"], 1)
        self.assertEqual(response.data["suspended_hospitals"], 0)
        self.assertEqual(response.data["hospitals_without_location"], 1)
        self.assertEqual(response.data["total_hospital_admins"], 1)
        listing = response.data["hospitals"][0]
        self.assertEqual(listing["name"], "Dashboard Hospital")
        self.assertFalse(listing["has_location"])
        self.assertIsNone(listing["last_availability_update"])

    def test_listing_reports_latest_availability_update(self):
        hospital = Hospital.objects.get(name="Dashboard Hospital")
        Facility.objects.create(hospital=hospital, name="Laboratory", availability=AvailabilityStatus.AVAILABLE)
        latest = Service.objects.create(hospital=hospital, name="Surgery", availability=AvailabilityStatus.LIMITED)
        self.client.force_authenticate(self.system_admin)
        response = self.client.get(reverse("system-dashboard"))
        self.assertEqual(response.data["hospitals"][0]["last_availability_update"], latest.last_updated)

    def test_hospital_admin_cannot_view_platform_statistics(self):
        self.client.force_authenticate(self.hospital_admin)
        response = self.client.get(reverse("system-dashboard"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
