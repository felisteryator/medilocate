"""Add sample hospitals across Kenya for development and demonstrations.

Usage:
    python manage.py seed_sample_hospitals            # add any that are missing
    python manage.py seed_sample_hospitals --remove   # delete the sample hospitals
    python manage.py seed_sample_hospitals --detail   # add bed and maintenance
                                                      # numbers to existing samples

The hospitals are real public hospitals, placed at approximate town-level
coordinates. Their availability is generated sample data and their phone
number is a placeholder: neither has been confirmed by the hospital. Every
sample hospital's description says so. A hospital that already exists (matched
by name) is left untouched.
"""

import random

from django.core.management.base import BaseCommand
from django.db import transaction

from hospitalsapp.models import AvailabilityStatus, Equipment, Facility, Hospital, Service

SAMPLE_NOTE = (
    "Sample listing for testing MediLocate. Contact details and availability "
    "have not been confirmed by the hospital."
)
PLACEHOLDER_PHONE = "+254 700 000 000"

# (name, town, county, address, latitude, longitude, size)
# size: "referral" hospitals list most kinds of care, "county" hospitals fewer.
SAMPLE_HOSPITALS = [
    ("Coast General Teaching and Referral Hospital", "Mombasa", "Mombasa County", "Moi Avenue", -4.0435, 39.6682, "referral"),
    ("Malindi Sub-County Hospital", "Malindi", "Kilifi County", "Lamu Road", -3.2192, 40.1169, "county"),
    ("Jaramogi Oginga Odinga Teaching and Referral Hospital", "Kisumu", "Kisumu County", "Kakamega Road", -0.0917, 34.7680, "referral"),
    ("Moi Teaching and Referral Hospital", "Eldoret", "Uasin Gishu County", "Nandi Road", 0.5143, 35.2698, "referral"),
    ("Nakuru Level 5 Hospital", "Nakuru", "Nakuru County", "Hospital Road", -0.2833, 36.0667, "referral"),
    ("Naivasha County Referral Hospital", "Naivasha", "Nakuru County", "Moi South Lake Road", -0.7167, 36.4333, "county"),
    ("Kakamega County General Hospital", "Kakamega", "Kakamega County", "Hospital Road", 0.2827, 34.7519, "county"),
    ("Bungoma County Referral Hospital", "Bungoma", "Bungoma County", "Hospital Road", 0.5635, 34.5606, "county"),
    ("Kisii Teaching and Referral Hospital", "Kisii", "Kisii County", "Hospital Road", -0.6817, 34.7680, "referral"),
    ("Kericho County Referral Hospital", "Kericho", "Kericho County", "Hospital Road", -0.3677, 35.2831, "county"),
    ("Kitale County Referral Hospital", "Kitale", "Trans Nzoia County", "Hospital Road", 1.0157, 35.0062, "county"),
    ("Nyeri County Referral Hospital", "Nyeri", "Nyeri County", "Hospital Road", -0.4201, 36.9476, "referral"),
    ("Nanyuki Teaching and Referral Hospital", "Nanyuki", "Laikipia County", "Hospital Road", 0.0167, 37.0733, "county"),
    ("Meru Teaching and Referral Hospital", "Meru", "Meru County", "Hospital Road", 0.0470, 37.6559, "referral"),
    ("Embu Level 5 Hospital", "Embu", "Embu County", "Hospital Road", -0.5310, 37.4500, "referral"),
    ("Machakos Level 5 Hospital", "Machakos", "Machakos County", "Hospital Road", -1.5177, 37.2634, "referral"),
    ("Garissa County Referral Hospital", "Garissa", "Garissa County", "Hospital Road", -0.4532, 39.6461, "county"),
    ("Lodwar County Referral Hospital", "Lodwar", "Turkana County", "Hospital Road", 3.1191, 35.5973, "county"),
]

# Names come from the same lists the dashboard and search use.
CORE_FACILITIES = ["Emergency Department", "Laboratory", "Maternity Ward", "General Ward", "Outpatient Clinic", "Pharmacy"]
CORE_SERVICES = ["Emergency Care", "Laboratory Services", "Maternity Services", "Pharmacy Services", "Surgery"]
OPTIONAL_FACILITIES = [
    "Intensive Care Unit (ICU)", "Operating Theatre", "Radiology Department",
    "Neonatal Intensive Care Unit (NICU)", "Dialysis Unit", "Blood Bank",
    "Isolation Ward", "Paediatric Ward", "Burn Unit",
]
OPTIONAL_SERVICES = [
    "Radiology Services", "Intensive Care", "Paediatrics", "Cardiology", "Oncology",
    "Dialysis", "Blood Transfusion", "Orthopaedics", "Mental Health Services", "Dental Care",
]
EQUIPMENT = [
    "Ventilator", "X-ray Machine", "MRI Machine", "Ultrasound Machine", "Oxygen Concentrator",
    "Patient Monitor", "CT Scanner", "Dialysis Machine", "Infusion Pump", "Defibrillator",
    "Anaesthesia Machine", "ECG Machine", "Incubator", "Suction Machine",
]
# Dependent items: only list the second if the hospital has the first.
REQUIRES = {
    "Dialysis Unit": ["Dialysis", "Dialysis Machine"],
    "Intensive Care Unit (ICU)": ["Intensive Care", "Ventilator"],
    "Neonatal Intensive Care Unit (NICU)": ["Incubator"],
    "Radiology Department": ["Radiology Services", "X-ray Machine", "Ultrasound Machine"],
    "Blood Bank": ["Blood Transfusion"],
    "Paediatric Ward": ["Paediatrics"],
}


# Facilities that have beds, with the (smallest, largest) bed count at a referral
# hospital. County hospitals get about half.
BED_FACILITIES = {
    "General Ward": (40, 120),
    "Maternity Ward": (20, 60),
    "Paediatric Ward": (15, 40),
    "Isolation Ward": (6, 20),
    "Intensive Care Unit (ICU)": (4, 12),
    "Neonatal Intensive Care Unit (NICU)": (6, 20),
    "Burn Unit": (4, 12),
}


def add_sample_detail(hospital, size):
    """Give a sample hospital's facilities beds and its equipment maintenance numbers.

    Uses update() so the sample "last updated" dates stay as they were. Only fills
    in records that have no beds or maintenance yet.
    """
    rng = random.Random(f"{hospital.name} detail")
    scale = 1 if size == "referral" else 0.5
    for facility in hospital.facility_items.filter(name__in=BED_FACILITIES, total_beds__isnull=True):
        low, high = BED_FACILITIES[facility.name]
        total = max(2, round(rng.randint(low, high) * scale))
        if facility.availability == AvailabilityStatus.UNAVAILABLE:
            free = 0
        elif facility.availability == AvailabilityStatus.LIMITED:
            free = rng.randint(1, max(1, total // 5))
        else:
            free = rng.randint(max(1, total // 4), max(1, total // 2))
        Facility.objects.filter(pk=facility.pk).update(total_beds=total, available_beds=free)

    for item in hospital.equipment_items.filter(maintenance_quantity=0):
        spare = item.total_quantity - item.available_quantity
        if item.availability == AvailabilityStatus.UNAVAILABLE and item.total_quantity and rng.random() < 0.5:
            Equipment.objects.filter(pk=item.pk).update(
                availability=AvailabilityStatus.MAINTENANCE,
                maintenance_quantity=item.total_quantity,
            )
        elif spare > 0 and rng.random() < 0.3:
            Equipment.objects.filter(pk=item.pk).update(maintenance_quantity=rng.randint(1, spare))


def status_for(rng):
    roll = rng.random()
    if roll < 0.7:
        return AvailabilityStatus.AVAILABLE
    if roll < 0.9:
        return AvailabilityStatus.LIMITED
    return AvailabilityStatus.UNAVAILABLE


def plan_resources(rng, size):
    share = 0.8 if size == "referral" else 0.4
    facilities = list(CORE_FACILITIES) + [name for name in OPTIONAL_FACILITIES if rng.random() < share]
    services = list(CORE_SERVICES) + [name for name in OPTIONAL_SERVICES if rng.random() < share]
    equipment = [name for name in EQUIPMENT if rng.random() < share + 0.1]

    for parent, children in REQUIRES.items():
        if parent in facilities:
            for child in children:
                target = equipment if child in EQUIPMENT else services
                if child not in target:
                    target.append(child)
        else:
            services[:] = [name for name in services if name not in children]
            equipment[:] = [name for name in equipment if name not in children]
    return facilities, equipment, services


class Command(BaseCommand):
    help = "Add sample hospitals across Kenya (or remove them with --remove)."

    def add_arguments(self, parser):
        parser.add_argument("--remove", action="store_true", help="Delete the sample hospitals instead.")
        parser.add_argument(
            "--detail",
            action="store_true",
            help="Add bed and maintenance numbers to sample hospitals that already exist.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        names = [entry[0] for entry in SAMPLE_HOSPITALS]
        if options["remove"]:
            sample = Hospital.objects.filter(name__in=names, description=SAMPLE_NOTE)
            count = sample.count()
            sample.delete()
            self.stdout.write(self.style.SUCCESS(f"Removed {count} sample hospitals."))
            return

        if options["detail"]:
            sizes = {entry[0]: entry[6] for entry in SAMPLE_HOSPITALS}
            sample = Hospital.objects.filter(name__in=names, description=SAMPLE_NOTE)
            for hospital in sample:
                add_sample_detail(hospital, sizes[hospital.name])
            self.stdout.write(self.style.SUCCESS(f"Added detail to {sample.count()} sample hospitals."))
            return

        created = 0
        for name, town, county, address, latitude, longitude, size in SAMPLE_HOSPITALS:
            if Hospital.objects.filter(name__iexact=name).exists():
                self.stdout.write(f"Skipped {name} (already exists).")
                continue

            hospital = Hospital.objects.create(
                name=name,
                description=SAMPLE_NOTE,
                phone=PLACEHOLDER_PHONE,
                address=address,
                city=town,
                region=county,
                latitude=latitude,
                longitude=longitude,
                emergency_services=True,
                is_active=True,
                is_verified=True,
            )
            rng = random.Random(name)
            facilities, equipment, services = plan_resources(rng, size)
            for item in facilities:
                Facility.objects.create(hospital=hospital, name=item, availability=status_for(rng))
            for item in services:
                Service.objects.create(hospital=hospital, name=item, availability=status_for(rng))
            for item in equipment:
                total = rng.randint(1, 8 if size == "referral" else 3)
                status = status_for(rng)
                available = 0 if status == AvailabilityStatus.UNAVAILABLE else rng.randint(1, total)
                if status == AvailabilityStatus.AVAILABLE and available < total / 2:
                    status = AvailabilityStatus.LIMITED
                Equipment.objects.create(
                    hospital=hospital,
                    name=item,
                    availability=status,
                    total_quantity=total,
                    available_quantity=available,
                )
            add_sample_detail(hospital, size)
            created += 1
            self.stdout.write(
                f"Added {name} ({town}): {len(facilities)} facilities, "
                f"{len(equipment)} equipment, {len(services)} services."
            )

        self.stdout.write(self.style.SUCCESS(f"Added {created} sample hospitals."))
