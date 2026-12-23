from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db import transaction
from django.db.models import Prefetch, prefetch_related_objects
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.functional import cached_property
from django.views import View
from django.views.generic import TemplateView

from showroom.forms import (
    DeliverForm, LineSelectionForm, OrderLineForm, PaymentForm,
    ShipmentPlanForm, SupplyForm, get_selected_option_ids, validate_unit_price,
)
from showroom.models import Article, Customer, OrderLine, Payment, Shipment
from showroom.services import catalog, procurement
from showroom.services import order as order_service
from showroom.services.common import get_locked_order
from .mixins import ServiceFormView


# --- Riepilogo e controllo delle versioni dei moduli ---

def prepare_summaries(orders):
    """Carica in blocco righe e prezzi anche per lo storico di più ordini."""
    lines = OrderLine.objects.select_related('article__manufacturer').prefetch_related(
        'options', 'article__compatibilities',
    ).order_by('pk')
    prefetch_related_objects(
        orders,
        Prefetch('lines', queryset=lines, to_attr='summary_lines'),
        Prefetch('payments', queryset=Payment.objects.order_by('paid_at', 'pk'), to_attr='summary_payments'),
    )
    for order in orders:
        order.total = Decimal('0.00')
        for line in order.summary_lines:
            line.display_price = line.unit_price
            line.missing_options = False
            if order.is_draft():
                # Come get_unit_price(), usa il prezzo salvato per le vecchie bozze
                # con associazioni mancanti. Tutti i dati sono già in memoria.
                surcharges = {c.option_id: c.surcharge for c in line.article.compatibilities.all()}
                try:
                    line.display_price = line.article.base_price + sum(
                        surcharges[option.pk] for option in line.options.all()
                    )
                except KeyError:
                    line.missing_options = True
            line.subtotal = line.display_price * line.quantity
            order.total += line.subtotal
        order.paid = sum((p.amount for p in order.summary_payments), Decimal('0.00'))
        order.residual = order.total - order.paid


def line_version(line):
    options = sorted(option.pk for option in line.options.all())
    return Signer(salt='order-line').signature(str((line.pk, line.quantity, options)))


def draft_version(order):
    rows = [(line_version(line), line.display_price) for line in order.summary_lines]
    return Signer(salt='draft').signature(str((order.pk, order.home_delivery_requested, rows)))


def payment_version(order_id, last_payment_id):
    return Signer(salt='payment').signature(f'{order_id}:{last_payment_id}')


def check_draft_version(order_id, submitted, *, freeze_prices=False):
    """Il chiamante mantiene la transazione aperta fino alla fine dell'azione."""
    order = get_locked_order(order_id)
    if not order.is_draft():
        raise ValidationError("L'ordine non è più in bozza.")
    # Stesso ordine di blocco della conferma. Anche i prezzi restano stabili.
    list(Article.objects.select_for_update().filter(
        pk__in=order.lines.values('article_id'),
    ).order_by('pk').values_list('pk', flat=True))
    prepare_summaries([order])
    if submitted != draft_version(order):
        raise ValidationError('La bozza è cambiata. Verifica il riepilogo aggiornato e riprova.')
    if freeze_prices:
        for line in order.summary_lines:
            validate_unit_price(line.display_price)


def _order_detail_context(order_id):
    order = order_service.get_order(order_id)
    prepare_summaries([order])
    last_payment_id = max((p.pk for p in order.summary_payments), default=None)
    return {
        'order': order,
        'lines': order.summary_lines,
        'payments': order.summary_payments,
        'draft_version': draft_version(order) if order.is_draft() else None,
        'payment_version': payment_version(order.pk, last_payment_id),
        'shipment': Shipment.objects.filter(order=order).first(),
        'total': order.total,
        'paid': order.paid,
        'residual': order.residual,
        'supply_form': SupplyForm(lines=procurement.get_lines_to_order(order.id)),
        'arrival_form': LineSelectionForm(lines=procurement.get_ordered_lines(order.id)),
        'shipment_plan_form': ShipmentPlanForm(order_date=order.created_at),
        'deliver_form': DeliverForm(order_date=order.created_at),
        'payment_form': PaymentForm(initial={'amount': order.residual}),
    }


class OrderDetailServiceFormView(LoginRequiredMixin, ServiceFormView):
    """Gestisce i form del dettaglio senza navigare verso una pagina separata."""
    template_name = 'showroom/order_detail.html'
    http_method_names = ['get', 'post']
    panel_name = ''
    panel_form_name = ''

    def get(self, request, *args, **kwargs):
        return redirect('order_detail', order_id=self.kwargs['order_id'])

    def form_invalid(self, form):
        context = _order_detail_context(self.kwargs['order_id'])
        context[self.panel_form_name] = form
        context['open_panel'] = self.panel_name
        # Se un altro operatore ha chiuso il pannello, l'esito resta visibile.
        errors = form.non_field_errors()
        if errors:
            messages.error(self.request, str(errors[0]))
        return self.render_to_response(context)

    def get_success_url(self):
        return reverse('order_detail', args=[self.kwargs['order_id']])


class CustomerOrdersView(LoginRequiredMixin, TemplateView):
    """RF21 Storico ordini del cliente."""
    template_name = 'showroom/customer_orders.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = get_object_or_404(Customer, pk=kwargs['customer_id'])
        orders = order_service.get_customer_orders(customer.id)
        prepare_summaries(orders)
        context.update(customer=customer, orders=orders)
        return context


class CreateOrderView(LoginRequiredMixin, View):
    """RF14 Crea ordine (pulsante POST)."""
    http_method_names = ['post']

    @staticmethod
    def post(request, customer_id):
        order = order_service.create_order(customer_id)
        return redirect('order_detail', order_id=order.id)


class OrderDetailView(LoginRequiredMixin, TemplateView):
    """RF21: righe, spedizione, pagamenti e importo residuo di un ordine."""
    template_name = 'showroom/order_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_order_detail_context(kwargs['order_id']))
        return context


# --- Righe dell'ordine ---

class AddOrderLineView(LoginRequiredMixin, ServiceFormView):
    """RF15 Aggiungi articolo all'ordine + RF16 Personalizza articolo."""
    template_name = 'showroom/article_detail.html'
    form_class = OrderLineForm

    @cached_property
    def article(self):
        return catalog.get_article(self.kwargs['article_id'])

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['article'] = self.article
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            article=self.article,
            order_id=self.kwargs['order_id'],
            option_groups=context['form'].option_groups,
            is_edit=False,
        )
        return context

    def call_service(self, data):
        order_service.add_line(
            self.kwargs['order_id'], self.kwargs['article_id'],
            data['quantity'], get_selected_option_ids(data),
        )

    def get_success_url(self):
        return reverse('order_detail', args=[self.kwargs['order_id']])


class EditOrderLineView(LoginRequiredMixin, ServiceFormView):
    """RF17 Modifica quantità e/o opzioni di una riga."""
    template_name = 'showroom/article_detail.html'
    form_class = OrderLineForm

    @cached_property
    def line(self):
        return get_object_or_404(
            OrderLine.objects.select_related('article').prefetch_related('options'),
            pk=self.kwargs['line_id'], order_id=self.kwargs['order_id'],
        )

    def get_initial(self):
        return {'quantity': self.line.quantity}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        line = self.line
        kwargs['article'] = line.article
        kwargs['selected'] = [option.id for option in line.options.all()]
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        line = self.line
        context.update(
            article=line.article,
            order_id=self.kwargs['order_id'],
            option_groups=context['form'].option_groups,
            is_edit=True,
            line_version=self.request.POST.get('line_version', line_version(line)),
        )
        return context

    def call_service(self, data):
        with transaction.atomic():  # o si salvano entrambe le modifiche o nessuna
            order = get_locked_order(self.kwargs['order_id'])
            current = get_object_or_404(order.lines, pk=self.kwargs['line_id'])
            if self.request.POST.get('line_version') != line_version(current):
                raise ValidationError("La riga è cambiata. Torna all’ordine e riapri la riga per modificarla.")
            order_service.change_line_options(
                self.kwargs['order_id'], self.kwargs['line_id'], get_selected_option_ids(data)
            )
            order_service.change_line_quantity(
                self.kwargs['order_id'], self.kwargs['line_id'], data['quantity']
            )

    def get_success_url(self):
        return reverse('order_detail', args=[self.kwargs['order_id']])


# --- Azioni sull'ordine (tutte a pulsante POST) ---

class OrderActionView(LoginRequiredMixin, View):
    """Base per le azioni che cambiano un ordine. Le figlie scrivono solo run()."""
    http_method_names = ['post']

    def run(self, order_id):
        raise NotImplementedError

    def post(self, request, order_id, **kwargs):
        try:
            self.run(order_id)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        return redirect('order_detail', order_id=order_id)


class RemoveOrderLineView(OrderActionView):
    """RF17 Rimuovi riga."""

    @transaction.atomic
    def run(self, order_id):
        line_id = self.kwargs['line_id']
        get_object_or_404(OrderLine, pk=line_id, order_id=order_id)
        check_draft_version(order_id, self.request.POST.get('draft_version'))
        order_service.remove_line(order_id, line_id)


class ConfirmOrderView(OrderActionView):
    """RF18 Conferma ordine."""

    @transaction.atomic
    def run(self, order_id):
        check_draft_version(order_id, self.request.POST.get('draft_version'), freeze_prices=True)
        order_service.confirm_order(order_id)


class CancelOrderView(OrderActionView):
    """RF19 Annulla ordine."""

    @transaction.atomic
    def run(self, order_id):
        check_draft_version(order_id, self.request.POST.get('draft_version'), freeze_prices=True)
        order_service.cancel_order(order_id)


class CompleteOrderView(OrderActionView):
    """RF20 Completa ordine."""

    def run(self, order_id):
        order_service.complete_order(order_id)


class RegisterPaymentView(OrderDetailServiceFormView):
    """RF26 Registra pagamento. Mostra anche totale, pagato e residuo."""
    form_class = PaymentForm
    panel_name = 'payment'
    panel_form_name = 'payment_form'

    @transaction.atomic
    def form_valid(self, form):
        order = get_locked_order(self.kwargs['order_id'])
        last_id = order.payments.order_by('-pk').values_list('pk', flat=True).first()
        if self.request.POST.get('payment_version') != payment_version(order.pk, last_id):
            messages.error(self.request, 'I pagamenti sono cambiati. Verifica lo storico prima di riprovare.')
            return redirect(self.get_success_url())
        return super().form_valid(form)

    def call_service(self, data):
        order_service.register_payment(self.kwargs['order_id'], data['amount'], data['method'])
