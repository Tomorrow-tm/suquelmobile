from decimal import Decimal
from django import forms
from showroom.models import ArticleType, CustomerType, EmployeeRole, Manufacturer, Room
from showroom.services import catalog


class LoginForm(forms.Form):
    email = forms.EmailField(label='E-mail')
    password = forms.CharField(label='Password', widget=forms.PasswordInput)


class EmployeeForm(forms.Form):
    first_name = forms.CharField(label='Nome', max_length=100)
    last_name = forms.CharField(label='Cognome', max_length=100)
    email = forms.EmailField(label='E-mail')
    password = forms.CharField(label='Password iniziale', widget=forms.PasswordInput)
    role = forms.ChoiceField(label='Ruolo', choices=EmployeeRole.choices)


# --- Catalogo ---

class ManufacturerForm(forms.Form):
    name = forms.CharField(label='Denominazione', max_length=200)
    phone_number = forms.CharField(label='Telefono', max_length=20)
    email = forms.EmailField(label='E-mail')


class OptionForm(forms.Form):
    characteristic = forms.CharField(label='Caratteristica (es. Colore)', max_length=100)
    value = forms.CharField(label='Valore (es. Rosso)', max_length=100)


class ArticleDataForm(forms.Form):
    """Campi che si possono inserire e modificare."""
    name = forms.CharField(label='Nome commerciale', max_length=200)
    room = forms.ChoiceField(label='Ambiente', choices=Room.choices)
    article_type = forms.ChoiceField(label='Tipologia', choices=ArticleType.choices)
    dimensions = forms.CharField(label='Dimensioni', max_length=100)
    material = forms.CharField(label='Materiale', max_length=100)
    color = forms.CharField(label='Colore', max_length=100)
    finish = forms.CharField(label='Finitura', max_length=100)
    base_price = forms.DecimalField(
        label='Prezzo base', max_digits=10, decimal_places=2, min_value=Decimal('0.01')
    )
    reorder_threshold = forms.IntegerField(label='Soglia di riordino', min_value=0)


class AddArticleForm(ArticleDataForm):
    """In inserimento si scelgono anche produttore e giacenza iniziale."""
    manufacturer = forms.ModelChoiceField(
        label='Produttore', queryset=Manufacturer.objects.none()
    )
    stock = forms.IntegerField(label='Giacenza iniziale', min_value=0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['manufacturer'].queryset = catalog.get_manufacturers()


class ArticleFilterForm(forms.Form):
    """Tutti i filtri sono facoltativi."""
    manufacturer = forms.ModelChoiceField(
        label='Produttore', queryset=Manufacturer.objects.none(),
        required=False, empty_label='Tutti',
    )
    room = forms.ChoiceField(
        label='Ambiente', required=False, choices=[('', 'Tutti')] + list(Room.choices)
    )
    article_type = forms.ChoiceField(
        label='Tipologia', required=False, choices=[('', 'Tutte')] + list(ArticleType.choices)
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['manufacturer'].queryset = catalog.get_manufacturers()


class CompatibilityForm(forms.Form):
    surcharge = forms.DecimalField(
        label='Sovrapprezzo', max_digits=10, decimal_places=2,
        min_value=Decimal('0'), initial=Decimal('0'),
    )
    is_available = forms.BooleanField(label='Disponibile', required=False, initial=True)


class AssociateOptionForm(CompatibilityForm):
    option = forms.ModelChoiceField(label='Opzione', queryset=None)
    field_order = ['option', 'surcharge', 'is_available']

    def __init__(self, *args, article_id, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo le opzioni non ancora associate a questo articolo
        self.fields['option'].queryset = catalog.get_associable_options(article_id)


# --- Clienti ---

class CustomerSearchForm(forms.Form):
    text = forms.CharField(label='Nome, denominazione, codice fiscale o partita IVA')


class CustomerDataForm(forms.Form):
    """Dati modificabili. Si compilano i campi del privato oppure quelli dell'azienda."""
    first_name = forms.CharField(label='Nome', max_length=100, required=False)
    last_name = forms.CharField(label='Cognome', max_length=100, required=False)
    tax_code = forms.CharField(label='Codice fiscale', max_length=16, required=False)
    company_name = forms.CharField(label='Denominazione', max_length=200, required=False)
    vat_number = forms.CharField(label='Partita IVA', max_length=11, required=False)
    email = forms.EmailField(label='E-mail')
    phone_number = forms.CharField(label='Telefono', max_length=20)


class RegisterCustomerForm(CustomerDataForm):
    customer_type = forms.ChoiceField(label='Tipo di cliente', choices=CustomerType.choices)
    field_order = ['customer_type']