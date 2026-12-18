from showroom.forms import DeliverForm, PickupDateForm, ShipmentPlanForm
from showroom.services import shipment
from .order import OrderActionView, OrderDetailServiceFormView


class PlanShipmentView(OrderDetailServiceFormView):
    """RF24 Pianifica spedizione."""
    form_class = ShipmentPlanForm
    panel_name = 'shipment'
    panel_form_name = 'shipment_plan_form'

    def call_service(self, data):
        shipment.plan_shipment(
            self.kwargs['order_id'], data['street'], data['street_number'],
            data['postal_code'], data['city'], data['expected_date'],
        )


class SetDeliveryPreferenceView(OrderActionView):
    """Registra se il cliente richiede la consegna a domicilio o in negozio."""

    def run(self, order_id):
        shipment.set_delivery_preference(
            order_id,
            self.request.POST.get('home_delivery_requested') == 'on',
        )


class RegisterStorePickupView(OrderDetailServiceFormView):
    """Registra la data effettiva di ritiro per gli ordini in negozio."""
    form_class = PickupDateForm
    panel_name = 'pickup'
    panel_form_name = 'pickup_form'

    def call_service(self, data):
        shipment.register_store_pickup(self.kwargs['order_id'], data['pickup_date'])


class DeliverShipmentView(OrderDetailServiceFormView):
    """RF25 Registra la consegna (data effettiva)."""
    form_class = DeliverForm
    panel_name = 'deliver'
    panel_form_name = 'deliver_form'

    def call_service(self, data):
        shipment.deliver(self.kwargs['order_id'], data['actual_date'])


class StartTransitView(OrderActionView):
    """RF25 Spedizione in transito (pulsante)."""

    def run(self, order_id):
        shipment.start_transit(order_id)
