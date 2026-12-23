from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError


def login(email, password):
    """Verifica le credenziali e restituisce il dipendente. La sessione la crea la view."""
    employee = authenticate(username=email, password=password)
    if employee is None:
        raise ValidationError('Credenziali errate.')
    return employee