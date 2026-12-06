from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.views.generic import FormView
from showroom.forms import CustomerDataForm, CustomerSearchForm, RegisterCustomerForm
from showroom.services import customer
from django.shortcuts import get_object_or_404
from showroom.models import Customer
from .mixins import ServiceFormView



class RegisterCustomerView(LoginRequiredMixin, ServiceFormView):
    """RF3 Registra cliente."""
    template_name = 'showroom/form.html'
    form_class = RegisterCustomerForm
    success_message = 'Cliente registrato.'
    extra_context = {'title': 'Registra cliente'}

    def call_service(self, data):
        self.new_customer = customer.register_customer(
            data['customer_type'], data['first_name'], data['last_name'], data['tax_code'],
            data['company_name'], data['vat_number'], data['email'], data['phone_number'],
        )

    def get_success_url(self):
        return reverse('customer_search')


class CustomerSearchView(LoginRequiredMixin, FormView):
    """RF4 Cerca cliente. Il parametro ?next=... dice dove mandare il cliente scelto."""
    template_name = 'showroom/customer_search.html'
    form_class = CustomerSearchForm

    # Azioni possibili dopo la ricerca: nome dell'URL -> etichetta del pulsante
    ACTIONS = {
        'edit_customer': 'Modifica',
        'customer_orders': 'Ordini',
    }

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.request.method == 'GET' and 'text' in self.request.GET:
            kwargs['data'] = self.request.GET
        return kwargs

    def get(self, request, *args, **kwargs):
        form = self.get_form()
        results = None
        if form.is_bound:
            if form.is_valid():
                try:
                    results = customer.search_customers(form.cleaned_data['text'])
                except ValidationError as error:
                    form.add_error(None, error.messages)
        return self.render_to_response(self.get_context_data(form=form, results=results))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        next_url = self.request.GET.get('next', 'edit_customer')
        if next_url not in self.ACTIONS:
            next_url = 'edit_customer'
        context.update(next_url=next_url, action_label=self.ACTIONS[next_url])
        return context


class EditCustomerView(LoginRequiredMixin, ServiceFormView):
    """RF5 Modifica cliente (il tipo non è modificabile)."""
    template_name = 'showroom/form.html'
    form_class = CustomerDataForm
    success_message = 'Cliente aggiornato.'
    extra_context = {'title': 'Modifica cliente'}

    def get_initial(self):
        c = get_object_or_404(Customer, pk=self.kwargs['customer_id'])
        return {
            'first_name': c.first_name, 'last_name': c.last_name, 'tax_code': c.tax_code,
            'company_name': c.company_name, 'vat_number': c.vat_number,
            'email': c.email, 'phone_number': c.phone_number,
        }

    def call_service(self, data):
        customer.update_customer(
            self.kwargs['customer_id'], data['first_name'], data['last_name'],
            data['tax_code'], data['company_name'], data['vat_number'],
            data['email'], data['phone_number'],
        )

    def get_success_url(self):
        return reverse('customer_search')