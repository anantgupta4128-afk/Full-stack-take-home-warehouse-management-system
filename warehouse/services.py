from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from .models import Location, Pallet


class Conflict(APIException):
    status_code = 409
    default_detail = "Conflict."
    default_code = "conflict"


def load_pallet(*, user, pallet_number, barcode, product_name, quantity, location_code):
    try:
        with transaction.atomic():
            location = Location.objects.select_for_update().get(code=location_code)
            stored = Pallet.objects.filter(status=Pallet.Status.STORED)
            if stored.filter(location=location).exists():
                raise Conflict(f"Location {location_code} is already occupied.")
            if stored.filter(pallet_number=pallet_number).exists():
                raise Conflict(f"Pallet number {pallet_number} is already in the warehouse.")
            if stored.filter(barcode=barcode).exists():
                raise Conflict(f"Barcode {barcode} is already in the warehouse.")
            return Pallet.objects.create(
                pallet_number=pallet_number, barcode=barcode,
                product_name=product_name, quantity=quantity,
                location=location, loaded_by=user,
            )
    except IntegrityError:
        # do requests ek saath aaye aur DB constraint ne ek ko roka
        raise Conflict("This load conflicted with another operation. Refresh and try again.")


def unload_location(*, user, location_code):
    with transaction.atomic():
        location = get_object_or_404(Location.objects.select_for_update(), code=location_code.upper())
        if location.is_transfer_point:
            raise ValidationError("A1 is the transfer point; there is nothing to unload.")
        pallet = (
            Pallet.objects.select_for_update()
            .filter(location=location, status=Pallet.Status.STORED)
            .first()
        )
        if pallet is None:
            raise Conflict(f"Location {location.code} is empty.")
        pallet.status = Pallet.Status.UNLOADED
        pallet.unloaded_at = timezone.now()
        pallet.unloaded_by = user
        pallet.save()
        return pallet