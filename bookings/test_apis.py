from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from .models import Booking, Slot, Turf


class BookingApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="x", role="owner")
        self.cust = User.objects.create_user("cust", password="x")
        self.other = User.objects.create_user("other", password="x")
        self.turf = Turf.objects.create(owner=self.owner, name="Arena", location="Pune",
                                        sport_type="Football", price_per_hour=800)
        self.url = f"/api/turfs/{self.turf.id}/slots/"
        self.tomorrow = timezone.localdate() + timedelta(days=1)
        self.slot = Slot.objects.create(turf=self.turf, date=self.tomorrow,
                                        start_time="18:00", end_time="19:00", price=800)

    def book(self, user, slot):
        self.client.force_authenticate(user)
        return self.client.post("/api/bookings/", {"slot": slot.id})

    def slot_in(self, delta):
        start = timezone.localtime() + delta
        return Slot.objects.create(turf=self.turf, date=start.date(), start_time=start.time(),
                                   end_time="23:59:59", price=800)

    def test_book_then_second_customer_is_refused(self):
        self.assertEqual(self.book(self.cust, self.slot).status_code, 201)
        self.assertEqual(self.book(self.other, self.slot).status_code, 400)
        self.assertEqual(self.client.get(self.url).data, [])

    def test_past_slot_is_refused(self):
        self.assertEqual(self.book(self.cust, self.slot_in(timedelta(days=-1))).status_code, 400)

    def test_cancel_frees_the_slot(self):
        booking_id = self.book(self.cust, self.slot).data["id"]
        res = self.client.post(f"/api/bookings/{booking_id}/cancel/")
        self.assertEqual(res.data["status"], "cancelled")
        self.assertEqual(self.book(self.other, self.slot).status_code, 201)

    def test_late_cancel_is_refused(self):
        booking = Booking.objects.create(customer=self.cust, slot=self.slot_in(timedelta(hours=1)))
        self.client.force_authenticate(self.cust)
        self.assertEqual(self.client.post(f"/api/bookings/{booking.id}/cancel/").status_code, 400)

    def test_cannot_cancel_someone_elses_booking(self):
        booking_id = self.book(self.cust, self.slot).data["id"]
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(f"/api/bookings/{booking_id}/cancel/").status_code, 404)

    def test_slot_rules(self):
        data = {"date": self.tomorrow, "start_time": "18:30", "end_time": "19:30", "price": 800}
        self.client.force_authenticate(self.cust)
        self.assertEqual(self.client.post(self.url, data).status_code, 403)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post(self.url, data).status_code, 400)  # overlaps
        data.update(start_time="19:00", end_time="20:00")
        self.assertEqual(self.client.post(self.url, data).status_code, 201)
