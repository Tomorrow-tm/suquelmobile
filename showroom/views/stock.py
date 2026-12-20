from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse

from showroom.forms import StockForm
from showroom.services import stock
from .catalog import get_catalog_context
from .mixins import ServiceFormView


class UpdateStockView(LoginRequiredMixin, ServiceFormView):
    """RF27. Aggiorna la giacenza dal catalogo filtrato per articoli sottoscorta."""
    http_method_names = ['post']
    template_name = 'showroom/catalog.html'
    form_class = StockForm

    def get_filters(self):
        keys = ('ordine', 'manufacturer', 'room', 'article_type')
        filters = {key: self.request.POST[key] for key in keys if self.request.POST.get(key)}
        filters['understock'] = 'on'
        return filters

    def call_service(self, data):
        article = stock.update_stock(
            self.kwargs['article_id'], data['quantity'], expected_stock=data['expected_stock'],
        )
        messages.success(self.request, f'Giacenza aggiornata per {article.name}.')

    def form_invalid(self, form):
        if form.non_field_errors() or 'expected_stock' in form.errors:
            # La riga potrebbe anche essere uscita dall'elenco sottoscorta.
            messages.error(self.request, next(iter(form.non_field_errors()), 'Verifica la giacenza aggiornata.'))
            return self.render_to_response(get_catalog_context(self.get_filters()))
        context = get_catalog_context(
            self.get_filters(), stock_article_id=self.kwargs['article_id'], stock_form=form,
        )
        return self.render_to_response(context)

    def get_success_url(self):
        return reverse('catalog', query=self.get_filters())
