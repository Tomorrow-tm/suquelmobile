from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView
from showroom.forms import OrderLineForm, PaymentForm, get_selected_option_ids
from showroom.models import Customer, OrderLine, Shipment
from showroom.services import catalog
from showroom.services import order as order_service
from .catalog import CatalogView
from .mixins import ServiceFormView


class CustomerOrdersView(LoginRequiredMixin, TemplateView):
    """RF21 Storico ordini del cliente."""
    template_name = 'showroom/customer_orders.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = get_object_or_404(Customer, pk=kwargs['customer_id'])
        orders = order_service.get_customer_orders(customer.id)
        context.update(customer=customer, orders=orders)
        return context


class CreateOrderView(LoginRequiredMixin, View):
    """RF14 Crea ordine (pulsante POST)."""
    http_method_names = ['post']

    def post(self, request, customer_id):
        order = order_service.create_order(customer_id)
        messages.success(request, 'Ordine creato in bozza.')
        return redirect('order_detail', order_id=order.id)


class OrderDetailView(LoginRequiredMixin, TemplateView):
    """RF21: righe, spedizione, pagamenti e importo residuo di un ordine."""
    template_name = 'showroom/order_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = order_service.get_order(kwargs['order_id'])
        context.update(
            order=order,
            lines=order.lines.select_related('article').prefetch_related('options'),
            payments=order.payments.order_by('paid_at', 'id'),
            shipment=Shipment.objects.filter(order=order).first(),
            total=order.get_total(),
            paid=order.get_paid_amount(),
            residual=order.get_residual(),
        )
        return context


# --- Righe dell'ordine ---

class ChooseArticleView(CatalogView):
    """RF15, passo 2: si sceglie l'articolo dal catalogo (con gli stessi filtri)."""
    template_name = 'showroom/choose_article.html'


class AddOrderLineView(LoginRequiredMixin, ServiceFormView):
    """RF15 Aggiungi articolo all'ordine + RF16 Personalizza articolo."""
    template_name = 'showroom/form.html'
    form_class = OrderLineForm
    success_message = 'Riga aggiunta.'

    def get_article(self):
        return catalog.get_article(self.kwargs['article_id'])

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['article'] = self.get_article()
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Aggiungi all\'ordine: {self.get_article().name}'
        context['cancel_url'] = reverse('order_detail', args=[self.kwargs['order_id']])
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
    template_name = 'showroom/form.html'
    form_class = OrderLineForm
    success_message = 'Riga aggiornata.'

    def get_line(self):
        return get_object_or_404(
            OrderLine.objects.select_related('article'),
            pk=self.kwargs['line_id'], order_id=self.kwargs['order_id'],
        )

    def get_initial(self):
        return {'quantity': self.get_line().quantity}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        line = self.get_line()
        kwargs['article'] = line.article
        kwargs['selected'] = [option.id for option in line.options.all()]
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Modifica riga: {self.get_line().article.name}'
        context['cancel_url'] = reverse('order_detail', args=[self.kwargs['order_id']])
        return context

    def call_service(self, data):
        with transaction.atomic():  # o si salvano entrambe le modifiche o nessuna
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
    success_message = ''

    def run(self, order_id, **kwargs):
        raise NotImplementedError

    def post(self, request, order_id, **kwargs):
        try:
            self.run(order_id, **kwargs)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, self.success_message)
        return redirect('order_detail', order_id=order_id)


class RemoveOrderLineView(OrderActionView):
    """RF17 Rimuovi riga."""
    success_message = 'Riga rimossa.'

    def run(self, order_id, line_id):
        order_service.remove_line(order_id, line_id)


class ConfirmOrderView(OrderActionView):
    """RF18 Conferma ordine."""
    success_message = 'Ordine confermato.'

    def run(self, order_id):
        order_service.confirm_order(order_id)


class CancelOrderView(OrderActionView):
    """RF19 Annulla ordine."""
    success_message = 'Ordine annullato.'

    def run(self, order_id):
        order_service.cancel_order(order_id)


class CompleteOrderView(OrderActionView):
    """RF20 Completa ordine."""
    success_message = 'Ordine completato.'

    def run(self, order_id):
        order_service.complete_order(order_id)


class RegisterPaymentView(LoginRequiredMixin, ServiceFormView):
    """RF26 Registra pagamento. Mostra anche totale, pagato e residuo."""
    template_name = 'showroom/form.html'
    form_class = PaymentForm
    success_message = 'Pagamento registrato.'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = order_service.get_order(self.kwargs['order_id'])
        context['title'] = (f'Registra pagamento - ordine {order.id} 'f'(totale {order.get_total()} €, 'f'pagato {order.get_paid_amount()} €, 'f'residuo {order.get_residual()} €)')
        context['cancel_url'] = self.get_success_url()
        return context

    def call_service(self, data):
        order_service.register_payment(self.kwargs['order_id'], data['amount'], data['method'])

    def get_success_url(self):
        return reverse('order_detail', args=[self.kwargs['order_id']])