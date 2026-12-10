from django.urls import path

from .onboarding_views import (
    HospitalApplicationCreateView,
    HospitalApplicationReplaceDocumentView,
    HospitalApplicationTrackView,
    SystemApplicationApproveView,
    SystemApplicationDocumentDownloadView,
    SystemApplicationDocumentReviewView,
    SystemApplicationInviteView,
    SystemApplicationRegulatoryCheckView,
    SystemApplicationStatusView,
    SystemHospitalApplicationDetailView,
    SystemHospitalApplicationListView,
)
from .views import CareNeedListView, ContactInquiryCreateView, HospitalCapabilitySearchView, SystemDashboardView


urlpatterns = [
    path("hospital-applications/", HospitalApplicationCreateView.as_view(), name="hospital-application-create"),
    path("hospital-applications/track/", HospitalApplicationTrackView.as_view(), name="hospital-application-track"),
    path("hospital-applications/<str:reference>/documents/", HospitalApplicationReplaceDocumentView.as_view(), name="hospital-application-replace-document"),
    path("admin/hospital-applications/", SystemHospitalApplicationListView.as_view(), name="system-hospital-application-list"),
    path("admin/hospital-applications/<int:pk>/", SystemHospitalApplicationDetailView.as_view(), name="system-hospital-application-detail"),
    path("admin/hospital-applications/<int:pk>/status/", SystemApplicationStatusView.as_view(), name="system-hospital-application-status"),
    path("admin/hospital-applications/<int:pk>/regulatory-check/", SystemApplicationRegulatoryCheckView.as_view(), name="system-hospital-application-regulatory-check"),
    path("admin/hospital-applications/<int:pk>/approve/", SystemApplicationApproveView.as_view(), name="system-hospital-application-approve"),
    path("admin/hospital-applications/<int:pk>/invite/", SystemApplicationInviteView.as_view(), name="system-hospital-application-invite"),
    path("admin/hospital-applications/documents/<int:document_id>/review/", SystemApplicationDocumentReviewView.as_view(), name="system-hospital-application-document-review"),
    path("admin/hospital-applications/documents/<int:document_id>/download/", SystemApplicationDocumentDownloadView.as_view(), name="system-hospital-application-document-download"),
    path("contact/", ContactInquiryCreateView.as_view(), name="contact-inquiry"),
    path("needs/", CareNeedListView.as_view(), name="care-need-list"),
    path("system-dashboard/", SystemDashboardView.as_view(), name="system-dashboard"),
    path(
        "hospitals/",
        HospitalCapabilitySearchView.as_view(),
        name="hospital-capability-search",
    ),
]
