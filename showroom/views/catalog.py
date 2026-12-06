from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import TemplateView
from showroom.forms import (
    AddArticleForm, ArticleDataForm, ArticleFilterForm, AssociateOptionForm,
    CompatibilityForm, ManufacturerForm, OptionForm,
)
from showroom.models import Compatibility
from showroom.services import catalog
from .mixins import AdministratorRequiredMixin, ServiceFormView


# --- Navigazione (qualsiasi dipendente): RF11, RF12, RF13 ---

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
        # Il dipendente vede solo le opzioni disponibili, l'amministratore tutte
        if not self.request.user.is_administrator():
            compatibilities = compatibilities.filter(is_available=True)
        context.update(article=article, compatibilities=compatibilities)
        return context


# --- Gestione (solo amministratore): RF6, RF7, RF8, RF9, RF10 ---

class AddManufacturerView(AdministratorRequiredMixin, ServiceFormView):
    """RF6 Aggiungi produttore."""
    template_name = 'showroom/form.html'
    form_class = ManufacturerForm
    success_url = reverse_lazy('catalog')
    success_message = 'Produttore aggiunto.'
    extra_context = {'title': 'Aggiungi produttore'}

    def call_service(self, data):
        catalog.add_manufacturer(data['name'], data['phone_number'], data['email'])


class AddOptionView(AdministratorRequiredMixin, ServiceFormView):
    """RF9 Aggiungi opzione."""
    template_name = 'showroom/form.html'
    form_class = OptionForm
    success_url = reverse_lazy('catalog')
    success_message = 'Opzione aggiunta.'
    extra_context = {'title': 'Aggiungi opzione'}

    def call_service(self, data):
        catalog.add_option(data['characteristic'], data['value'])


class AddArticleView(AdministratorRequiredMixin, ServiceFormView):
    """RF7 Aggiungi articolo al catalogo."""
    template_name = 'showroom/form.html'
    form_class = AddArticleForm
    success_url = reverse_lazy('catalog')
    success_message = 'Articolo aggiunto al catalogo.'
    extra_context = {'title': 'Aggiungi articolo'}

    def call_service(self, data):
        catalog.add_article(
            data['manufacturer'].id, data['name'], data['room'], data['article_type'],
            data['dimensions'], data['material'], data['color'], data['finish'],
            data['base_price'], data['stock'], data['reorder_threshold'],
        )


class EditArticleView(AdministratorRequiredMixin, ServiceFormView):
    """RF8 Modifica articolo (le informazioni; il ritiro è la view successiva)."""
    template_name = 'showroom/form.html'
    form_class = ArticleDataForm
    success_message = 'Articolo aggiornato.'
    extra_context = {'title': 'Modifica articolo'}

    def get_initial(self):
        article = catalog.get_article(self.kwargs['article_id'])
        return {
            'name': article.name, 'room': article.room, 'article_type': article.type,
            'dimensions': article.dimensions, 'material': article.material,
            'color': article.color, 'finish': article.finish,
            'base_price': article.base_price, 'reorder_threshold': article.reorder_threshold,
        }

    def call_service(self, data):
        catalog.update_article(
            self.kwargs['article_id'], data['name'], data['room'], data['article_type'],
            data['dimensions'], data['material'], data['color'], data['finish'],
            data['base_price'], data['reorder_threshold'],
        )

    def get_success_url(self):
        return reverse('article_detail', args=[self.kwargs['article_id']])


class WithdrawArticleView(AdministratorRequiredMixin, View):
    """RF8 Ritira articolo dal catalogo (si invia con un pulsante, non apre una pagina)."""
    http_method_names = ['post']

    def post(self, request, article_id):
        try:
            catalog.withdraw_article(article_id)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, 'Articolo ritirato dal catalogo.')
        return redirect('catalog')


class AssociateOptionView(AdministratorRequiredMixin, ServiceFormView):
    """RF10 Associa opzione ad articolo."""
    template_name = 'showroom/form.html'
    form_class = AssociateOptionForm
    success_message = 'Opzione associata.'
    extra_context = {'title': "Associa opzione all'articolo"}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['article_id'] = self.kwargs['article_id']
        return kwargs

    def call_service(self, data):
        catalog.associate_option(
            self.kwargs['article_id'], data['option'].id,
            data['surcharge'], data['is_available'],
        )

    def get_success_url(self):
        return reverse('article_detail', args=[self.kwargs['article_id']])


class EditCompatibilityView(AdministratorRequiredMixin, ServiceFormView):
    """RF8 Modifica sovrapprezzo e disponibilità di un'opzione associata."""
    template_name = 'showroom/form.html'
    form_class = CompatibilityForm
    success_message = 'Opzione aggiornata.'
    extra_context = {'title': 'Modifica sovrapprezzo e disponibilità'}

    def get_initial(self):
        compatibility = get_object_or_404(
            Compatibility, article_id=self.kwargs['article_id'],
            option_id=self.kwargs['option_id'],
        )
        return {'surcharge': compatibility.surcharge, 'is_available': compatibility.is_available}

    def call_service(self, data):
        catalog.update_compatibility(
            self.kwargs['article_id'], self.kwargs['option_id'],
            data['surcharge'], data['is_available'],
        )

    def get_success_url(self):
        return reverse('article_detail', args=[self.kwargs['article_id']])