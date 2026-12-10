from datetime import timedelta

from django.utils import timezone
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accountsapp.models import User

from .models import AvailabilityStatus, CapabilityUpdate, Equipment, Facility, Hospital


class HospitalProfileAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="hospitaladmin",
            email="admin@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        cls.other_admin = User.objects.create_user(
            username="otheradmin",
            email="other@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        cls.new_admin = User.objects.create_user(
            username="newadmin",
            email="new@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        cls.system_admin = User.objects.create_user(
            username="systemadmin",
            email="system@example.com",
            password="StrongPassword123!",
            role=User.Role.SYSTEM_ADMIN,
        )
        cls.approved_hospital = Hospital.objects.create(
            admin=cls.admin,
            name="Central Hospital",
            phone="+15550000001",
            address="1 Main Street",
            city="Springfield",
            region="North",
            latitude="10.000000",
            longitude="20.000000",
            emergency_services=True,
            is_verified=True,
        )
        cls.unverified_hospital = Hospital.objects.create(
            admin=cls.other_admin,
            name="New Hospital",
            phone="+15550000002",
            address="2 Main Street",
            city="Shelbyville",
            region="South",
        )

    def test_hospital_admin_cannot_create_hospital_record_directly(self):
        self.client.force_authenticate(self.new_admin)
        response = self.client.post(
            reverse("hospital-list"),
            {
                "name": "Community Hospital",
                "phone": "+15550000003",
                "email": "contact@community.example",
                "address": "3 Main Street",
                "city": "Springfield",
                "region": "North",
                "latitude": "11.250000",
                "longitude": "21.500000",
                "emergency_services": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Hospital.objects.filter(name="Community Hospital").exists())

    def test_hospital_admin_can_retrieve_only_their_own_profile(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse("hospital-mine"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.approved_hospital.id)

    def test_hospital_admin_can_set_map_location(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("hospital-mine"),
            {"latitude": -1.2921, "longitude": 36.8219},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.approved_hospital.refresh_from_db()
        self.assertEqual(str(self.approved_hospital.latitude), "-1.292100")

        one_sided = self.client.patch(
            reverse("hospital-mine"),
            {"latitude": None},
            format="json",
        )
        self.assertEqual(one_sided.status_code, status.HTTP_400_BAD_REQUEST)

        cleared = self.client.patch(
            reverse("hospital-mine"),
            {"latitude": None, "longitude": None},
            format="json",
        )
        self.assertEqual(cleared.status_code, status.HTTP_200_OK, cleared.data)

    def test_hospital_admin_without_profile_receives_not_found(self):
        self.client.force_authenticate(self.new_admin)
        response = self.client.get(reverse("hospital-mine"))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_hospital_mine_requires_authentication(self):
        response = self.client.get(reverse("hospital-mine"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_user_cannot_create_profile(self):
        response = self.client.post(
            reverse("hospital-list"),
            {
                "name": "Community Hospital",
                "phone": "+15550000003",
                "address": "3 Main Street",
                "city": "Springfield",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_public_list_only_shows_active_verified_hospitals(self):
        response = self.client.get(reverse("hospital-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.approved_hospital.id)

    def test_owner_can_see_unverified_hospital_but_public_cannot(self):
        response = self.client.get(
            reverse("hospital-detail", args=[self.unverified_hospital.id])
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(self.other_admin)
        response = self.client.get(
            reverse("hospital-detail", args=[self.unverified_hospital.id])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_hospital_admin_cannot_edit_another_hospital(self):
        self.client.force_authenticate(self.other_admin)
        response = self.client.patch(
            reverse("hospital-detail", args=[self.approved_hospital.id]),
            {"name": "Unauthorized Rename"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.approved_hospital.refresh_from_db()
        self.assertEqual(self.approved_hospital.name, "Central Hospital")

    def test_profile_update_cannot_set_verification_or_active_state(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("hospital-detail", args=[self.approved_hospital.id]),
            {
                "name": "Central Medical Center",
                "is_verified": False,
                "is_active": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.approved_hospital.refresh_from_db()
        self.assertEqual(self.approved_hospital.name, "Central Medical Center")
        self.assertTrue(self.approved_hospital.is_verified)
        self.assertTrue(self.approved_hospital.is_active)

    def test_location_requires_both_coordinates(self):
        self.client.force_authenticate(self.other_admin)
        response = self.client.patch(
            reverse("hospital-detail", args=[self.unverified_hospital.id]),
            {"latitude": "12.000000"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_hospital_admin_cannot_create_second_profile(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("hospital-list"),
            {
                "name": "Second Hospital",
                "phone": "+15550000004",
                "address": "4 Main Street",
                "city": "Springfield",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_public_hospital_search_and_filters(self):
        response = self.client.get(
            reverse("hospital-list"),
            {
                "search": "Central",
                "city": "springfield",
                "region": "NORTH",
                "emergency_services": "true",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.approved_hospital.id)

    def test_system_admin_can_edit_any_hospital(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.patch(
            reverse("hospital-detail", args=[self.unverified_hospital.id]),
            {"is_verified": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.unverified_hospital.refresh_from_db()
        self.assertTrue(self.unverified_hospital.is_verified)


class HospitalCapabilityAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="capabilityadmin",
            email="capabilityadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        cls.other_admin = User.objects.create_user(
            username="othercapabilityadmin",
            email="othercapabilityadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )
        cls.system_admin = User.objects.create_user(
            username="capabilitysystemadmin",
            email="capabilitysystemadmin@example.com",
            password="StrongPassword123!",
            role=User.Role.SYSTEM_ADMIN,
        )
        cls.hospital = Hospital.objects.create(
            admin=cls.admin,
            name="Verified Capability Hospital",
            phone="+15550000011",
            address="11 Main Street",
            city="Springfield",
            is_verified=True,
        )
        cls.unverified_hospital = Hospital.objects.create(
            admin=cls.other_admin,
            name="Unverified Capability Hospital",
            phone="+15550000012",
            address="12 Main Street",
            city="Shelbyville",
        )
        cls.facility = Facility.objects.create(
            hospital=cls.hospital,
            name="Intensive Care Unit",
            availability=AvailabilityStatus.AVAILABLE,
        )

    def test_owner_can_create_facility_and_initial_state_is_audited(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("hospital-facility-list", args=[self.hospital.id]),
            {"name": "Operating Theatre"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        facility = Facility.objects.get(name="Operating Theatre")
        self.assertEqual(facility.hospital, self.hospital)
        self.assertEqual(facility.availability, AvailabilityStatus.UNKNOWN)
        self.assertIsNotNone(facility.last_updated)
        update = CapabilityUpdate.objects.get(
            capability_type=CapabilityUpdate.Type.FACILITY,
            capability_id=facility.id,
        )
        self.assertEqual(update.changed_by, self.admin)
        self.assertEqual(update.availability, AvailabilityStatus.UNKNOWN)

    def test_public_can_read_only_approved_hospital_capabilities(self):
        public_response = self.client.get(
            reverse("hospital-facility-list", args=[self.hospital.id])
        )
        private_response = self.client.get(
            reverse("hospital-facility-list", args=[self.unverified_hospital.id])
        )

        self.assertEqual(public_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(public_response.data), 1)
        self.assertEqual(
            public_response.data[0]["availability"],
            AvailabilityStatus.AVAILABLE,
        )
        self.assertEqual(private_response.status_code, status.HTTP_200_OK)
        self.assertEqual(private_response.data, [])

    def test_owner_can_update_availability_and_history_is_exposed(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse(
                "hospital-facility-detail",
                args=[self.hospital.id, self.facility.id],
            ),
            {"availability": AvailabilityStatus.LIMITED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.facility.refresh_from_db()
        self.assertEqual(self.facility.availability, AvailabilityStatus.LIMITED)
        self.assertEqual(CapabilityUpdate.objects.count(), 1)

        history_response = self.client.get(
            reverse("hospital-capability-updates", args=[self.hospital.id])
        )
        self.assertEqual(history_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history_response.data), 1)
        self.assertEqual(
            history_response.data[0]["availability"],
            AvailabilityStatus.LIMITED,
        )
        self.assertEqual(history_response.data[0]["changed_by"], self.admin.username)

    def test_public_cannot_view_internal_capability_update_history(self):
        response = self.client.get(
            reverse("hospital-capability-updates", args=[self.hospital.id])
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_can_list_private_hospital_capabilities(self):
        self.client.force_authenticate(self.other_admin)
        response = self.client.get(
            reverse(
                "hospital-facility-list",
                args=[self.unverified_hospital.id],
            )
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_other_hospital_admin_cannot_change_capability(self):
        self.client.force_authenticate(self.other_admin)
        response = self.client.patch(
            reverse(
                "hospital-facility-detail",
                args=[self.hospital.id, self.facility.id],
            ),
            {"availability": AvailabilityStatus.UNAVAILABLE},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.facility.refresh_from_db()
        self.assertEqual(self.facility.availability, AvailabilityStatus.AVAILABLE)

    def test_hospital_admin_cannot_add_inventory_to_another_hospital(self):
        self.client.force_authenticate(self.other_admin)
        response = self.client.post(
            reverse("hospital-facility-list", args=[self.hospital.id]),
            {"name": "Unauthorized Operating Theatre"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            Facility.objects.filter(name="Unauthorized Operating Theatre").exists()
        )

    def test_equipment_quantity_cannot_exceed_total(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("hospital-equipment-list", args=[self.hospital.id]),
            {
                "name": "Ventilator",
                "total_quantity": 3,
                "available_quantity": 4,
                "availability": AvailabilityStatus.LIMITED,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("available_quantity", response.data)

    def test_available_equipment_needs_an_available_unit(self):
        self.client.force_authenticate(self.admin)
        url = reverse("hospital-equipment-list", args=[self.hospital.id])
        for availability in (AvailabilityStatus.AVAILABLE, AvailabilityStatus.LIMITED):
            response = self.client.post(
                url,
                {
                    "name": "MRI Machine",
                    "total_quantity": 2,
                    "available_quantity": 0,
                    "availability": availability,
                },
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("available_quantity", response.data)

        response = self.client.post(
            url,
            {
                "name": "MRI Machine",
                "total_quantity": 2,
                "available_quantity": 0,
                "availability": AvailabilityStatus.UNAVAILABLE,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_equipment_under_maintenance_counts_toward_total(self):
        self.client.force_authenticate(self.admin)
        url = reverse("hospital-equipment-list", args=[self.hospital.id])
        response = self.client.post(
            url,
            {
                "name": "Ventilator",
                "total_quantity": 5,
                "available_quantity": 4,
                "maintenance_quantity": 2,
                "availability": AvailabilityStatus.LIMITED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("maintenance_quantity", response.data)

        response = self.client.post(
            url,
            {
                "name": "Ventilator",
                "total_quantity": 5,
                "available_quantity": 1,
                "maintenance_quantity": 2,
                "availability": AvailabilityStatus.LIMITED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["maintenance_quantity"], 2)
        update = CapabilityUpdate.objects.get(
            capability_type=CapabilityUpdate.Type.EQUIPMENT,
            capability_id=response.data["id"],
        )
        self.assertEqual(update.maintenance_quantity, 2)

    def test_facility_beds_are_validated(self):
        self.client.force_authenticate(self.admin)
        url = reverse("hospital-facility-list", args=[self.hospital.id])
        invalid = [
            {"total_beds": 10},
            {"total_beds": 10, "available_beds": 11},
            {"total_beds": 10, "available_beds": 0, "availability": AvailabilityStatus.AVAILABLE},
        ]
        for beds in invalid:
            response = self.client.post(url, {"name": "Maternity Ward", **beds}, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, beds)
            self.assertIn("available_beds", response.data)

        response = self.client.post(
            url,
            {
                "name": "Maternity Ward",
                "total_beds": 10,
                "available_beds": 2,
                "availability": AvailabilityStatus.LIMITED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["available_beds"], 2)

    def test_hospital_county_is_stored_in_one_format(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("hospital-mine"),
            {"region": "nairobi"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["region"], "Nairobi County")

    def test_equipment_availability_and_quantity_changes_are_audited(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("hospital-equipment-list", args=[self.hospital.id]),
            {
                "name": "Ventilator",
                "total_quantity": 5,
                "available_quantity": 2,
                "availability": AvailabilityStatus.LIMITED,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        equipment = Equipment.objects.get(name="Ventilator")
        update = CapabilityUpdate.objects.get(
            capability_type=CapabilityUpdate.Type.EQUIPMENT,
            capability_id=equipment.id,
        )
        self.assertEqual(update.total_quantity, 5)
        self.assertEqual(update.available_quantity, 2)

        confirmed_at = timezone.now() - timedelta(hours=5)
        Equipment.objects.filter(pk=equipment.pk).update(last_updated=confirmed_at)
        response = self.client.patch(
            reverse(
                "hospital-equipment-detail",
                args=[self.hospital.id, equipment.id],
            ),
            {"description": "Portable ventilator."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        equipment.refresh_from_db()
        self.assertEqual(equipment.last_updated, confirmed_at)

        response = self.client.patch(
            reverse(
                "hospital-equipment-detail",
                args=[self.hospital.id, equipment.id],
            ),
            {"available_quantity": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        equipment.refresh_from_db()
        self.assertGreater(equipment.last_updated, confirmed_at)
        self.assertEqual(
            CapabilityUpdate.objects.filter(
                capability_type=CapabilityUpdate.Type.EQUIPMENT,
                capability_id=equipment.id,
            ).count(),
            2,
        )

    def test_description_only_change_does_not_add_availability_history(self):
        confirmed_at = timezone.now() - timedelta(hours=7)
        Facility.objects.filter(pk=self.facility.pk).update(
            last_updated=confirmed_at,
            updated_at=confirmed_at,
        )
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse(
                "hospital-facility-detail",
                args=[self.hospital.id, self.facility.id],
            ),
            {"description": "Located on the second floor."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(CapabilityUpdate.objects.count(), 0)
        self.facility.refresh_from_db()
        self.assertEqual(self.facility.last_updated, confirmed_at)
        self.assertGreater(self.facility.updated_at, confirmed_at)

        response = self.client.patch(
            reverse(
                "hospital-facility-detail",
                args=[self.hospital.id, self.facility.id],
            ),
            {"availability": AvailabilityStatus.LIMITED},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.facility.refresh_from_db()
        self.assertGreater(self.facility.last_updated, confirmed_at)
        self.assertEqual(CapabilityUpdate.objects.count(), 1)

    def test_system_admin_can_manage_capabilities(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.post(
            reverse(
                "hospital-service-list",
                args=[self.unverified_hospital.id],
            ),
            {
                "name": "Emergency Surgery",
                "availability": AvailabilityStatus.AVAILABLE,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        service_id = response.data["id"]

        response = self.client.patch(
            reverse(
                "hospital-service-detail",
                args=[self.unverified_hospital.id, service_id],
            ),
            {"availability": AvailabilityStatus.UNAVAILABLE},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unauthenticated_user_cannot_create_inventory(self):
        response = self.client.post(
            reverse("hospital-facility-list", args=[self.hospital.id]),
            {"name": "Operating Theatre"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
