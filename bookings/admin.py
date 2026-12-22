from django.contrib import admin

from .models import Booking, Slot, Turf

admin.site.register([Turf, Slot, Booking])
