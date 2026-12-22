from datetime import date, time

from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase

from accounts.models import User
from .models import Booking, Slot, Turf


class BookingConstraintTests(APITestCase):
    def setUp(self):
        owner = User.objects.create_user("owner", password="Str0ng-pass!", role="owner")
        self.customer = User.objects.create_user("cust", password="Str0ng-pass!")
        turf = Turf.objects.create(owner=owner, name="Arena", location="Pune",
                                   sport_type="Football", price_per_hour=800)
        self.slot = Slot.objects.create(turf=turf, date=date(2027, 1, 1),
                                        start_time=time(18), end_time=time(19), price=800)

    def test_slot_cannot_be_double_booked(self):
        Booking.objects.create(customer=self.customer, slot=self.slot)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(customer=self.customer, slot=self.slot)

    def test_cancelled_slot_can_be_rebooked(self):
        Booking.objects.create(customer=self.customer, slot=self.slot, status="cancelled")
        Booking.objects.create(customer=self.customer, slot=self.slot)
        self.assertEqual(Booking.objects.count(), 2)


class AuthTests(APITestCase):
    def test_register_login_and_me(self):
        data = {"username": "asha", "password": "Str0ng-pass!", "role": "owner"}
        self.assertEqual(self.client.post("/api/register/", data).status_code, 201)
        token = self.client.post("/api/login/", data).data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get("/api/me/").data["role"], "owner")

    def test_cannot_register_as_admin(self):
        data = {"username": "x", "password": "Str0ng-pass!", "role": "admin"}
        self.assertEqual(self.client.post("/api/register/", data).status_code, 400)
