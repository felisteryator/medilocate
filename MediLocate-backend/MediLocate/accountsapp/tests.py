from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    FRONTEND_URL="http://localhost:3000",
)
class AccountAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="hospitaladmin",
            email="admin@example.com",
            first_name="Hospital",
            last_name="Admin",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
            is_email_verified=True,
        )

    def authenticate(self, user=None):
        user = user or self.user
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def test_there_is_no_public_sign_up(self):
        response = self.client.post(
            "/api/accounts/register/",
            {"username": "newadmin", "email": "new@example.com", "password": "DifferentPassword123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(User.objects.filter(username="newadmin").exists())

    def test_created_superuser_gets_system_admin_role(self):
        superuser = User.objects.create_superuser(
            username="createdsuperuser",
            email="createdsuperuser@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )

        self.assertEqual(superuser.role, User.Role.SYSTEM_ADMIN)
        self.assertTrue(superuser.is_email_verified)
        self.assertTrue(superuser.is_staff)
        self.assertTrue(superuser.is_superuser)

    def test_jwt_login_and_profile(self):
        login_response = self.client.post(
            reverse("account-login"),
            {"username": "hospitaladmin", "password": "StrongPassword123!"},
            format="json",
        )

        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_response.data)
        self.assertIn("refresh", login_response.data)

        self.authenticate()
        profile_response = self.client.get(reverse("account-profile"))

        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data["username"], "hospitaladmin")
        self.assertEqual(profile_response.data["role"], User.Role.HOSPITAL_ADMIN)

    def test_profile_update_cannot_change_identity_or_role(self):
        self.authenticate()
        response = self.client.patch(
            reverse("account-profile"),
            {
                "first_name": "Updated",
                "username": "changed",
                "role": User.Role.SYSTEM_ADMIN,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Updated")
        self.assertEqual(self.user.username, "hospitaladmin")
        self.assertEqual(self.user.role, User.Role.HOSPITAL_ADMIN)

    def test_password_change_updates_password(self):
        self.authenticate()
        response = self.client.post(
            reverse("account-password-change"),
            {
                "current_password": "StrongPassword123!",
                "new_password": "NewStrongPassword456!",
                "new_password_confirm": "NewStrongPassword456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPassword456!"))

    def test_unverified_user_cannot_login(self):
        self.user.is_email_verified = False
        self.user.save(update_fields=["is_email_verified"])

        response = self.client.post(
            reverse("account-login"),
            {"username": "hospitaladmin", "password": "StrongPassword123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_blacklists_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)
        self.authenticate()

        response = self.client.post(
            reverse("account-logout"),
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_password_reset_confirm_updates_password(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)

        response = self.client.post(
            reverse("account-password-reset-confirm"),
            {
                "uid": uid,
                "token": token,
                "new_password": "ResetPassword789!",
                "new_password_confirm": "ResetPassword789!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ResetPassword789!"))

    def test_password_reset_request_is_account_enumeration_safe(self):
        known_response = self.client.post(
            reverse("account-password-reset"),
            {"email": "admin@example.com"},
            format="json",
        )
        unknown_response = self.client.post(
            reverse("account-password-reset"),
            {"email": "unknown@example.com"},
            format="json",
        )

        self.assertEqual(known_response.status_code, status.HTTP_200_OK)
        self.assertEqual(unknown_response.status_code, status.HTTP_200_OK)
        self.assertEqual(known_response.data["detail"], unknown_response.data["detail"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("reset-password", mail.outbox[0].body)

    def test_invalid_password_reset_token_is_rejected(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))

        response = self.client.post(
            reverse("account-password-reset-confirm"),
            {
                "uid": uid,
                "token": "invalid-token",
                "new_password": "ResetPassword789!",
                "new_password_confirm": "ResetPassword789!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", response.data)

    def test_login_rejects_invalid_password(self):
        response = self.client.post(
            reverse("account-login"),
            {"username": "hospitaladmin", "password": "WrongPassword123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logged_out_refresh_token_is_rejected(self):
        refresh = RefreshToken.for_user(self.user)
        self.authenticate()

        logout_response = self.client.post(
            reverse("account-logout"),
            {"refresh": str(refresh)},
            format="json",
        )
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        refresh_response = self.client.post(
            reverse("account-token-refresh"),
            {"refresh": str(refresh)},
            format="json",
        )
        self.assertIn(
            refresh_response.status_code,
            (status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED),
        )


class SystemAdminUserManagementTests(APITestCase):
    def setUp(self):
        self.system_admin = User.objects.create_user(
            username="platformadmin",
            email="platform@example.com",
            password="StrongPassword123!",
            role=User.Role.SYSTEM_ADMIN,
        )
        self.hospital_admin = User.objects.create_user(
            username="managedhospital",
            email="managed@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
        )

    def test_system_admin_can_list_and_search_accounts(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.get(reverse("system-admin-user-list"), {"search": "managed"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.hospital_admin.id)
        self.assertNotIn("password", response.data[0])

    def test_hospital_admin_cannot_list_accounts(self):
        self.client.force_authenticate(self.hospital_admin)
        response = self.client.get(reverse("system-admin-user-list"))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_system_admin_can_deactivate_hospital_account(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.patch(
            reverse("system-admin-user-detail", args=[self.hospital_admin.id]),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.hospital_admin.refresh_from_db()
        self.assertFalse(self.hospital_admin.is_active)

    def test_last_active_system_admin_cannot_deactivate_themselves(self):
        self.client.force_authenticate(self.system_admin)
        response = self.client.patch(
            reverse("system-admin-user-detail", args=[self.system_admin.id]),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("is_active", response.data)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    FRONTEND_URL="http://localhost:5173",
)
class AccountFollowUpTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="followupuser",
            email="followup@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
            is_email_verified=False,
        )
        self.verified_user = User.objects.create_user(
            username="verifiedfollowup",
            email="verified-followup@example.com",
            password="StrongPassword123!",
            role=User.Role.HOSPITAL_ADMIN,
            is_email_verified=True,
        )

    def test_password_reset_request_sends_link_for_matching_account(self):
        response = self.client.post(
            reverse("account-password-reset"),
            {"email": self.user.email},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/reset-password/?uid=", mail.outbox[0].body)

    def test_password_reset_confirm_changes_password(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        response = self.client.post(
            reverse("account-password-reset-confirm"),
            {
                "uid": uid,
                "token": token,
                "new_password": "NewStrongPassword789!",
                "new_password_confirm": "NewStrongPassword789!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPassword789!"))

    def test_authenticated_user_can_change_password(self):
        self.client.force_authenticate(self.verified_user)
        response = self.client.post(
            reverse("account-password-change"),
            {
                "current_password": "StrongPassword123!",
                "new_password": "AnotherStrongPassword789!",
                "new_password_confirm": "AnotherStrongPassword789!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.verified_user.refresh_from_db()
        self.assertTrue(self.verified_user.check_password("AnotherStrongPassword789!"))
