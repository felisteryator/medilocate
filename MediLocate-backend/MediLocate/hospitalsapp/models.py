from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class AvailabilityStatus(models.TextChoices):
    AVAILABLE = "AVAILABLE", "Available"
    LIMITED = "LIMITED", "Limited"
    MAINTENANCE = "MAINTENANCE", "Under maintenance"
    UNAVAILABLE = "UNAVAILABLE", "Unavailable"
    UNKNOWN = "UNKNOWN", "Unknown"


class Hospital(models.Model):
    admin = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="hospital",
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    emergency_services = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class HospitalCapability(models.Model):
    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name="%(class)s_items",
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    availability = models.CharField(
        max_length=20,
        choices=AvailabilityStatus.choices,
        default=AvailabilityStatus.UNKNOWN,
    )
    last_updated = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["name", "id"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and not update_fields:
            return super().save(*args, **kwargs)

        tracked_fields = {
            field.name
            for field in self._meta.concrete_fields
            if field.name in {
                "availability",
                "total_quantity",
                "available_quantity",
                "maintenance_quantity",
                "total_beds",
                "available_beds",
            }
        }
        changed_availability = False
        if not self._state.adding and self.pk:
            previous = (
                self.__class__.objects.filter(pk=self.pk)
                .values(*tracked_fields)
                .first()
            )
            if previous:
                persisted_fields = (
                    set(update_fields) if update_fields is not None else tracked_fields
                )
                changed_availability = any(
                    field in persisted_fields
                    and previous[field] != getattr(self, field)
                    for field in tracked_fields
                )

        if update_fields is not None:
            update_fields = set(update_fields)
            update_fields.add("updated_at")
            if changed_availability:
                update_fields.add("last_updated")
            kwargs["update_fields"] = update_fields

        if changed_availability:
            self.last_updated = timezone.now()

        return super().save(*args, **kwargs)


class Facility(HospitalCapability):
    # Optional: only facilities with beds (wards, ICU, maternity) use these.
    total_beds = models.PositiveIntegerField(null=True, blank=True)
    available_beds = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["name", "id"]
        verbose_name = "facility"
        verbose_name_plural = "facilities"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(total_beds__isnull=True, available_beds__isnull=True)
                    | Q(
                        total_beds__isnull=False,
                        available_beds__isnull=False,
                        available_beds__lte=F("total_beds"),
                    )
                ),
                name="facility_beds_consistent",
            ),
        ]


class Equipment(HospitalCapability):
    total_quantity = models.PositiveIntegerField(default=0)
    available_quantity = models.PositiveIntegerField(default=0)
    maintenance_quantity = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    available_quantity__lte=F("total_quantity")
                    - F("maintenance_quantity")
                ),
                name="equipment_available_not_over_total",
            ),
        ]


class Service(HospitalCapability):
    pass


class CapabilityUpdate(models.Model):
    class Type(models.TextChoices):
        FACILITY = "FACILITY", "Facility"
        EQUIPMENT = "EQUIPMENT", "Equipment"
        SERVICE = "SERVICE", "Service"

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name="capability_updates",
    )
    capability_type = models.CharField(max_length=20, choices=Type.choices)
    capability_id = models.PositiveIntegerField()
    capability_name = models.CharField(max_length=200)
    availability = models.CharField(
        max_length=20,
        choices=AvailabilityStatus.choices,
    )
    total_quantity = models.PositiveIntegerField(null=True, blank=True)
    available_quantity = models.PositiveIntegerField(null=True, blank=True)
    # Equipment only. For facilities with beds, total/available_quantity hold beds.
    maintenance_quantity = models.PositiveIntegerField(null=True, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="capability_updates",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at", "-id"]

    def __str__(self):
        return f"{self.capability_name} update at {self.changed_at}"
