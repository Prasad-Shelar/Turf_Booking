from datetime import timedelta

from django.core import mail
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from .models import Slot, Turf


class DashboardAndEmailTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="x", role="owner")
        self.cust = User.objects.create_user("cust", "cust@example.com", "x")
        turf = Turf.objects.create(owner=self.owner, name="Arena", location="Pune",
                                   sport_type="Football", price_per_hour=800)
        self.slot = Slot.objects.create(turf=turf, date=timezone.localdate() + timedelta(days=1),
                                        start_time="18:00", end_time="19:00", price=800)

    def book(self):
        self.client.force_authenticate(self.cust)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post("/api/bookings/", {"slot": self.slot.id}).data["id"]

    def test_emails_on_booking_and_cancel(self):
        booking_id = self.book()
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(f"/api/bookings/{booking_id}/cancel/")
        self.assertEqual([m.subject for m in mail.outbox],
                         ["Booking confirmed: Arena", "Booking cancelled: Arena"])

    def test_owner_sees_earnings(self):
        self.book()
        self.client.force_authenticate(self.owner)
        data = self.client.get("/api/owner/dashboard/").data
        self.assertEqual(data["total_earnings"], 800)
        self.assertEqual(data["turfs"][0]["confirmed_bookings"], 1)
        self.assertEqual(len(data["upcoming_bookings"]), 1)

    def test_customer_cannot_see_dashboard(self):
        self.client.force_authenticate(self.cust)
        self.assertEqual(self.client.get("/api/owner/dashboard/").status_code, 403)
