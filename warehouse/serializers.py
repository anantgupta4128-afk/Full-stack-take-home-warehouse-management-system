from rest_framework import serializers

from .models import Location, Pallet


class PalletSerializer(serializers.ModelSerializer):
    location = serializers.SlugRelatedField(slug_field="code", read_only=True)
    loaded_by = serializers.SlugRelatedField(slug_field="username", read_only=True)

    class Meta:
        model = Pallet
        fields = [
            "id", "pallet_number", "barcode", "product_name", "quantity",
            "location", "status", "loaded_at", "loaded_by", "unloaded_at",
        ]


class LocationSerializer(serializers.ModelSerializer):
    occupied = serializers.SerializerMethodField()
    pallet = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = ["code", "is_transfer_point", "occupied", "pallet"]

    def get_occupied(self, obj):
        return bool(obj.stored_pallets)

    def get_pallet(self, obj):
        return PalletSerializer(obj.stored_pallets[0]).data if obj.stored_pallets else None


class LoadSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=50)
    barcode = serializers.CharField(max_length=100)
    product_name = serializers.CharField(max_length=200)
    quantity = serializers.IntegerField(min_value=1, max_value=1_000_000)
    location = serializers.CharField(max_length=2)

    def validate_location(self, value):
        code = value.strip().upper()
        try:
            location = Location.objects.get(code=code)
        except Location.DoesNotExist:
            raise serializers.ValidationError("Unknown location.")
        if location.is_transfer_point:
            raise serializers.ValidationError("A1 is the transfer point. Choose a storage location.")
        return code