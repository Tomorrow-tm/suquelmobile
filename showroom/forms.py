from decimal import Decimal
from django import forms
from django.utils import timezone
from showroom.models import ArticleType, CustomerType, Manufacturer, PaymentMethod, Room


class LoginForm(forms.Form):
    email = forms.EmailField(label='E-mail')
    password = forms.CharField(label='Password', widget=forms.PasswordInput)


# --- Catalogo ---
class ArticleFilterForm(forms.Form):
    """Tutti i filtri sono facoltativi."""
    manufacturer = forms.ModelChoiceField(
        label='Produttore', queryset=Manufacturer.objects.order_by('name'),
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
    tax_code = forms.CharField(label='Codice fiscale', max_length=16, required=False)
    company_name = forms.CharField(label='Denominazione', max_length=200, required=False)
    vat_number = forms.CharField(label='Partita IVA', max_length=11, required=False)
    email = forms.EmailField(label='E-mail')
    phone_number = forms.CharField(label='Telefono', max_length=20)


class RegisterCustomerForm(CustomerDataForm):
    customer_type = forms.ChoiceField(label='Tipo di cliente', choices=CustomerType.choices)
    field_order = ['customer_type']


# --- Ordini ---


class OrderLineForm(forms.Form):
    """Quantità + una scelta per ogni caratteristica personalizzabile."""
    quantity = forms.IntegerField(label='Quantità', min_value=1, initial=1)

    def __init__(self, *args, article, selected=(), **kwargs):
        super().__init__(*args, **kwargs)
        groups = {}
        self.option_groups = []
        compatibilities = article.compatibilities.select_related('option').order_by('option__characteristic', 'option__value')
        for comp in compatibilities:
            groups.setdefault(comp.option.characteristic, []).append(comp)
        for index, (characteristic, comps) in enumerate(groups.items()):
            choices = [('', 'Nessuna (standard)')]
            display_choices = []
            initial = ''
            for comp in comps:
                if not comp.is_available and comp.option_id not in selected:
                    continue
                label = f'{comp.option.value} (+{comp.surcharge} €)'
                if not comp.is_available:
                    label += ' (non disponibile)'
                option_id = str(comp.option_id)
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


class ShipmentPlanForm(forms.Form):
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
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
    )


class PickupDateForm(forms.Form):
    pickup_date = forms.DateField(
        label='Data di ritiro',
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pickup_date'].widget.attrs['max'] = timezone.localdate().isoformat()


class DeliverForm(forms.Form):
    actual_date = forms.DateField(
        label='Data effettiva di consegna',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
    )


class LineSelectionForm(forms.Form):
    """Scelta di una o più righe di un ordine tramite caselle da spuntare."""
    lines = forms.ModelMultipleChoiceField(
        label='Righe', queryset=None, widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, lines, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['lines'].queryset = lines
        self.fields['lines'].label_from_instance = self.get_line_label

    def get_line_label(self, line):
        label = (
            f'{line.article.name} ({line.article.manufacturer.name}) - '
            f'quantità da ordinare: {line.get_to_order_quantity()}'
        )
        if line.status == "TO_ORDER":
            options = ', '.join(str(option) for option in line.options.all())
            label += f' - Opzioni: {options or "Nessuna"}'

        if line.status == "ORDERED" and line.expected_arrival_date:
            date = line.expected_arrival_date.strftime('%d/%m/%Y')
            label += f' - Data prevista di arrivo: {date}'

        return label


class SupplyForm(LineSelectionForm):
    expected_arrival_date = forms.DateField(
        label='Data di arrivo prevista (comunicata dal produttore)',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
    )

    def get_line_label(self, line):
        options = ', '.join(str(option) for option in line.options.all()) or 'Standard'
        return f'{line.article.name} · {line.article.manufacturer.name} · {options}'


class StockReceiptForm(forms.Form):
    quantity = forms.IntegerField(label='Unità ricevute', min_value=1)
