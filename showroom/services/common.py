from django.shortcuts import get_object_or_404
from showroom.models import Order


def get_locked_order(order_id):
    """Da usare dentro una transazione: blocca l'ordine finché la transazione non termina."""
    return get_object_or_404(Order.objects.select_for_update(), pk=order_id)