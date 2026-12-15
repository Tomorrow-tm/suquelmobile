from django.contrib.auth import login as django_login
from django.core.exceptions import ValidationError
from django.urls import reverse_lazy
from django.views.generic import FormView
from showroom.forms import LoginForm
from showroom.services import auth


class EmployeeLoginView(FormView):
    """RF1: Login Dipendente."""
    template_name = 'showroom/login.html'
    form_class = LoginForm
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        try:
            employee = auth.login(form.cleaned_data['email'], form.cleaned_data['password'])
        except ValidationError as error:
            form.add_error(None, error)
            return self.form_invalid(form)
        django_login(self.request, employee)
        return super().form_valid(form)
