from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from showroom.forms import ArticleFilterForm
from showroom.services import catalog


class CatalogView(LoginRequiredMixin, TemplateView):
    """RF11 Visualizza catalogo + RF12 Filtra articoli."""
    template_name = 'showroom/catalog.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = ArticleFilterForm(self.request.GET or None)
        articles = catalog.get_catalog()
        if form.is_valid():
            data = form.cleaned_data
            manufacturer = data['manufacturer']
            articles = catalog.filter_articles(
                manufacturer.id if manufacturer else None,
                data['room'], data['article_type'],
            )
        context.update(form=form, articles=articles)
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
        context.update(article=article, compatibilities=compatibilities)
        return context
