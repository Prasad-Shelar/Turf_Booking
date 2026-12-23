from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import MeView, RegisterView


def home(request):
    page = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if page.exists():
        return HttpResponse(page.read_bytes())
    return JsonResponse({"project": "Turf Booking API", "status": "running"})


urlpatterns = [
    path("", home),
    path("admin/", admin.site.urls),
    path("api/register/", RegisterView.as_view()),
    path("api/login/", TokenObtainPairView.as_view()),
    path("api/token/refresh/", TokenRefreshView.as_view()),
    path("api/me/", MeView.as_view()),
    path("api/", include("bookings.urls")),
]
