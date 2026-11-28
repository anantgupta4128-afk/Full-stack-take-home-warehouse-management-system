from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import Q


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin"
        AUDITOR = "auditor"
        TECHNICIAN = "technician"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.AUDITOR)


class Location(models.Model):
    code = models.CharField(max_length=2, unique=True)   # "A1".."E5"
    is_transfer_point = models.BooleanField(default=False)

    def __str__(self):
        return self.code


class Pallet(models.Model):
    class Status(models.TextChoices):
        STORED = "stored"
        UNLOADED = "unloaded"

    pallet_number = models.CharField(max_length=50)
    barcode = models.CharField(max_length=100)
    product_name = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField()
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="pallets")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.STORED)
    loaded_at = models.DateTimeField(auto_now_add=True)
    unloaded_at = models.DateTimeField(null=True, blank=True)
    loaded_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+")
    unloaded_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        constraints = [
            # ek location par ek hi stored pallet
            models.UniqueConstraint(
                fields=["location"], condition=Q(status="stored"),
                name="one_stored_pallet_per_location",
            ),
            # stored pallets mein duplicate number/barcode nahi
            models.UniqueConstraint(
                fields=["pallet_number"], condition=Q(status="stored"),
                name="unique_stored_pallet_number",
            ),
            models.UniqueConstraint(
                fields=["barcode"], condition=Q(status="stored"),
                name="unique_stored_barcode",
            ),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="quantity_positive"),
        ]

    def __str__(self):
        return f"{self.pallet_number} @ {self.location} ({self.status})"


class Shuttle(models.Model):
    identifier = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=30, default="idle")
    battery_percent = models.PositiveSmallIntegerField(validators=[MaxValueValidator(100)])


class OccupancySnapshot(models.Model):
    date = models.DateField(unique=True)
    occupied = models.PositiveSmallIntegerField()
    free = models.PositiveSmallIntegerField()