from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.views.generic import FormView


class AdministratorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Pagina riservata agli amministratori."""

    def test_func(self):
        return self.request.user.is_administrator()


class ServiceFormView(FormView):
    """Base per i moduli che chiamano un service.

    Ogni view figlia scrive solo call_service(); la gestione degli errori
    di regola (ValidationError) e del messaggio di successo è qui, una volta sola.
    """
    success_message = ''

    def call_service(self, data):
        raise NotImplementedError

    def form_valid(self, form):
        try:
            self.call_service(form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error.messages)
            return self.form_invalid(form)
        messages.success(self.request, self.success_message)
        return super().form_valid(form)