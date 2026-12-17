from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from showroom.forms import ArticleFilterForm, OrderLineForm
from showroom.services import catalog, stock


def get_catalog_context(request, params=None):
    params = request.GET if params is None else params
    form = ArticleFilterForm(params or None)
    articles = catalog.get_catalog()
    if form.is_valid():
        data = form.cleaned_data
        manufacturer = data['manufacturer']
        articles = catalog.filter_articles(
            manufacturer.id if manufacturer else None,
            data['room'], data['article_type'],
        )
        if data['understock']:
            articles = stock.get_low_stock_articles(articles)
    search_query = params.get('q', '').strip()
    if search_query:
        articles = catalog.search_articles(search_query, articles)
    order_id = params.get('ordine', '')
    return {
        'form': form,
        'articles': articles,
        'search_query': search_query,
        'understock': bool(form.is_valid() and form.cleaned_data['understock']),
        'order_id': int(order_id) if order_id.isdigit() else None,
    }


class CatalogView(LoginRequiredMixin, TemplateView):
    """RF11 Visualizza catalogo + RF12 Filtra articoli."""
    template_name = 'showroom/catalog.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_catalog_context(self.request))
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
