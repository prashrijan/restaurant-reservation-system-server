# bookings/api_urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TableViewSet, CustomerViewSet, ReservationViewSet, AvailabilityView

router = DefaultRouter()
router.register(r"tables", TableViewSet, basename="table")
router.register(r"customers", CustomerViewSet, basename="customer")
router.register(r"reservations", ReservationViewSet, basename="reservation")

urlpatterns = [
    path("", include(router.urls)),
    path("availability/", AvailabilityView.as_view(), name="availability"),
]
