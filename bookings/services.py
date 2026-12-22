from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Booking, Slot

CANCEL_LIMIT = timedelta(hours=2)


def slot_start(slot):
    return timezone.make_aware(datetime.combine(slot.date, slot.start_time))


@transaction.atomic
def book_slot(customer, slot_id):
    # Lock the slot row so a second request waits until this one finishes.
    slot = Slot.objects.select_for_update().filter(pk=slot_id).first()
    if slot is None:
        raise ValidationError({"slot": "Slot not found."})
    if slot_start(slot) <= timezone.now():
        raise ValidationError({"slot": "You cannot book a past slot."})
    if slot.bookings.filter(status=Booking.Status.CONFIRMED).exists():
        raise ValidationError({"slot": "This slot is already booked."})
    return Booking.objects.create(customer=customer, slot=slot)


@transaction.atomic
def cancel_booking(booking):
    booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if booking.status == Booking.Status.CANCELLED:
        raise ValidationError({"detail": "Booking is already cancelled."})
    if slot_start(booking.slot) - timezone.now() < CANCEL_LIMIT:
        raise ValidationError({"detail": "Cancellation closes 2 hours before the slot starts."})
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status"])
    return booking
