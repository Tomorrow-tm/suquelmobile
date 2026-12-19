from django.db import transaction
from django.shortcuts import get_object_or_404
from showroom.models import Shipment
from .common import get_locked_order


@transaction.atomic
def plan_shipment(order_id, street, street_number, postal_code, city, expected_date):
    order = get_locked_order(order_id)
    order.plan_shipment(street, street_number, postal_code, city, expected_date)


@transaction.atomic
def set_delivery_preference(order_id, home_delivery_requested):
    order = get_locked_order(order_id)
    order.set_delivery_preference(home_delivery_requested)


@transaction.atomic
def start_transit(order_id):
    shipment = get_object_or_404(Shipment.objects.select_for_update(), order_id=order_id)
    shipment.start_transit()


@transaction.atomic
def deliver(order_id, actual_date):
    shipment = get_object_or_404(Shipment.objects.select_for_update(), order_id=order_id)
    shipment.deliver(actual_date)
