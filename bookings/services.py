from datetime import datetime, timedelta

from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Booking, Slot

CANCEL_LIMIT = timedelta(hours=2)


def slot_start(slot):
    return timezone.make_aware(datetime.combine(slot.date, slot.start_time))


def send_booking_email(booking, action):
    if not booking.customer.email:
        return
    slot = booking.slot
    send_mail(
        subject=f"Booking {action}: {slot.turf.name}",
        message=f"Hi {booking.customer.username}, your booking for {slot.turf.name} "
                f"on {slot.date} at {slot.start_time:%H:%M} is {action}.",
        from_email=None,
        recipient_list=[booking.customer.email],
        fail_silently=True,  # a mail problem must not break the booking
    )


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
    booking = Booking.objects.create(customer=customer, slot=slot)
    # Send only after the database has really saved the booking.
    transaction.on_commit(lambda: send_booking_email(booking, "confirmed"))
    return booking


@transaction.atomic
def cancel_booking(booking):
    booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if booking.status == Booking.Status.CANCELLED:
        raise ValidationError({"detail": "Booking is already cancelled."})
    if slot_start(booking.slot) - timezone.now() < CANCEL_LIMIT:
        raise ValidationError({"detail": "Cancellation closes 2 hours before the slot starts."})
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status"])
    transaction.on_commit(lambda: send_booking_email(booking, "cancelled"))
    return booking
