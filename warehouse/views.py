from django.contrib.auth import authenticate
from django.db.models import Prefetch
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from . import services
from .models import Location, Pallet, Shuttle
from .permissions import IsTechnicianOrAdmin
from .serializers import LoadSerializer, LocationSerializer, PalletSerializer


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