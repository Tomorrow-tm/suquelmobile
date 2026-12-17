from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.views.generic import FormView


class ServiceFormView(FormView):
    """Base per i moduli che chiamano un service.

    Ogni view figlia scrive solo call_service(); gli errori di regola
    vengono aggiunti al form e mostrati nella pagina corrente.
    """

    def call_service(self, data):
        raise NotImplementedError

    def form_valid(self, form):
        try:
            self.call_service(form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error.messages)
            return self.form_invalid(form)
        return super().form_valid(form)
