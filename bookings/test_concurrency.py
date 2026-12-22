from datetime import timedelta
from threading import Barrier, Thread
from unittest import skipUnless

from django.db import connection
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import User
from .models import Booking, Slot, Turf
from .services import book_slot


@skipUnless(connection.vendor == "postgresql", "Needs PostgreSQL row locks")
class ConcurrentBookingTests(TransactionTestCase):
    def test_only_one_of_two_simultaneous_requests_wins(self):
        owner = User.objects.create_user("owner", password="x", role="owner")
        turf = Turf.objects.create(owner=owner, name="Arena", location="Pune",
                                   sport_type="Football", price_per_hour=800)
        slot = Slot.objects.create(turf=turf, date=timezone.localdate() + timedelta(days=1),
                                   start_time="18:00", end_time="19:00", price=800)
        customers = [User.objects.create_user(f"c{i}", password="x") for i in range(2)]
        barrier, results = Barrier(2), []

        def attempt(customer):
            try:
                barrier.wait()
                book_slot(customer, slot.pk)
                results.append("booked")
            except ValidationError:
                results.append("refused")
            finally:
                connection.close()

        threads = [Thread(target=attempt, args=(c,)) for c in customers]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(results), ["booked", "refused"])
        self.assertEqual(Booking.objects.count(), 1)
