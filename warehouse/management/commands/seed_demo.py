import os
import random
from datetime import timedelta


from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from warehouse.models import Location, OccupancySnapshot, Pallet, Shuttle, User
from warehouse.sampling import sample_occupancy
ROWS = "ABCDE"
COLS = range(1, 6)
STORAGE_TOTAL = 24  # 25 cells minus A1 (transfer point)

DEMO_USERS = [
    ("ADMIN", User.Role.ADMIN),
    ("AUDITOR", User.Role.AUDITOR),
    ("TECHNICIAN", User.Role.TECHNICIAN),
]

DEMO_PALLETS = [
    ("PLT-1001", "8901000000011", "Steel bolts M8", 120, "B2"),
    ("PLT-1002", "8901000000028", "Copper wire 2mm", 40, "B4"),
    ("PLT-1003", "8901000000035", "LED panels", 75, "C3"),
    ("PLT-1004", "8901000000042", "Packing tape", 300, "D1"),
    ("PLT-1005", "8901000000059", "Cement bags", 60, "E5"),
]


class Command(BaseCommand):
    help = "Create demo users, locations, shuttle, sample pallets and 6 days of history."

    @transaction.atomic
    def handle(self, *args, **options):
        technician = self.seed_users()
        self.seed_locations()
        self.seed_shuttle()
        self.seed_pallets(technician)
        self.seed_history()
        self.stdout.write(self.style.SUCCESS("Demo data ready."))

    def seed_users(self):
        technician = None
        for key, role in DEMO_USERS:
            username = os.environ.get(f"EVAL_{key}_USERNAME")
            password = os.environ.get(f"EVAL_{key}_PASSWORD")
            if not username or not password:
                raise CommandError(f"Set EVAL_{key}_USERNAME and EVAL_{key}_PASSWORD")
            user, _ = User.objects.get_or_create(username=username)
            user.role = role
            user.is_staff = role == User.Role.ADMIN
            user.set_password(password)
            user.save()
            if role == User.Role.TECHNICIAN:
                technician = user
        return technician

    def seed_locations(self):
        for r in ROWS:
            for c in COLS:
                code = f"{r}{c}"
                Location.objects.update_or_create(
                    code=code, defaults={"is_transfer_point": code == "A1"}
                )

    def seed_shuttle(self):
        Shuttle.objects.update_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "idle", "battery_percent": 87},
        )

    def seed_pallets(self, technician):
        if Pallet.objects.exists():
            return  # re-run par user ka data overwrite nahi karna
        for number, barcode, product, qty, code in DEMO_PALLETS:
            Pallet.objects.create(
                pallet_number=number,
                barcode=barcode,
                product_name=product,
                quantity=qty,
                location=Location.objects.get(code=code),
                loaded_by=technician,
            )

    import os
import random
from datetime import timedelta


from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from warehouse.models import Location, OccupancySnapshot, Pallet, Shuttle, User
from warehouse.sampling import sample_occupancy
ROWS = "ABCDE"
COLS = range(1, 6)
STORAGE_TOTAL = 24  # 25 cells minus A1 (transfer point)

DEMO_USERS = [
    ("ADMIN", User.Role.ADMIN),
    ("AUDITOR", User.Role.AUDITOR),
    ("TECHNICIAN", User.Role.TECHNICIAN),
]

DEMO_PALLETS = [
    ("PLT-1001", "8901000000011", "Steel bolts M8", 120, "B2"),
    ("PLT-1002", "8901000000028", "Copper wire 2mm", 40, "B4"),
    ("PLT-1003", "8901000000035", "LED panels", 75, "C3"),
    ("PLT-1004", "8901000000042", "Packing tape", 300, "D1"),
    ("PLT-1005", "8901000000059", "Cement bags", 60, "E5"),
]


class Command(BaseCommand):
    help = "Create demo users, locations, shuttle, sample pallets and 6 days of history."

    @transaction.atomic
    def handle(self, *args, **options):
        technician = self.seed_users()
        self.seed_locations()
        self.seed_shuttle()
        self.seed_pallets(technician)
        self.seed_history()
        self.stdout.write(self.style.SUCCESS("Demo data ready."))

    def seed_users(self):
        technician = None
        for key, role in DEMO_USERS:
            username = os.environ.get(f"EVAL_{key}_USERNAME")
            password = os.environ.get(f"EVAL_{key}_PASSWORD")
            if not username or not password:
                raise CommandError(f"Set EVAL_{key}_USERNAME and EVAL_{key}_PASSWORD")
            user, _ = User.objects.get_or_create(username=username)
            user.role = role
            user.is_staff = role == User.Role.ADMIN
            user.is_active = True
            user.set_password(password)
            user.save()
            if role == User.Role.TECHNICIAN:
                technician = user
        return technician

    def seed_locations(self):
        for r in ROWS:
            for c in COLS:
                code = f"{r}{c}"
                Location.objects.update_or_create(
                    code=code, defaults={"is_transfer_point": code == "A1"}
                )

    def seed_shuttle(self):
        Shuttle.objects.update_or_create(
            identifier="SHUTTLE-01",
            defaults={"status": "idle", "battery_percent": 87},
        )

    def seed_pallets(self, technician):
        if Pallet.objects.exists():
            return  # re-run par user ka data overwrite nahi karna
        for number, barcode, product, qty, code in DEMO_PALLETS:
            Pallet.objects.create(
                pallet_number=number,
                barcode=barcode,
                product_name=product,
                quantity=qty,
                location=Location.objects.get(code=code),
                loaded_by=technician,
            )

    def seed_history(self):
        rng = random.Random(42)  # fixed seed = har baar same values
        today = timezone.localdate()
        for days_ago in range(6, 0, -1):
            occupied = rng.randint(4, 18)
            OccupancySnapshot.objects.update_or_create(
                date=today - timedelta(days=days_ago),
                defaults={"occupied": occupied, "free": STORAGE_TOTAL - occupied},
            )