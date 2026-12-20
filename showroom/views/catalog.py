from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from showroom.forms import ArticleFilterForm, OrderLineForm, StockForm
from showroom.services import catalog, stock


def get_catalog_context(params, order_id=None, *, stock_article_id=None, stock_form=None):
    form = ArticleFilterForm(params or None)
    understock = False
    if form.is_valid():
        data = form.cleaned_data
        manufacturer = data['manufacturer']
        articles = catalog.filter_articles(
            manufacturer.id if manufacturer else None,
            data['room'], data['article_type'],
        )
        understock = data['understock']
        if understock:
            # Il secondo queryset mantiene l'ordinamento per produttore e nome.
            articles = articles & stock.get_low_stock_articles()
            for article in articles:
                article.stock_form = (
                    stock_form if article.pk == stock_article_id
                    else StockForm(initial={'quantity': article.stock, 'expected_stock': article.stock})
                )
                article.stock_form.auto_id = f'stock-{article.pk}-%s'
    else:
        articles = catalog.get_catalog()
    if order_id is None:
        value = params.get('ordine', '')
        order_id = int(value) if value.isdecimal() else None
    return {
        'form': form,
        'articles': articles,
        'understock': understock,
        'order_id': order_id,
    }


class CatalogView(LoginRequiredMixin, TemplateView):
    """RF11, RF12 e RF28. Il catalogo serve anche per scegliere le righe d'ordine."""
    template_name = 'showroom/catalog.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_catalog_context(self.request.GET, kwargs.get('order_id')))
        return context


class ArticleDetailView(LoginRequiredMixin, TemplateView):
    """RF13 Visualizza articolo."""
    template_name = 'showroom/article_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        article = catalog.get_article(kwargs['article_id'])
        compatibilities = article.compatibilities.select_related('option').order_by(
            'option__characteristic', 'option__value'
        )
        if not self.request.user.is_administrator():
            compatibilities = compatibilities.filter(is_available=True)
        order_id = self.request.GET.get('ordine', '')
        context.update(
            article=article,
            compatibilities=compatibilities,
            order_id=int(order_id) if order_id.isdigit() else None,
        )
        if article.is_active:
            form = OrderLineForm(article=article)
            context.update(form=form, option_groups=form.option_groups, is_edit=False)
        return context
