from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from showroom.forms import LineSelectionForm, SupplyForm
from showroom.services import procurement
from .mixins import ServiceFormView


class OrderLinesFormView(LoginRequiredMixin, ServiceFormView):
    """Base per i moduli con righe di un ordine da selezionare."""
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['lines'] = self.get_lines()
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order_id'] = self.kwargs['order_id']
        return context

    def get_success_url(self):
        return reverse('order_detail', args=[self.kwargs['order_id']])


class RequestSupplyView(OrderLinesFormView):
    """RF22 Richiedi approvvigionamento al produttore."""
    template_name = 'showroom/supply_form.html'
    form_class = SupplyForm
    success_message = 'Approvvigionamento registrato.'

    def get_lines(self):
        return procurement.get_lines_to_order(self.kwargs['order_id'])

    def call_service(self, data):
        procurement.request_supply(
            self.kwargs['order_id'], [line.id for line in data['lines']],
            data['expected_arrival_date'],
        )


class RegisterArrivalView(OrderLinesFormView):
    """RF23 Registra arrivo merce."""
    template_name = 'showroom/arrival_form.html'
    form_class = LineSelectionForm
    success_message = 'Arrivo merce registrato.'

    def get_lines(self):
        return procurement.get_ordered_lines(self.kwargs['order_id'])

    def call_service(self, data):
        procurement.register_arrival(self.kwargs['order_id'], [line.id for line in data['lines']])