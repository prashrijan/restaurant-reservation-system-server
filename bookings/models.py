# bookings/models.py
from django.db import models

class Table(models.Model):
    table_id = models.AutoField(primary_key=True)
    table_number = models.CharField(max_length=20, unique=True)
    table_size = models.PositiveSmallIntegerField()
    is_available = models.BooleanField(default=True)

    class Meta:
        db_table = "tables"

class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField(null=True, blank=True)
    customer_phone = models.CharField(max_length=20)

    class Meta:
        db_table = "customers"
        indexes = [models.Index(fields=["customer_phone"])]

class Reservation(models.Model):
    reservation_id = models.AutoField(primary_key=True)
    reservation_start = models.DateTimeField()
    reservation_end = models.DateTimeField()
    table = models.ForeignKey(
        Table, on_delete=models.PROTECT, related_name="reservations", db_column="table_id"
    )
    #  link reservation to a customer
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="reservations", db_column="customer_id"
    )
    status = models.CharField(max_length=20, default="CONFIRMED")
    no_of_people = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "reservations"
        indexes = [
            models.Index(fields=["reservation_start"]),
            models.Index(fields=["status"]),
        ]
