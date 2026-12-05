from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from showroom.models import Customer
from .common import save_validated


def _normalize(value):
    """Stringa vuota -> None, altrimenti toglie gli spazi."""
    return (value or '').strip() or None


def register_customer(customer_type, first_name, last_name, tax_code,
                      company_name, vat_number, email, phone_number):
    tax_code = _normalize(tax_code)
    customer = Customer(
        type=customer_type,
        first_name=(first_name or '').strip(),
        last_name=(last_name or '').strip(),
        tax_code=tax_code.upper() if tax_code else None,
        company_name=(company_name or '').strip(),
        vat_number=_normalize(vat_number),
        email=email,
        phone_number=phone_number,
    )
    return save_validated(customer)


def update_customer(customer_id, first_name, last_name, tax_code,
                    company_name, vat_number, email, phone_number):
    """Il tipo (privato/azienda) non è modificabile."""
    customer = get_object_or_404(Customer, pk=customer_id)
    tax_code = _normalize(tax_code)
    customer.first_name = (first_name or '').strip()
    customer.last_name = (last_name or '').strip()
    customer.tax_code = tax_code.upper() if tax_code else None
    customer.company_name = (company_name or '').strip()
    customer.vat_number = _normalize(vat_number)
    customer.email = email
    customer.phone_number = phone_number
    save_validated(customer)


def search_customers(text):
    """Ogni parola inserita deve comparire in nome, cognome, denominazione, C.F. o P.IVA."""
    words = (text or '').split()
    if not words:
        raise ValidationError('Inserisci un testo di ricerca.')
    customers = Customer.objects.all()
    for word in words:
        customers = customers.filter(
            Q(first_name__icontains=word) | Q(last_name__icontains=word)
            | Q(company_name__icontains=word) | Q(tax_code__icontains=word)
            | Q(vat_number__icontains=word)
        )
    return customers.order_by('last_name', 'company_name')