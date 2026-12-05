from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from showroom.models import Employee, EmployeeRole


def add_employee(first_name, last_name, email, password, role):
    if not first_name.strip() or not last_name.strip():
        raise ValidationError('Nome e cognome sono obbligatori.')
    validate_email(email)
    if role not in EmployeeRole.values:
        raise ValidationError('Ruolo non valido.')
    if Employee.objects.filter(email__iexact=email).exists():
        raise ValidationError('Esiste già un dipendente con questa e-mail.')
    validate_password(password)
    return Employee.objects.create_user(
        email=email,
        password=password,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        role=role,
    )


def login(email, password):
    """Verifica le credenziali e restituisce il dipendente. La sessione la crea la view."""
    employee = authenticate(username=email, password=password)
    if employee is None:
        raise ValidationError('Credenziali errate.')
    return employee