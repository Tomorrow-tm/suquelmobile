from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.functional import cached_property

from showroom.forms import StockForm
from showroom.models import Article
from showroom.services import stock
from .mixins import ServiceFormView


class UpdateStockView(LoginRequiredMixin, ServiceFormView):
    """RF27. Imposta il totale disponibile anche quando la correzione è in diminuzione."""
    template_name = 'showroom/stock_form.html'
    form_class = StockForm

    @cached_property
    def article(self):
        return get_object_or_404(Article, pk=self.kwargs['article_id'], is_active=True)

    def get_initial(self):
        return {'quantity': self.article.stock}

    def call_service(self, data):
        stock.update_stock(self.article.pk, data['quantity'])
        messages.success(self.request, f'Giacenza aggiornata per {self.article.name}.')

    def get_success_url(self):
        if self.request.POST.get('understock'):
            keys = ('ordine', 'manufacturer', 'room', 'article_type', 'understock')
            query = {key: self.request.POST[key] for key in keys if self.request.POST.get(key)}
            return f"{reverse('catalog')}?{urlencode(query)}"
        return reverse('article_detail', args=[self.article.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(article=self.article, cancel_url=self.get_success_url())
        return context
