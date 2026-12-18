from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from showroom.models import LineStatus, OrderStatus, Shipment
from .common import get_locked_order


@transaction.atomic
def plan_shipment(order_id, street, street_number, postal_code, city, expected_date):
    order = get_locked_order(order_id)
    order.plan_shipment(street, street_number, postal_code, city, expected_date)


@transaction.atomic
def set_delivery_preference(order_id, home_delivery_requested):
    order = get_locked_order(order_id)
    if order.status not in (OrderStatus.DRAFT, OrderStatus.CONFIRMED):
        raise ValidationError('La modalità di consegna non è più modificabile.')
    if Shipment.objects.filter(order=order).exists() and (
        order.home_delivery_requested != home_delivery_requested
    ):
        raise ValidationError('La modalità non può essere modificata dopo la pianificazione della spedizione.')
    if order.pickup_date is not None and (
        order.home_delivery_requested != home_delivery_requested
    ):
        raise ValidationError('La modalità non può essere modificata dopo la registrazione del ritiro.')
    order.home_delivery_requested = home_delivery_requested
    update_fields = ['home_delivery_requested']
    if home_delivery_requested:
        order.pickup_date = None
        update_fields.append('pickup_date')
    order.save(update_fields=update_fields)


@transaction.atomic
def register_store_pickup(order_id, pickup_date):
    order = get_locked_order(order_id)
    if order.status != OrderStatus.CONFIRMED:
        raise ValidationError('Puoi registrare il ritiro solo per un ordine confermato.')
    if order.home_delivery_requested or Shipment.objects.filter(order=order).exists():
        raise ValidationError('Il ritiro in negozio non è previsto per questo ordine.')
    if order.pickup_date is not None:
        raise ValidationError('Il ritiro dell’ordine è già stato registrato.')
    if order.lines.exclude(status=LineStatus.AVAILABLE).exists():
        raise ValidationError('Non puoi registrare il ritiro finché tutti gli articoli non sono disponibili.')
    if pickup_date > timezone.localdate():
        raise ValidationError('La data di ritiro non può essere futura.')
    if pickup_date < order.created_at:
        raise ValidationError('La data di ritiro non può precedere la creazione dell’ordine.')
    order.pickup_date = pickup_date
    order.save(update_fields=['pickup_date'])


@transaction.atomic
def start_transit(order_id):
    shipment = get_object_or_404(Shipment.objects.select_for_update(), order_id=order_id)
    shipment.start_transit()


@transaction.atomic
def deliver(order_id, actual_date):
    shipment = get_object_or_404(Shipment.objects.select_for_update(), order_id=order_id)
    shipment.deliver(actual_date)
