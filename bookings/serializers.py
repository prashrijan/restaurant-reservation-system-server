# bookings/serializers.py
from rest_framework import serializers
from django.db import models
from .models import Table, Customer, Reservation

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["customer_id", "customer_name", "customer_email", "customer_phone"]
        read_only_fields = ["customer_id"]

class TableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Table
        fields = ["table_id", "table_number", "table_size", "is_available"]

class ReservationSerializer(serializers.ModelSerializer):
    table_id = serializers.PrimaryKeyRelatedField(source="table", queryset=Table.objects.all())
    customer_id = serializers.PrimaryKeyRelatedField(
        source="customer", queryset=Customer.objects.all(), required=False, allow_null=True
    )
    # write-only helper so the customer can book without pre-creating an ID
    customer_data = serializers.DictField(write_only=True, required=False)
    customer = CustomerSerializer(read_only=True)  # nice to have in responses

    class Meta:
        model = Reservation
        fields = [
            "reservation_id",
            "reservation_start",
            "reservation_end",
            "table_id",
            "customer_id",
            "customer",         # read-only
            "customer_data",    # write-only
            "status",
            "no_of_people",
        ]
        read_only_fields = ["reservation_id", "customer"]

    def _ensure_customer(self, attrs):
        """Return a Customer instance using either customer_id or customer_data."""
        customer = attrs.get("customer")
        if customer:
            return customer

        # Use the raw payload so it's available even if we pop later
        payload = self.initial_data.get("customer_data") or {}
        phone = payload.get("customer_phone")
        if not phone:
            raise serializers.ValidationError("customer_data.customer_phone is required.")

        cust, _ = Customer.objects.get_or_create(
            customer_phone=phone,
            defaults={
                "customer_name": payload.get("customer_name") or "",
                "customer_email": payload.get("customer_email"),
            },
        )
        # keep name/email fresh if provided
        changed = False
        if payload.get("customer_name") and cust.customer_name != payload["customer_name"]:
            cust.customer_name = payload["customer_name"]; changed = True
        if payload.get("customer_email") and cust.customer_email != payload["customer_email"]:
            cust.customer_email = payload["customer_email"]; changed = True
        if changed:
            cust.save(update_fields=["customer_name", "customer_email"])
        return cust

    def validate(self, data):
        start = data.get("reservation_start") or getattr(self.instance, "reservation_start", None)
        end   = data.get("reservation_end") or getattr(self.instance, "reservation_end", None)
        table = data.get("table") or getattr(self.instance, "table", None)
        people = data.get("no_of_people") or getattr(self.instance, "no_of_people", None)

        if not (start and end and table and people is not None):
            return data
        if end <= start:
            raise serializers.ValidationError("reservation_end must be after reservation_start.")
        if not table.is_available:
            raise serializers.ValidationError("Selected table is not available (disabled by admin).")
        if people > table.table_size:
            raise serializers.ValidationError("no_of_people exceeds table_size.")

        clash = Reservation.objects.filter(
            table=table,
            reservation_start__lt=end,
            reservation_end__gt=start,
        ).exclude(status__iexact="CANCELLED")
        if self.instance:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError("Selected table is already reserved for that window.")
        return data

    def create(self, validated_data):
        # turn inline customer payload into a Customer instance
        validated_data["customer"] = self._ensure_customer(validated_data)
        # IMPORTANT: drop non-model helper field so .create(**validated_data) doesn't blow up
        validated_data.pop("customer_data", None)

        validated_data.setdefault("status", "CONFIRMED")
        return super().create(validated_data)

    def update(self, instance, validated_data):
        # allow refreshing/changing customer using inline data on edit
        if "customer" not in validated_data and "customer_data" in self.initial_data:
            validated_data["customer"] = self._ensure_customer(validated_data)

        # IMPORTANT: drop helper field before calling super().update(...)
        validated_data.pop("customer_data", None)
        return super().update(instance, validated_data)
