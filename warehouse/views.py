from datetime import timedelta

from django.contrib.auth import authenticate
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from . import services
from .models import Location, OccupancySnapshot, Pallet, Shuttle, User
from .permissions import IsAdmin, IsAuditorOrAdmin, IsTechnicianOrAdmin
from .sampling import sample_occupancy
from .serializers import (
    LoadSerializer, LocationSerializer, PalletSerializer,
    UserCreateSerializer, UserSerializer, UserUpdateSerializer,
)


def user_payload(user):
    return {"id": user.id, "username": user.username, "role": user.role}


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    username = request.data.get("username", "")
    password = request.data.get("password", "")
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({"detail": "Invalid username or password."}, status=401)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": user_payload(user)})


@api_view(["POST"])
def logout(request):
    request.auth.delete()
    return Response(status=204)


@api_view(["GET"])
def me(request):
    return Response(user_payload(request.user))


@api_view(["GET"])
def locations(request):
    stored = Pallet.objects.filter(status=Pallet.Status.STORED).select_related("location", "loaded_by")
    qs = Location.objects.order_by("code").prefetch_related(
        Prefetch("pallets", queryset=stored, to_attr="stored_pallets")
    )
    return Response(LocationSerializer(qs, many=True).data)


@api_view(["POST"])
@permission_classes([IsTechnicianOrAdmin])
def load(request):
    serializer = LoadSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    d = serializer.validated_data
    pallet = services.load_pallet(
        user=request.user,
        pallet_number=d["pallet_number"], barcode=d["barcode"],
        product_name=d["product_name"], quantity=d["quantity"],
        location_code=d["location"],
    )
    return Response(PalletSerializer(pallet).data, status=201)


@api_view(["POST"])
@permission_classes([IsTechnicianOrAdmin])
def unload(request, code):
    pallet = services.unload_location(user=request.user, location_code=code)
    return Response(PalletSerializer(pallet).data)


@api_view(["GET"])
def shuttle(request):
    s = Shuttle.objects.first()
    if s is None:
        return Response({"detail": "No shuttle configured."}, status=404)
    return Response(
        {"identifier": s.identifier, "status": s.status, "battery_percent": s.battery_percent}
    )


@api_view(["GET"])
@permission_classes([IsAuditorOrAdmin])
def dashboard(request):
    total = Location.objects.filter(is_transfer_point=False).count()
    stored = list(
        Pallet.objects.filter(status=Pallet.Status.STORED)
        .select_related("location", "loaded_by")
        .order_by("location__code")
    )
    occupied = len(stored)

    today = timezone.localdate()
    saved = {
        s.date: s.occupied
        for s in OccupancySnapshot.objects.filter(date__gte=today - timedelta(days=6), date__lt=today)
    }
    history = []
    for days_ago in range(6, 0, -1):
        day = today - timedelta(days=days_ago)
        occ = saved.get(day, sample_occupancy(day))
        history.append({"date": day.isoformat(), "occupied": occ, "free": total - occ})
    history.append({"date": today.isoformat(), "occupied": occupied, "free": total - occupied})

    return Response({
        "total_storage": total,
        "occupied": occupied,
        "free": total - occupied,
        "occupancy_percent": round(100 * occupied / total) if total else 0,
        "total_units": sum(p.quantity for p in stored),
        "history": history,
        "pallets": PalletSerializer(stored, many=True).data,
    })


@api_view(["GET", "POST"])
@permission_classes([IsAdmin])
def users(request):
    if request.method == "GET":
        return Response(UserSerializer(User.objects.order_by("username"), many=True).data)
    serializer = UserCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    d = serializer.validated_data
    user = User.objects.create_user(username=d["username"], password=d["password"], role=d["role"])
    return Response(UserSerializer(user).data, status=201)


@api_view(["PATCH", "DELETE"])
@permission_classes([IsAdmin])
def user_detail(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.role == User.Role.ADMIN:
        raise PermissionDenied("Admin accounts cannot be modified here.")

    if request.method == "DELETE":  # "remove access" = deactivate, history kept
        user.is_active = False
        user.save(update_fields=["is_active"])
        Token.objects.filter(user=user).delete()
        return Response(status=204)

    serializer = UserUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    d = serializer.validated_data
    if "role" in d:
        user.role = d["role"]
    if "is_active" in d:
        user.is_active = d["is_active"]
    if "password" in d:
        user.set_password(d["password"])
    user.save()
    if not user.is_active or "password" in d:
        Token.objects.filter(user=user).delete()  # purane sessions band
    return Response(UserSerializer(user).data)