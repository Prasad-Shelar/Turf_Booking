from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.http import JsonResponse
from accounts.views import MeView, RegisterView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/register/", RegisterView.as_view()),
    path("api/login/", TokenObtainPairView.as_view()),
    path("api/token/refresh/", TokenRefreshView.as_view()),
    path("api/me/", MeView.as_view()),
    path("api/", include("bookings.urls")),
     path("", lambda request: JsonResponse({
        "project": "Turf Booking API",
        "status": "running",
        "register": "/api/register/",
        "login": "/api/login/",
    })),
]
