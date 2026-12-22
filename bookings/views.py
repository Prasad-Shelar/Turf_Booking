from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Slot, Turf
from .serializers import BookingSerializer, SlotSerializer, TurfSerializer
from .services import book_slot, cancel_booking


class IsOwnerToWrite(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in permissions.SAFE_METHODS or request.user.role == "owner"


class IsCustomer(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == "customer"


class TurfListCreateView(generics.ListCreateAPIView):
    queryset = Turf.objects.order_by("id")
    serializer_class = TurfSerializer
    permission_classes = [IsOwnerToWrite]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class SlotListCreateView(generics.ListCreateAPIView):
    """GET: free future slots of a turf. POST: its owner adds a slot."""

    serializer_class = SlotSerializer
    permission_classes = [IsOwnerToWrite]

    def get_queryset(self):
        turf = get_object_or_404(Turf, pk=self.kwargs["turf_id"])
        now = timezone.localtime()
        upcoming = Q(date__gt=now.date()) | Q(date=now.date(), start_time__gt=now.time())
        return (turf.slots.filter(upcoming)
                .exclude(bookings__status="confirmed")
                .order_by("date", "start_time"))

    @transaction.atomic
    def perform_create(self, serializer):
        # Only the turf's own owner; locking the turf stops two overlapping slots.
        turf = get_object_or_404(
            Turf.objects.select_for_update(), pk=self.kwargs["turf_id"], owner=self.request.user
        )
        data = serializer.validated_data
        overlap = Slot.objects.filter(
            turf=turf, date=data["date"],
            start_time__lt=data["end_time"], end_time__gt=data["start_time"],
        )
        if overlap.exists():
            raise ValidationError({"detail": "This overlaps an existing slot."})
        serializer.save(turf=turf)


class BookingListCreateView(generics.ListCreateAPIView):
    """GET: my booking history. POST {"slot": id}: book a slot."""

    serializer_class = BookingSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        return (Booking.objects.filter(customer=self.request.user)
                .select_related("slot").order_by("-created_at"))

    def perform_create(self, serializer):
        serializer.instance = book_slot(self.request.user, serializer.validated_data["slot"].pk)


class CancelBookingView(APIView):
    permission_classes = [IsCustomer]

    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, customer=request.user)
        return Response(BookingSerializer(cancel_booking(booking)).data)
