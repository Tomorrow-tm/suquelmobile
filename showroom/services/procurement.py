from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from showroom.models import Order
from .common import get_locked_order


def _get_lines(order, line_ids):
    line_ids = set(line_ids)
    lines = list(order.lines.filter(pk__in=line_ids).select_related('article'))
    if len(lines) != len(line_ids):
        raise ValidationError('Una o più righe non appartengono a questo ordine.')
    return lines


def get_lines_to_order(order_id):
    order = get_object_or_404(Order, pk=order_id)
    return (order.get_lines_to_order()
            .select_related('article__manufacturer').prefetch_related('options'))


def get_ordered_lines(order_id):
    order = get_object_or_404(Order, pk=order_id)
    return (order.get_ordered_lines()
            .select_related('article__manufacturer').prefetch_related('options'))


@transaction.atomic
def request_supply(order_id, line_ids, expected_arrival_date):
    order = get_locked_order(order_id)
    order.request_supply(_get_lines(order, line_ids), expected_arrival_date)


@transaction.atomic
def register_arrival(order_id, line_ids):
    order = get_locked_order(order_id)
    order.register_arrival(_get_lines(order, line_ids))