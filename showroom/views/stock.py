from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from urllib.parse import urlencode
from showroom.forms import StockReceiptForm
from showroom.services import catalog, stock
from showroom.views.catalog import get_catalog_context
from .mixins import ServiceFormView


class ReceiveStockView(LoginRequiredMixin, ServiceFormView):
    """Registra le unità ricevute per un articolo sottoscorta."""
    template_name = 'showroom/catalog.html'
    form_class = StockReceiptForm

    def call_service(self, data):
        stock.receive_stock(self.kwargs['article_id'], data['quantity'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        receipt_form = context['form']
        context.update(get_catalog_context(self.request, self.request.POST))
        context['stock_receipt_form'] = receipt_form
        context['receipt_article_id'] = self.kwargs['article_id']
        return context

    def get_success_url(self):
        keys = ('ordine', 'q', 'manufacturer', 'room', 'article_type', 'understock')
        query = {
            key: self.request.POST.get(key)
            for key in keys
            if self.request.POST.get(key)
        }
        query['understock'] = 'on'
        return f"{reverse('catalog')}?{urlencode(query)}"
