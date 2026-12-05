from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from showroom.models import Article, Customer, Option, Order, OrderLine, PaymentMethod
from showroom.models.order import validate_options
from .common import get_locked_order


def _get_options(option_ids):
    option_ids = set(option_ids)
    options = list(Option.objects.filter(pk__in=option_ids))
    if len(options) != len(option_ids):
        raise ValidationError('Una o più opzioni non esistono.')
    return options


def _get_line(order, line_id):
    return get_object_or_404(OrderLine, pk=line_id, order=order)


def create_order(customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    return Order.objects.create(customer=customer)


def get_order(order_id):
    return get_object_or_404(Order.objects.select_related('customer'), pk=order_id)


def get_customer_orders(customer_id):
    """Dal più recente al meno recente."""
    return Order.objects.filter(customer_id=customer_id).order_by('-created_at', '-id')


def get_line_price(article_id, option_ids):
    article = get_object_or_404(Article, pk=article_id)
    options = _get_options(option_ids)
    validate_options(article, options)
    return article.calculate_price(options)


@transaction.atomic
def add_line(order_id, article_id, quantity, option_ids):
    order = get_locked_order(order_id)
    article = get_object_or_404(Article, pk=article_id)
    return order.add_line(article, quantity, _get_options(option_ids))


@transaction.atomic
def remove_line(order_id, line_id):
    order = get_locked_order(order_id)
    order.remove_line(_get_line(order, line_id))


@transaction.atomic
def change_line_quantity(order_id, line_id, quantity):
    order = get_locked_order(order_id)
    order.change_line_quantity(_get_line(order, line_id), quantity)


@transaction.atomic
def change_line_options(order_id, line_id, option_ids):
    order = get_locked_order(order_id)
    order.change_line_options(_get_line(order, line_id), _get_options(option_ids))


@transaction.atomic
def confirm_order(order_id):
    get_locked_order(order_id).confirm()


@transaction.atomic
def cancel_order(order_id):
    get_locked_order(order_id).cancel()


@transaction.atomic
def complete_order(order_id):
    get_locked_order(order_id).complete()


@transaction.atomic
def register_payment(order_id, amount, method):
    """amount deve essere un Decimal (i form di Django lo restituiscono già così)."""
    if method not in PaymentMethod.values:
        raise ValidationError('Metodo di pagamento non valido.')
    order = get_locked_order(order_id)
    order.add_payment(amount, method)