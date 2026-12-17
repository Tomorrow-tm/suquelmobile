from showroom.forms import LineSelectionForm, SupplyForm
from showroom.services import procurement
from .order import OrderDetailServiceFormView


class OrderLinesFormView(OrderDetailServiceFormView):
    """Base per i moduli con righe di un ordine da selezionare."""
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['lines'] = self.get_lines()
        return kwargs


class RequestSupplyView(OrderLinesFormView):
    """RF22 Richiedi approvvigionamento al produttore."""
    form_class = SupplyForm
    panel_name = 'supply'
    panel_form_name = 'supply_form'

    def get_lines(self):
        return procurement.get_lines_to_order(self.kwargs['order_id'])

    def call_service(self, data):
        procurement.request_supply(
            self.kwargs['order_id'], [line.id for line in data['lines']],
            data['expected_arrival_date'],
        )


class RegisterArrivalView(OrderLinesFormView):
    """RF23 Registra arrivo merce."""
    form_class = LineSelectionForm
    panel_name = 'arrival'
    panel_form_name = 'arrival_form'

    def get_lines(self):
        return procurement.get_ordered_lines(self.kwargs['order_id'])

    def call_service(self, data):
        procurement.register_arrival(self.kwargs['order_id'], [line.id for line in data['lines']])
