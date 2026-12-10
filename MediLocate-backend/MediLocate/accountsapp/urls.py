from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from coreapp.onboarding_views import HospitalAdminInvitationActivationView

from .views import (
    LogoutView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    SystemAdminUserDetailView,
    SystemAdminUserListView,
    UserProfileView,
    VerifiedLoginView,
)

# Accounts are created only by `createsuperuser` (system administrators) or by
# accepting a hospital administrator invitation. There is no public sign-up.
urlpatterns = [
    path("invitations/activate/", HospitalAdminInvitationActivationView.as_view(), name="hospital-admin-invitation-activate"),
    path("login/", VerifiedLoginView.as_view(), name="account-login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="account-token-refresh"),
    path("profile/", UserProfileView.as_view(), name="account-profile"),
    path("admin/users/", SystemAdminUserListView.as_view(), name="system-admin-user-list"),
    path("admin/users/<int:pk>/", SystemAdminUserDetailView.as_view(), name="system-admin-user-detail"),
    path("password/change/", PasswordChangeView.as_view(), name="account-password-change"),
    path("logout/", LogoutView.as_view(), name="account-logout"),
    path("password/reset/", PasswordResetRequestView.as_view(), name="account-password-reset"),
    path("password/reset/confirm/", PasswordResetConfirmView.as_view(), name="account-password-reset-confirm"),
]
