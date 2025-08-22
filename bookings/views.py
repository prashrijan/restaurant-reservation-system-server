# bookings/views.py
from rest_framework import viewsets, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from django.utils.dateparse import parse_datetime
from django.db import models
from .models import Table, Customer, Reservation
from .serializers import TableSerializer, CustomerSerializer, ReservationSerializer

class TableViewSet(viewsets.ModelViewSet):
    queryset = Table.objects.all().order_by("table_number")
    serializer_class = TableSerializer
    permission_classes = [permissions.AllowAny]

class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all().order_by("-customer_id")
    serializer_class = CustomerSerializer
    permission_classes = [permissions.AllowAny]

class ReservationViewSet(viewsets.ModelViewSet):
    queryset = Reservation.objects.select_related("table", "customer").order_by("reservation_start")
    serializer_class = ReservationSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if "customer_id" in p:
            qs = qs.filter(customer_id=p.get("customer_id"))
        if "customer_phone" in p:
            qs = qs.filter(customer__customer_phone=p.get("customer_phone"))
        if "table_id" in p:
            qs = qs.filter(table_id=p.get("table_id"))
        if "status" in p:
            qs = qs.filter(status=p.get("status"))
        if "from" in p:
            dt = parse_datetime(p.get("from")); 
            if dt: qs = qs.filter(reservation_start__gte=dt)
        if "to" in p:
            dt = parse_datetime(p.get("to")); 
            if dt: qs = qs.filter(reservation_end__lte=dt)
        return qs

class AvailabilityView(APIView):
    permission_classes = [permissions.AllowAny]
    def get(self, request):
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        people = request.query_params.get("people")
        if not (start and end and people):
            raise ValidationError("start, end, and people are required.")
        start_dt = parse_datetime(start); end_dt = parse_datetime(end)
        if not start_dt or not end_dt or end_dt <= start_dt:
            raise ValidationError("Invalid start/end datetimes.")
        try: people = int(people)
        except ValueError: raise ValidationError("people must be an integer.")

        overlapping = Reservation.objects.filter(
            table_id=models.OuterRef("pk"),
            reservation_start__lt=end_dt,
            reservation_end__gt=start_dt,
        ).exclude(status__iexact="CANCELLED")

        tables = (
            Table.objects
            .filter(is_available=True, table_size__gte=people)
            .annotate(has_overlap=models.Exists(overlapping))
            .filter(has_overlap=False)
            .order_by("table_size")
        )
        return Response(TableSerializer(tables, many=True).data)
