from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from showroom.forms import DeliverForm, ShipmentPlanForm
from showroom.services import shipment
from .mixins import ServiceFormView
from .order import OrderActionView


class _ShipmentFormView(LoginRequiredMixin, ServiceFormView):
    template_name = 'showroom/form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cancel_url'] = self.get_success_url()
        return context

    def get_success_url(self):
        return reverse('order_detail', args=[self.kwargs['order_id']])


class PlanShipmentView(_ShipmentFormView):
    """RF24 Pianifica spedizione."""
    form_class = ShipmentPlanForm
    success_message = 'Spedizione pianificata.'
    extra_context = {'title': 'Pianifica spedizione'}

    def call_service(self, data):
        shipment.plan_shipment(
            self.kwargs['order_id'], data['street'], data['street_number'],
            data['postal_code'], data['city'], data['expected_date'],
        )


class DeliverShipmentView(_ShipmentFormView):
    """RF25 Registra la consegna (data effettiva)."""
    form_class = DeliverForm
    success_message = 'Consegna registrata.'
    extra_context = {'title': 'Registra consegna'}

    def call_service(self, data):
        shipment.deliver(self.kwargs['order_id'], data['actual_date'])


class StartTransitView(OrderActionView):
    """RF25 Spedizione in transito (pulsante)."""
    success_message = 'Spedizione in transito.'

    def run(self, order_id):
        shipment.start_transit(order_id)