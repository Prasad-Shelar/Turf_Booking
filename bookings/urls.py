from django.urls import path

from . import views

urlpatterns = [
    path("owner/dashboard/", views.OwnerDashboardView.as_view()),
    path("turfs/", views.TurfListCreateView.as_view()),
    path("turfs/<int:turf_id>/slots/", views.SlotListCreateView.as_view()),
    path("bookings/", views.BookingListCreateView.as_view()),
    path("bookings/<int:pk>/cancel/", views.CancelBookingView.as_view()),
]
