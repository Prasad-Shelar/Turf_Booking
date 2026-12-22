from django.conf import settings
from django.db import models


class Turf(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="turfs")
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    sport_type = models.CharField(max_length=50)
    price_per_hour = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return self.name


class Slot(models.Model):
    turf = models.ForeignKey(Turf, on_delete=models.CASCADE, related_name="slots")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["turf", "date", "start_time"], name="unique_slot"),
        ]

    def __str__(self):
        return f"{self.turf} {self.date} {self.start_time}"


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    slot = models.ForeignKey(Slot, on_delete=models.PROTECT, related_name="bookings")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CONFIRMED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Only one CONFIRMED booking per slot; cancelled ones don't count.
            models.UniqueConstraint(
                fields=["slot"],
                condition=models.Q(status="confirmed"),
                name="one_confirmed_booking_per_slot",
            ),
        ]
