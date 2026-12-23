import re
from decimal import Decimal
from typing import cast

from django import forms
from django.core.validators import MinValueValidator, RegexValidator
from django.db.models import DecimalField
from django.utils import timezone
from showroom.models import (
    ArticleType, Characteristic, Compatibility, CustomerType, LineStatus, Option, OrderLine, PaymentMethod, Room,
)
from showroom.services import catalog


class LoginForm(forms.Form):
    email = forms.EmailField(label='E-mail')
    password = forms.CharField(label='Password', strip=False, widget=forms.PasswordInput)


# --- Catalogo ---
class ArticleFilterForm(forms.Form):
    """Tutti i filtri sono facoltativi."""
    manufacturer = forms.ModelChoiceField(
        label='Produttore', queryset=catalog.get_manufacturers(),
        required=False, empty_label='Tutti',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
    )
    room = forms.ChoiceField(
        label='Ambiente', required=False, choices=[('', 'Tutti')] + list(Room.choices),
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
    )
    article_type = forms.ChoiceField(
        label='Tipologia', required=False, choices=[('', 'Tutte')] + list(ArticleType.choices),
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
    )
    understock = forms.BooleanField(
        label='Articoli sottoscorta', required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )


# --- Clienti ---

class CustomerSearchForm(forms.Form):
    text = forms.CharField(label='Nome, denominazione, codice fiscale o partita IVA')


class CustomerDataForm(forms.Form):
    """Dati modificabili. Si compilano i campi del privato oppure quelli dell'azienda."""
    first_name = forms.CharField(label='Nome', max_length=100, required=False)
    last_name = forms.CharField(label='Cognome', max_length=100, required=False)
    tax_code = forms.CharField(
        label='Codice fiscale', max_length=16, required=False,
        # Nei campi numerici sono ammesse anche le lettere di omocodia.
        validators=[RegexValidator(
            r'^[A-Z]{6}[0-9LMNPQRSTUV]{2}[ABCDEHLMPRST][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]$',
            'Inserisci un codice fiscale di 16 caratteri nel formato corretto.',
            flags=re.IGNORECASE | re.ASCII,
        )],
    )
    company_name = forms.CharField(label='Denominazione', max_length=200, required=False)
    vat_number = forms.RegexField(
        label='Partita IVA', regex=r'^[0-9]{11}$', max_length=11, required=False,
        error_messages={'invalid': 'La partita IVA deve contenere 11 cifre.'},
    )
    email = forms.EmailField(label='E-mail')
    phone_number = forms.CharField(label='Telefono', max_length=20)

    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number']
        if not re.fullmatch(r'\+?[0-9]{3,15}', re.sub(r'[ ()./-]', '', phone)):
            raise forms.ValidationError('Inserisci un recapito telefonico valido.')
        return phone


class RegisterCustomerForm(CustomerDataForm):
    customer_type = forms.ChoiceField(label='Tipo di cliente', choices=CustomerType.choices)
    field_order = ['customer_type']


# --- Ordini ---


class OrderLineForm(forms.Form):
    """Quantità + una scelta per ogni caratteristica personalizzabile."""
    quantity = forms.IntegerField(
        label='Quantità', min_value=1, max_value=2_147_483_647, initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control quantity-input'}),
    )

    def __init__(self, *args, article, selected=(), **kwargs):
        super().__init__(*args, **kwargs)
        groups = {}
        self.option_groups = []
        compatibilities = (
            article.compatibilities.select_related('option') if selected else article.get_available_options()
        ).order_by('option__characteristic', 'option__value')
        self.article = article
        self.surcharges = {}
        for comp in compatibilities:
            groups.setdefault(comp.option.characteristic, []).append(comp)
        # Mantieni visibili anche le vecchie scelte rimaste senza associazione.
        missing = set(selected) - {comp.option_id for comp in compatibilities}
        for option in Option.objects.filter(pk__in=missing):
            groups.setdefault(option.characteristic, []).append(
                Compatibility(option=option, is_available=False, surcharge=None)
            )
        # L'indice dipende dalla caratteristica, anche quando il catalogo cambia.
        for index, characteristic in enumerate(Characteristic.values):
            comps = groups.get(characteristic, [])
            choices = [('', 'Nessuna (standard)')]
            display_choices = []
            initial = ''
            for comp in comps:
                if not comp.is_available and comp.option_id not in selected:
                    continue
                label = comp.option.value
                if comp.surcharge is not None:
                    label += f' (+{comp.surcharge} €)'
                if not comp.is_available:
                    label += ' (non disponibile)'
                option_id = str(comp.option_id)
                self.surcharges[option_id] = comp.surcharge
                choices.append((option_id, label))
                display_choices.append({
                    'value': option_id,
                    'option_value': comp.option.value,
                    'surcharge': comp.surcharge,
                    'available': comp.is_available,
                })
                if comp.option_id in selected:
                    initial = option_id
            if len(choices) == 1:
                continue
            field_name = f'option_{index}'
            self.fields[field_name] = forms.ChoiceField(
                label=comps[0].option.get_characteristic_display(),
                choices=choices, required=False, initial=initial,
                error_messages={
                    'invalid_choice': 'Scegli un’opzione valida. L’opzione selezionata non è più disponibile.',
                },
            )
            bound_field = self[field_name]
            self.option_groups.append({
                'name': field_name,
                'characteristic': characteristic,
                'label': comps[0].option.get_characteristic_display(),
                'key': str(characteristic).lower(),
                'is_color': str(characteristic).lower() == 'color',
                'choices': display_choices,
                'selected_value': str(bound_field.value() or ''),
                'errors': [],
            })
        for option_group in self.option_groups:
            option_group['errors'] = self[option_group['name']].errors

    def clean(self):
        data = super().clean() or {}
        for key in self.data:
            if not key.startswith('option_'):
                continue
            values = self.data.getlist(key) if hasattr(self.data, 'getlist') else [self.data[key]]
            if key not in self.fields or len(values) != 1:
                raise forms.ValidationError('Rivedi le opzioni selezionate prima di salvare la riga.')
        price = self.article.base_price + sum(
            self.surcharges[value] or 0 for key, value in data.items() if key.startswith('option_') and value
        )
        validate_unit_price(price)
        return data


def validate_unit_price(price):
    field = cast(DecimalField, OrderLine._meta.get_field('unit_price'))
    try:
        field.clean(price, None)
    except forms.ValidationError:
        raise forms.ValidationError('Il prezzo con le opzioni supera il limite consentito per una riga.') from None


def get_selected_option_ids(cleaned_data):
    """Dai dati del form OrderLineForm ricava gli id delle opzioni scelte."""
    return [int(value) for key, value in cleaned_data.items()
            if key.startswith('option_') and value]


# --- Approvvigionamento, spedizione, pagamenti, magazzino ---

class PaymentForm(forms.Form):
    amount = forms.DecimalField(
        label='Importo', max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '0.01', 'step': '0.01'}),
    )
    method = forms.ChoiceField(
        label='Metodo di pagamento', choices=PaymentMethod.choices,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


class ShipmentDateForm(forms.Form):
    """La consegna prevista o effettiva non può precedere la creazione dell'ordine."""
    date_field = None

    def __init__(self, *args, order_date, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields[self.date_field]
        field.validators.append(MinValueValidator(
            order_date, message='La data di consegna non può precedere la data dell’ordine.',
        ))
        field.widget.attrs['min'] = order_date.isoformat()


class ShipmentPlanForm(ShipmentDateForm):
    date_field = 'expected_date'
    street = forms.CharField(
        label='Via', max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    street_number = forms.CharField(
        label='Civico', max_length=10,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    postal_code = forms.CharField(
        label='CAP', max_length=10,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    city = forms.CharField(
        label='Città', max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    expected_date = forms.DateField(
        label='Data prevista di consegna',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'form-control'}),
    )


class DeliverForm(ShipmentDateForm):
    date_field = 'actual_date'
    actual_date = forms.DateField(
        label='Data effettiva di consegna',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'form-control'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['actual_date'].widget.attrs['max'] = timezone.localdate().isoformat()


class LineSelectionForm(forms.Form):
    """Scelta di una o più righe di un ordine tramite caselle da spuntare."""
    group = 'arrival'
    lines = forms.ModelMultipleChoiceField(
        label='Righe', queryset=None, widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, lines, **kwargs):
        kwargs.setdefault('auto_id', f'id_{self.group}_%s')
        super().__init__(*args, **kwargs)
        field = cast(forms.ModelMultipleChoiceField, self.fields['lines'])
        field.queryset = lines
        field.label_from_instance = self.get_line_label

    @staticmethod
    def get_line_label(line):
        options = ', '.join(str(option) for option in line.options.all()) or 'Standard'
        quantity_label = 'Da ricevere' if line.status == LineStatus.ORDERED else 'Da ordinare'
        label = (
            f'Riga #{line.pk} · {line.article.name} ({line.article.manufacturer.name}) · '
            f'{options} · {quantity_label}: {line.get_to_order_quantity()}'
        )
        if line.status == LineStatus.ORDERED and line.expected_arrival_date:
            label += f' · Arrivo previsto: {line.expected_arrival_date:%d/%m/%Y}'
        return label


class SupplyForm(LineSelectionForm):
    group = 'supply'
    expected_arrival_date = forms.DateField(
        label='Data di arrivo prevista (comunicata dal produttore)',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
    )


class StockForm(forms.Form):
    expected_stock = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    quantity = forms.IntegerField(
        label='Nuova giacenza totale', min_value=0, max_value=2_147_483_647,
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 'step': 1, 'inputmode': 'numeric',
        }),
    )
