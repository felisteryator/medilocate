import math
import re

from django.db.models import Max
from rest_framework import permissions
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from hospitalsapp.models import (
    AvailabilityStatus,
    CapabilityUpdate,
    Equipment,
    Facility,
    Hospital,
    Service,
)
from accountsapp.models import User
from accountsapp.permissions import IsSystemAdmin
from hospitalsapp.counties import county_filter

from .models import HospitalApplication
from .care_needs import CARE_NEEDS, CARE_NEEDS_BY_KEY, CATEGORIES, need_for_resource
from .serializers import (
    CapabilitySearchQuerySerializer,
    ContactInquirySerializer,
    HospitalSearchResultSerializer,
)


SEARCH_FIELDS = {
    "facilities": (Facility, "FACILITY"),
    "equipment": (Equipment, "EQUIPMENT"),
    "services": (Service, "SERVICE"),
}
MATCHABLE_STATUSES = (
    AvailabilityStatus.AVAILABLE,
    AvailabilityStatus.LIMITED,
)
CONFIRMATION_NOTE = (
    "Availability can change; please call the hospital to confirm before traveling."
)


class ContactInquiryCreateView(generics.CreateAPIView):
    serializer_class = ContactInquirySerializer
    permission_classes = [permissions.AllowAny]


class SystemDashboardView(APIView):
    """Platform overview for system administrators.

    New hospitals arrive only through approved applications, so this reports on
    listings: whether each is public, has an administrator and a map location,
    and when its availability was last updated.
    """

    permission_classes = [IsSystemAdmin]

    def get(self, request):
        hospitals = list(Hospital.objects.select_related("admin").order_by("name", "id"))

        # Latest availability change per hospital, across all three resource kinds.
        last_updates = {}
        for model in (Facility, Equipment, Service):
            rows = model.objects.values("hospital_id").annotate(latest=Max("last_updated"))
            for row in rows:
                current = last_updates.get(row["hospital_id"])
                if current is None or row["latest"] > current:
                    last_updates[row["hospital_id"]] = row["latest"]

        updates = CapabilityUpdate.objects.select_related(
            "hospital", "changed_by"
        ).order_by("-changed_at", "-id")[:8]
        open_applications = HospitalApplication.objects.filter(status__in=[
            HospitalApplication.Status.SUBMITTED,
            HospitalApplication.Status.UNDER_REVIEW,
            HospitalApplication.Status.ADDITIONAL_INFORMATION_REQUIRED,
        ])

        return Response({
            "total_hospitals": len(hospitals),
            "listed_hospitals": sum(1 for h in hospitals if h.is_active and h.is_verified),
            "suspended_hospitals": sum(1 for h in hospitals if not h.is_active),
            "hospitals_without_admin": sum(1 for h in hospitals if h.admin_id is None),
            "hospitals_without_location": sum(1 for h in hospitals if h.latitude is None),
            "open_applications": open_applications.count(),
            "total_hospital_admins": User.objects.filter(
                role=User.Role.HOSPITAL_ADMIN,
            ).count(),
            "active_hospital_admins": User.objects.filter(
                role=User.Role.HOSPITAL_ADMIN,
                is_active=True,
            ).count(),
            "hospitals": [{
                "id": hospital.id,
                "name": hospital.name,
                "phone": hospital.phone,
                "email": hospital.email,
                "address": hospital.address,
                "city": hospital.city,
                "region": hospital.region,
                "is_active": hospital.is_active,
                "is_verified": hospital.is_verified,
                "emergency_services": hospital.emergency_services,
                "has_location": hospital.latitude is not None,
                "created_at": hospital.created_at,
                "last_availability_update": last_updates.get(hospital.id),
                "admin_username": hospital.admin.username if hospital.admin else None,
                "admin_email": hospital.admin.email if hospital.admin else None,
            } for hospital in hospitals],
            "recent_activity": [{
                "id": update.id,
                "hospital_id": update.hospital_id,
                "hospital_name": update.hospital.name,
                "capability_name": update.capability_name,
                "capability_type": update.capability_type,
                "availability": update.availability,
                "changed_by": update.changed_by.username if update.changed_by else None,
                "changed_at": update.changed_at,
            } for update in updates],
        })


def calculate_distance_km(latitude, longitude, hospital_latitude, hospital_longitude):
    earth_radius_km = 6371.0088
    latitude_delta = math.radians(float(hospital_latitude) - float(latitude))
    longitude_delta = math.radians(float(hospital_longitude) - float(longitude))
    latitude = math.radians(float(latitude))
    hospital_latitude = math.radians(float(hospital_latitude))

    haversine = (
        math.sin(latitude_delta / 2) ** 2
        + math.cos(latitude)
        * math.cos(hospital_latitude)
        * math.sin(longitude_delta / 2) ** 2
    )
    central_angle = 2 * math.atan2(
        math.sqrt(haversine),
        math.sqrt(max(0.0, 1.0 - haversine)),
    )
    return round(earth_radius_km * central_angle, 2)


SEARCH_STOPWORDS = {
    "a", "an", "and", "at", "for", "in", "me", "my", "near", "of", "the", "with",
    "hospital", "hospitals",
}


def search_tokens(text):
    return [
        token
        for token in re.findall(r"[\w&'-]+", (text or "").casefold())
        if len(token) > 1 and token not in SEARCH_STOPWORDS
    ]


def resource_search_text(capability_type, resource):
    parts = [resource.name]
    care_need = need_for_resource(capability_type, resource.name)
    if care_need:
        parts.append(care_need["label"])
        parts.extend(care_need["keywords"])
    return " ".join(parts).casefold()


def best_resource(candidates):
    """Prefer fully available resources, then the most recently confirmed one."""
    return min(
        candidates,
        key=lambda item: (
            item[1].availability != AvailabilityStatus.AVAILABLE,
            -item[1].last_updated.timestamp(),
            item[1].id,
        ),
    )


def match_data(requested, capability_type, resource):
    data = {
        "capability_type": capability_type,
        "requested": requested,
        "name": resource.name,
        "availability": resource.availability,
        "last_updated": resource.last_updated,
    }
    if capability_type == "EQUIPMENT":
        data["total_quantity"] = resource.total_quantity
        data["available_quantity"] = resource.available_quantity
        data["maintenance_quantity"] = resource.maintenance_quantity
    elif capability_type == "FACILITY" and resource.total_beds is not None:
        data["total_beds"] = resource.total_beds
        data["available_beds"] = resource.available_beds
    return data


class CareNeedListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({
            "categories": [{"key": key, "label": label} for key, label in CATEGORIES],
            "needs": [
                {"key": item["key"], "label": item["label"], "category": item["category"]}
                for item in CARE_NEEDS
            ],
        })


class HospitalCapabilitySearchView(APIView):
    """Public hospital search.

    - ``q``: free text matched against hospital name and location and against
      the names of resources that are currently usable. Every word must match.
    - ``needs``: care needs (see care_needs.py). A hospital must satisfy every
      selected need with at least one usable facility, equipment item or service.
    - ``facilities``/``equipment``/``services``: exact resource names, for API use.
    - ``region``/``city``: location filters that work on their own.
    - ``latitude``/``longitude``: sort by distance, nearest first.

    A resource is usable when it is Available or Limited (equipment also needs at
    least one available unit, and a facility that tracks beds needs a free bed). Without coordinates, hospitals that can provide
    everything requested as fully Available come first, then those whose
    information was confirmed most recently.
    """

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        query_data = {}
        for field in (*SEARCH_FIELDS, "needs", "q", "city", "region", "latitude", "longitude"):
            values = request.query_params.getlist(field)
            if field in SEARCH_FIELDS or field == "needs":
                terms = []
                seen = set()
                for value in values:
                    for term in value.split(","):
                        term = term.strip()
                        normalized = term.casefold()
                        if term and normalized not in seen:
                            terms.append(term)
                            seen.add(normalized)
                if terms:
                    query_data[field] = terms
            elif values:
                query_data[field] = values[-1].strip()

        query_serializer = CapabilitySearchQuerySerializer(data=query_data)
        query_serializer.is_valid(raise_exception=True)
        filters = query_serializer.validated_data

        hospitals = Hospital.objects.filter(is_active=True, is_verified=True)
        if filters.get("city"):
            hospitals = hospitals.filter(city__iexact=filters["city"])
        if filters.get("region"):
            hospitals = hospitals.filter(county_filter(filters["region"]))

        hospitals = list(hospitals.order_by("name", "id"))
        hospital_ids = [hospital.id for hospital in hospitals]

        # Every usable resource of the candidate hospitals, loaded once.
        usable_resources = {}
        for model, capability_type in SEARCH_FIELDS.values():
            resources = model.objects.filter(
                hospital_id__in=hospital_ids,
                availability__in=MATCHABLE_STATUSES,
            )
            if model is Equipment:
                resources = resources.filter(available_quantity__gt=0)
            elif model is Facility:
                # Facilities that track beds need a free bed to be usable.
                resources = resources.exclude(available_beds=0)
            for resource in resources:
                usable_resources.setdefault(resource.hospital_id, []).append(
                    (capability_type, resource)
                )

        # Each requirement is (label shown to the user, accepted (type, name) pairs).
        requirements = []
        for key in filters.get("needs", []):
            care_need = CARE_NEEDS_BY_KEY[key]
            requirements.append((
                care_need["label"],
                {(kind, name.casefold()) for kind, name in care_need["resources"]},
            ))
        for field, (_, capability_type) in SEARCH_FIELDS.items():
            for term in filters.get(field, []):
                requirements.append((term, {(capability_type, term.casefold())}))

        tokens = search_tokens(filters.get("q", ""))
        phrase = " ".join(tokens)

        def name_rank(hospital):
            """Hospitals named what was typed come before ones that only match
            through their address or resources: 0 the name contains the words
            in order, 1 the name contains every word, 2 otherwise."""
            if not tokens:
                return 2
            name = " ".join(search_tokens(hospital.name))
            if phrase in name:
                return 0
            return 1 if all(token in name for token in tokens) else 2

        origin = None
        if "latitude" in filters:
            origin = (filters["latitude"], filters["longitude"])

        results = []
        for hospital in hospitals:
            resources = usable_resources.get(hospital.id, [])

            matches = []
            satisfies_every_requirement = True
            for label, accepted in requirements:
                candidates = [
                    (kind, resource)
                    for kind, resource in resources
                    if (kind, resource.name.casefold()) in accepted
                ]
                if not candidates:
                    satisfies_every_requirement = False
                    break
                matches.append(match_data(label, *best_resource(candidates)))
            if not satisfies_every_requirement:
                continue

            required_matches = list(matches)
            if tokens:
                hospital_text = " ".join(
                    [hospital.name, hospital.address, hospital.city, hospital.region]
                ).casefold()
                resource_texts = [
                    (kind, resource, resource_search_text(kind, resource))
                    for kind, resource in resources
                ]
                if not all(
                    token in hospital_text
                    or any(token in text for _, _, text in resource_texts)
                    for token in tokens
                ):
                    continue
                shown = {(match["capability_type"], match["name"]) for match in matches}
                text_matches = [
                    (kind, resource)
                    for kind, resource, text in resource_texts
                    if (kind, resource.name) not in shown
                    and any(token in text and token not in hospital_text for token in tokens)
                ]
                for kind, resource in sorted(
                    text_matches,
                    key=lambda item: (
                        item[1].availability != AvailabilityStatus.AVAILABLE,
                        item[1].name.casefold(),
                    ),
                )[:4]:
                    matches.append(match_data(resource.name, kind, resource))

            distance_km = None
            if origin and hospital.latitude is not None and hospital.longitude is not None:
                distance_km = calculate_distance_km(
                    origin[0],
                    origin[1],
                    hospital.latitude,
                    hospital.longitude,
                )
            oldest_confirmation = min(
                (match["last_updated"] for match in required_matches), default=None
            )
            results.append({
                "hospital_id": hospital.id,
                "name": hospital.name,
                "phone": hospital.phone,
                "address": hospital.address,
                "city": hospital.city,
                "region": hospital.region,
                "latitude": hospital.latitude,
                "longitude": hospital.longitude,
                "emergency_services": hospital.emergency_services,
                "distance_km": distance_km,
                "confirmation_note": CONFIRMATION_NOTE,
                "matches": matches,
                "_name_rank": name_rank(hospital),
                "_rank": (
                    any(
                        match["availability"] != AvailabilityStatus.AVAILABLE
                        for match in required_matches
                    ),
                    -oldest_confirmation.timestamp() if oldest_confirmation else 0,
                ),
            })

        def sort_key(result):
            distance = result["distance_km"]
            location_rank = (distance is None, distance or 0) if origin else ()
            return (
                result["_name_rank"],
                *location_rank,
                *result["_rank"],
                result["name"].casefold(),
                result["hospital_id"],
            )

        results.sort(key=sort_key)
        serializer = HospitalSearchResultSerializer(results, many=True)
        return Response(serializer.data)
