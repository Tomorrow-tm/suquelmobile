from django.shortcuts import get_object_or_404
from showroom.models import Order


def save_validated(instance):
    """Esegue i controlli del modello (campi, vincoli, unicità) e poi salva."""
    instance.full_clean()
    instance.save()
    return instance


def get_locked_order(order_id):
    """Da usare dentro una transazione: blocca l'ordine finché la transazione non termina."""
    return get_object_or_404(Order.objects.select_for_update(), pk=order_id)