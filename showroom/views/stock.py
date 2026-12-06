from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.urls import reverse_lazy
from django.views.generic import TemplateView
from showroom.forms import StockForm
from showroom.services import catalog, stock
from .mixins import ServiceFormView


class LowStockView(LoginRequiredMixin, TemplateView):
    """RF28 Visualizza articoli sottoscorta."""
    template_name = 'showroom/low_stock.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['articles'] = stock.get_low_stock_articles()
        return context


class UpdateStockView(LoginRequiredMixin, ServiceFormView):
    """RF27 Aggiorna giacenza."""
    template_name = 'showroom/form.html'
    form_class = StockForm
    success_url = reverse_lazy('low_stock')
    success_message = 'Giacenza aggiornata.'

    def get_initial(self):
        return {'quantity': catalog.get_article(self.kwargs['article_id']).stock}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        article = catalog.get_article(self.kwargs['article_id'])
        context['title'] = f'Aggiorna giacenza: {article.name} (soglia {article.reorder_threshold})'
        context['cancel_url'] = reverse_lazy('catalog')
        return context

    def call_service(self, data):
        stock.update_stock(self.kwargs['article_id'], data['quantity'])