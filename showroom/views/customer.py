from urllib.parse import urlencode

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import TemplateView

from showroom.forms import CustomerDataForm, CustomerSearchForm, RegisterCustomerForm
from showroom.models import Customer
from showroom.services import customer
from .mixins import ServiceFormView


def _customer_initial(customer_record):
    return {
        'first_name': customer_record.first_name,
        'last_name': customer_record.last_name,
        'tax_code': customer_record.tax_code,
        'company_name': customer_record.company_name,
        'vat_number': customer_record.vat_number,
        'email': customer_record.email,
        'phone_number': customer_record.phone_number,
    }


def _customer_list_context(request, editing_customer=None, edit_form=None):
    next_url = request.GET.get('next', request.POST.get('return_next', 'edit_customer'))
    if next_url not in {'edit_customer', 'customer_orders'}:
        next_url = 'edit_customer'

    search_text = request.GET.get('text', request.POST.get('return_text', '')).strip()
    results = Customer.objects.order_by('last_name', 'company_name')
    search_form = CustomerSearchForm({'text': search_text}) if search_text else CustomerSearchForm()
    if search_text and search_form.is_valid():
        try:
            results = customer.search_customers(search_form.cleaned_data['text'])
        except ValidationError as error:
            search_form.add_error(None, error.messages)

    if next_url == 'edit_customer':
        for customer_record in results:
            form = (
                edit_form
                if editing_customer and customer_record.id == editing_customer.id and edit_form
                else CustomerDataForm(initial=_customer_initial(customer_record))
            )
            form.auto_id = f'customer-{customer_record.pk}-%s'
            customer_record.edit_form = form
            customer_record.edit_is_company = customer_record.type == 'COMPANY'

    return {
        'search_form': search_form,
        'results': results,
        'next_url': next_url,
        'is_register_page': False,
        'editing_customer': editing_customer,
    }


class CustomerFormView(LoginRequiredMixin, ServiceFormView):
    def form_valid(self, form):
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError as error:
            # Due operatori possono superare insieme il controllo di unicità.
            if not error.args or error.args[0] != 1062:
                raise
            form.add_error(None, 'Codice fiscale o partita IVA già registrati.')
            return self.form_invalid(form)


class RegisterCustomerView(CustomerFormView):
    """RF3 Registra cliente."""
    template_name = 'showroom/customer_search.html'
    form_class = RegisterCustomerForm
    extra_context = {'is_register_page': True}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer_form'] = context['form']
        context['customer_is_company'] = context['form']['customer_type'].value() == 'COMPANY'
        return context

    def call_service(self, data):
        customer.register_customer(
            data['customer_type'], data['first_name'], data['last_name'], data['tax_code'],
            data['company_name'], data['vat_number'], data['email'], data['phone_number'],
        )

    def get_success_url(self):
        return reverse('customer_search')


class CustomerSearchView(LoginRequiredMixin, TemplateView):
    """RF4 Cerca cliente e mostra l'elenco completo quando la ricerca è vuota."""
    template_name = 'showroom/customer_search.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        edit_id = self.request.GET.get('edit', '')
        editing_customer = None
        edit_form = None
        if edit_id.isdigit():
            editing_customer = get_object_or_404(Customer, pk=int(edit_id))
            edit_form = CustomerDataForm(initial=_customer_initial(editing_customer))
        context.update(_customer_list_context(self.request, editing_customer, edit_form))
        context['customer_form'] = RegisterCustomerForm()
        context['customer_is_company'] = False
        return context


class EditCustomerView(CustomerFormView):
    """RF5 Modifica cliente nel menu a tendina della schermata clienti."""
    template_name = 'showroom/customer_search.html'
    form_class = CustomerDataForm

    def get_customer(self):
        return get_object_or_404(Customer, pk=self.kwargs['customer_id'])

    def get_initial(self):
        return _customer_initial(self.get_customer())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        editing_customer = self.get_customer()
        context.update(_customer_list_context(self.request, editing_customer, context['form']))
        context.update(
            customer_form=RegisterCustomerForm(),
            editing_customer=editing_customer,
            customer_is_company=editing_customer.type == 'COMPANY',
        )
        return context

    def call_service(self, data):
        customer.update_customer(
            self.kwargs['customer_id'], data['first_name'], data['last_name'],
            data['tax_code'], data['company_name'], data['vat_number'],
            data['email'], data['phone_number'],
        )

    def get_success_url(self):
        params = {}
        search_text = self.request.POST.get('return_text', '').strip()
        next_url = self.request.POST.get('return_next', '')
        if search_text:
            params['text'] = search_text
        if next_url in {'edit_customer', 'customer_orders'}:
            params['next'] = next_url
        url = reverse('customer_search')
        return f'{url}?{urlencode(params)}' if params else url
