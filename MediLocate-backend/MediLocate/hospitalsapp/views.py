from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound, PermissionDenied

from accountsapp.models import User

from .counties import county_filter
from .models import (
    CapabilityUpdate,
    Equipment,
    Facility,
    Hospital,
    Service,
)
from .permissions import (
    HospitalCapabilityPermission,
    HospitalProfilePermission,
    visible_hospitals_for,
)
from .serializers import (
    CapabilityUpdateSerializer,
    EquipmentSerializer,
    FacilitySerializer,
    HospitalSerializer,
    ServiceSerializer,
)


class HospitalListCreateView(generics.ListCreateAPIView):
    serializer_class = HospitalSerializer
    permission_classes = [HospitalProfilePermission]

    def get_queryset(self):
        queryset = visible_hospitals_for(self.request.user)

        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(address__icontains=search)
                | Q(city__icontains=search)
                | Q(region__icontains=search)
            )

        city = self.request.query_params.get("city")
        if city:
            queryset = queryset.filter(city__iexact=city.strip())

        region = self.request.query_params.get("region")
        if region and region.strip():
            queryset = queryset.filter(county_filter(region))

        emergency_services = self.request.query_params.get("emergency_services")
        if emergency_services in ("true", "false"):
            queryset = queryset.filter(
                emergency_services=emergency_services == "true"
            )

        return queryset

    def perform_create(self, serializer):
        serializer.save(admin=self.request.user)


class HospitalDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = HospitalSerializer
    permission_classes = [HospitalProfilePermission]

    def get_queryset(self):
        return visible_hospitals_for(self.request.user)


class HospitalMineView(generics.RetrieveUpdateAPIView):
    serializer_class = HospitalSerializer
    permission_classes = [permissions.IsAuthenticated, HospitalProfilePermission]

    def get_queryset(self):
        return Hospital.objects.filter(admin=self.request.user)

    def get_object(self):
        hospital = get_object_or_404(self.get_queryset())
        self.check_object_permissions(self.request, hospital)
        return hospital


def record_capability_update(instance, user, capability_type):
    values = {
        "hospital": instance.hospital,
        "capability_type": capability_type,
        "capability_id": instance.pk,
        "capability_name": instance.name,
        "availability": instance.availability,
        "changed_by": user,
    }
    if isinstance(instance, Equipment):
        values["total_quantity"] = instance.total_quantity
        values["available_quantity"] = instance.available_quantity
        values["maintenance_quantity"] = instance.maintenance_quantity
    elif isinstance(instance, Facility) and instance.total_beds is not None:
        values["total_quantity"] = instance.total_beds
        values["available_quantity"] = instance.available_beds
    CapabilityUpdate.objects.create(**values)


AVAILABILITY_FIELDS = (
    "availability",
    "total_quantity",
    "available_quantity",
    "maintenance_quantity",
    "total_beds",
    "available_beds",
)


def availability_snapshot(instance):
    return tuple(getattr(instance, field, None) for field in AVAILABILITY_FIELDS)


class HospitalCapabilityListCreateView(generics.ListCreateAPIView):
    permission_classes = [HospitalCapabilityPermission]
    capability_model = None
    serializer_class = None
    capability_type = None

    def get_queryset(self):
        hospital_queryset = visible_hospitals_for(self.request.user)
        return self.capability_model.objects.filter(
            hospital__in=hospital_queryset,
            hospital_id=self.kwargs["hospital_pk"],
        ).select_related("hospital")

    def perform_create(self, serializer):
        hospital = visible_hospitals_for(self.request.user).filter(
            pk=self.kwargs["hospital_pk"]
        ).first()
        if hospital is None:
            raise NotFound("Hospital not found.")
        if (
            self.request.user.role != User.Role.SYSTEM_ADMIN
            and hospital.admin_id != self.request.user.id
        ):
            raise PermissionDenied("You can only manage your hospital's inventory.")

        instance = serializer.save(hospital=hospital)
        record_capability_update(
            instance,
            self.request.user,
            self.capability_type,
        )


class HospitalCapabilityDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [HospitalCapabilityPermission]
    capability_model = None
    serializer_class = None

    def get_queryset(self):
        hospital_queryset = visible_hospitals_for(self.request.user)
        return self.capability_model.objects.filter(
            hospital__in=hospital_queryset,
            hospital_id=self.kwargs["hospital_pk"],
        ).select_related("hospital")

    def perform_update(self, serializer):
        instance = self.get_object()
        previous = availability_snapshot(instance)
        instance = serializer.save()
        if availability_snapshot(instance) != previous:
            record_capability_update(
                instance,
                self.request.user,
                self.capability_type,
            )


class FacilityListCreateView(HospitalCapabilityListCreateView):
    capability_model = Facility
    serializer_class = FacilitySerializer
    capability_type = CapabilityUpdate.Type.FACILITY


class FacilityDetailView(HospitalCapabilityDetailView):
    capability_model = Facility
    serializer_class = FacilitySerializer
    capability_type = CapabilityUpdate.Type.FACILITY


class EquipmentListCreateView(HospitalCapabilityListCreateView):
    capability_model = Equipment
    serializer_class = EquipmentSerializer
    capability_type = CapabilityUpdate.Type.EQUIPMENT


class EquipmentDetailView(HospitalCapabilityDetailView):
    capability_model = Equipment
    serializer_class = EquipmentSerializer
    capability_type = CapabilityUpdate.Type.EQUIPMENT


class ServiceListCreateView(HospitalCapabilityListCreateView):
    capability_model = Service
    serializer_class = ServiceSerializer
    capability_type = CapabilityUpdate.Type.SERVICE


class ServiceDetailView(HospitalCapabilityDetailView):
    capability_model = Service
    serializer_class = ServiceSerializer
    capability_type = CapabilityUpdate.Type.SERVICE


class CapabilityUpdateListView(generics.ListAPIView):
    serializer_class = CapabilityUpdateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = CapabilityUpdate.objects.filter(
            hospital_id=self.kwargs["hospital_pk"],
        )
        user = self.request.user
        if user.role != User.Role.SYSTEM_ADMIN:
            queryset = queryset.filter(hospital__admin=user)
        return queryset.select_related("changed_by")
