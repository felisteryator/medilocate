from django.urls import path

from .views import (
    CapabilityUpdateListView,
    EquipmentDetailView,
    EquipmentListCreateView,
    FacilityDetailView,
    FacilityListCreateView,
    HospitalDetailView,
    HospitalListCreateView,
    HospitalMineView,
    ServiceDetailView,
    ServiceListCreateView,
)


urlpatterns = [
    path("mine/", HospitalMineView.as_view(), name="hospital-mine"),
    path("", HospitalListCreateView.as_view(), name="hospital-list"),
    path("<int:pk>/", HospitalDetailView.as_view(), name="hospital-detail"),
    path(
        "<int:hospital_pk>/facilities/",
        FacilityListCreateView.as_view(),
        name="hospital-facility-list",
    ),
    path(
        "<int:hospital_pk>/facilities/<int:pk>/",
        FacilityDetailView.as_view(),
        name="hospital-facility-detail",
    ),
    path(
        "<int:hospital_pk>/equipment/",
        EquipmentListCreateView.as_view(),
        name="hospital-equipment-list",
    ),
    path(
        "<int:hospital_pk>/equipment/<int:pk>/",
        EquipmentDetailView.as_view(),
        name="hospital-equipment-detail",
    ),
    path(
        "<int:hospital_pk>/services/",
        ServiceListCreateView.as_view(),
        name="hospital-service-list",
    ),
    path(
        "<int:hospital_pk>/services/<int:pk>/",
        ServiceDetailView.as_view(),
        name="hospital-service-detail",
    ),
    path(
        "<int:hospital_pk>/updates/",
        CapabilityUpdateListView.as_view(),
        name="hospital-capability-updates",
    ),
]
