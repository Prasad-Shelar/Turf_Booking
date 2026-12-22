from django.utils import timezone
from rest_framework import serializers

from .models import Booking, Slot, Turf
from .services import slot_start


class TurfSerializer(serializers.ModelSerializer):
    price_per_hour = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=1)

    class Meta:
        model = Turf
        fields = ["id", "name", "location", "sport_type", "price_per_hour"]


class SlotSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=1)

    class Meta:
        model = Slot
        fields = ["id", "turf", "date", "start_time", "end_time", "price"]
        read_only_fields = ["turf"]

    def validate(self, data):
        if data["end_time"] <= data["start_time"]:
            raise serializers.ValidationError("End time must be after start time.")
        if slot_start(Slot(**data)) <= timezone.now():
            raise serializers.ValidationError("Slot must be in the future.")
        return data


class BookingSerializer(serializers.ModelSerializer):
    slot_details = SlotSerializer(source="slot", read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "slot", "slot_details", "status", "created_at"]
        read_only_fields = ["status"]
