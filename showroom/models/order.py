from datetime import date
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from .catalog import Article, Compatibility, Option
from .people import Customer


class OrderStatus(models.TextChoices):
    DRAFT = 'DRAFT', 'Bozza'
    CONFIRMED = 'CONFIRMED', 'Confermato'
    COMPLETED = 'COMPLETED', 'Completato'
    CANCELLED = 'CANCELLED', 'Annullato'


class LineStatus(models.TextChoices):
    TO_ORDER = 'TO_ORDER', 'Da ordinare'
    ORDERED = 'ORDERED', 'Ordinata'
    AVAILABLE = 'AVAILABLE', 'Disponibile'


class PaymentMethod(models.TextChoices):
    BANK_TRANSFER = 'BANK_TRANSFER', 'Bonifico'
    CARD = 'CARD', 'Carta'
    CASH = 'CASH', 'Contanti'
    CHEQUE = 'CHEQUE', 'Assegno'


class ShipmentStatus(models.TextChoices):
    PLANNED = 'PLANNED', 'Pianificata'
    IN_TRANSIT = 'IN_TRANSIT', 'In transito'
    DELIVERED = 'DELIVERED', 'Consegnata'


def validate_options(article, options):
    characteristics = set()
    for option in options:
        if option.characteristic in characteristics:
            raise ValidationError(
                f'Puoi scegliere una sola opzione per la caratteristica "{option.get_characteristic_display()}".'
            )
        characteristics.add(option.characteristic)
        try:
            compatibility = article.get_compatibility(option)
        except Compatibility.DoesNotExist:
            raise ValidationError(f'L\'opzione "{option}" non è compatibile con questo articolo.')
        if not compatibility.is_available:
            raise ValidationError(f'L\'opzione "{option}" non è disponibile.')


class Order(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='orders')
    created_at = models.DateField(auto_now_add=True)
    home_delivery_requested = models.BooleanField(
        default=False, verbose_name='Consegna a domicilio richiesta'
    )
    status = models.CharField(
        max_length=20, choices=OrderStatus.choices, default=OrderStatus.DRAFT
    )

    def __str__(self):
        return f'Ordine {self.id} - {self.customer}'


    def _require_status(self, status, message):
        if self.status != status:
            raise ValidationError(message)

    def _require_draft(self):
        self._require_status(OrderStatus.DRAFT, 'L\'ordine non è più in bozza.')

    def _require_confirmed(self):
        self._require_status(OrderStatus.CONFIRMED, 'L\'ordine non è confermato.')

    def _require_own_line(self, line):
        if line.order_id != self.id:
            raise ValidationError('La riga non appartiene a questo ordine.')


    def is_draft(self):
        return self.status == OrderStatus.DRAFT


    def add_line(self, article, quantity, options):
        self._require_draft()
        if not article.is_active:
            raise ValidationError('L\'articolo è stato ritirato dal catalogo.')
        if quantity <= 0:
            raise ValidationError('La quantità deve essere un intero maggiore di zero.')
        options = list(options)
        validate_options(article, options)
        with transaction.atomic():
            line = OrderLine.objects.create(
                order=self,
                article=article,
                quantity=quantity,
                unit_price=article.calculate_price(options),
            )
            line.options.set(options)
        return line

    def remove_line(self, line):
        self._require_draft()
        self._require_own_line(line)
        line.delete()

    def change_line_quantity(self, line, quantity):
        self._require_draft()
        self._require_own_line(line)
        if quantity <= 0:
            raise ValidationError('La quantità deve essere un intero maggiore di zero.')
        line.quantity = quantity
        line.save()

    def change_line_options(self, line, options):
        self._require_draft()
        self._require_own_line(line)
        options = list(options)
        validate_options(line.article, options)
        with transaction.atomic():
            line.options.set(options)
            line.unit_price = line.article.calculate_price(options)
            line.save()

    def confirm(self):
        self._require_draft()
        lines = list(self.lines.all())
        if not lines:
            raise ValidationError('Un ordine senza righe non può essere confermato.')
        with transaction.atomic():
            # Blocca gli articoli in ordine stabile prima di leggere opzioni, prezzi e scorte.
            articles = Article.objects.select_for_update().order_by('pk').in_bulk(
                {line.article_id for line in lines}
            )
            for line in lines:
                line.article = articles[line.article_id]
                validate_options(line.article, list(line.options.all()))
                line.unit_price = line.get_unit_price()
                line.assign_availability()
            self.status = OrderStatus.CONFIRMED
            self.save()

    def cancel(self):
        self._require_draft()

        with transaction.atomic():
            for line in self.lines.all():
                line.unit_price = line.get_unit_price()
                line.save(update_fields=['unit_price'])

            self.status = OrderStatus.CANCELLED
            self.save()


    def get_total(self):
        total = Decimal('0.00')
        for line in self.lines.all():
            total += line.get_subtotal()
        return total

    def get_paid_amount(self):
        total = self.payments.aggregate(total=models.Sum('amount'))['total']
        return total if total is not None else Decimal('0.00')

    def get_residual(self):
        return self.get_total() - self.get_paid_amount()

    def add_payment(self, amount, method):
        self._require_confirmed()
        if amount <= 0:
            raise ValidationError('L\'importo deve essere maggiore di zero.')
        with transaction.atomic():
            # Blocca l'ordine per evitare due pagamenti simultanei che superano il totale
            Order.objects.select_for_update().get(pk=self.pk)
            if amount > self.get_residual():
                raise ValidationError('L\'importo supera l\'importo residuo dell\'ordine.')
            return Payment.objects.create(order=self, amount=amount, method=method)


    def get_lines_to_order(self):
        return self.lines.filter(status=LineStatus.TO_ORDER)

    def get_ordered_lines(self):
        return self.lines.filter(status=LineStatus.ORDERED)

    def request_supply(self, lines, expected_arrival_date):
        self._require_confirmed()
        lines = list(lines)
        if not lines:
            raise ValidationError('Seleziona almeno una riga.')
        for line in lines:
            self._require_own_line(line)
            if line.status != LineStatus.TO_ORDER:
                raise ValidationError('Puoi richiedere solo righe in stato "Da ordinare".')
        if len({line.article.manufacturer_id for line in lines}) > 1:
            raise ValidationError('Le righe selezionate devono avere lo stesso produttore.')
        if expected_arrival_date < date.today():
            raise ValidationError('La data di arrivo prevista non può essere passata.')
        with transaction.atomic():
            for line in lines:
                line.mark_ordered(expected_arrival_date)

    def register_arrival(self, lines):
        self._require_confirmed()
        lines = list(lines)
        if not lines:
            raise ValidationError('Seleziona almeno una riga.')
        for line in lines:
            self._require_own_line(line)
        with transaction.atomic():
            for line in lines:
                line.mark_arrived()


    def set_delivery_preference(self, home_delivery_requested):
        if self.status not in (OrderStatus.DRAFT, OrderStatus.CONFIRMED):
            raise ValidationError('La modalità di consegna non è più modificabile.')
        if self.home_delivery_requested == home_delivery_requested:
            return
        if Shipment.objects.filter(order=self).exists():
            raise ValidationError('La modalità non può essere modificata dopo la pianificazione della spedizione.')
        self.home_delivery_requested = home_delivery_requested
        self.save(update_fields=['home_delivery_requested'])

    def plan_shipment(self, street, street_number, postal_code, city, expected_date):
        self._require_confirmed()
        if not self.home_delivery_requested:
            raise ValidationError('La spedizione può essere pianificata solo su richiesta di consegna a casa.')
        if Shipment.objects.filter(order=self).exists():
            raise ValidationError('L\'ordine ha già una spedizione.')
        if self.get_lines_to_order().exists():
            raise ValidationError('Ci sono righe ancora da ordinare al produttore.')
        for line in self.get_ordered_lines():
            if expected_date < line.expected_arrival_date:
                raise ValidationError(
                    'La data di consegna non può precedere l\'arrivo previsto della merce.'
                )
        return Shipment.objects.create(
            order=self,
            street=street,
            street_number=street_number,
            postal_code=postal_code,
            city=city,
            expected_date=expected_date,
        )
    
    def get_completion_errors(self):
        errors = []
        if self.lines.exclude(status=LineStatus.AVAILABLE).exists():
            errors.append('Non tutti gli articoli sono disponibili.')
        if self.get_residual() != 0:
            errors.append('Il pagamento non è stato saldato.')
        if self.home_delivery_requested:
            shipment = Shipment.objects.filter(order=self).first()
            if shipment is None:
                errors.append('La spedizione richiesta non è stata pianificata.')
            elif not shipment.is_delivered():
                errors.append('La spedizione non è stata consegnata.')
        return errors

    def can_be_completed(self):
        if self.status != OrderStatus.CONFIRMED:
            return False
        return not self.get_completion_errors()

    def complete(self):
        self._require_confirmed()
        errors = self.get_completion_errors()
        if errors:
            raise ValidationError('L\'ordine non può essere completato: ' + ' '.join(errors))
        self.status = OrderStatus.COMPLETED
        self.save()

class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='lines')
    article = models.ForeignKey(Article, on_delete=models.PROTECT, related_name='order_lines')
    options = models.ManyToManyField(Option, blank=True, related_name='order_lines')
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    available_quantity = models.PositiveIntegerField(default=0)
    # Vuoto finché l'ordine è in bozza; viene valorizzato alla conferma
    status = models.CharField(max_length=20, choices=LineStatus.choices, null=True, blank=True)
    expected_arrival_date = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name='orderline_quantity_positive'),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name='orderline_unit_price_non_negative'),
            models.CheckConstraint(
                condition=models.Q(available_quantity__lte=models.F('quantity')),
                name='orderline_available_not_over_quantity',
            ),
        ]

    def __str__(self):
        return f'{self.article} x{self.quantity}'

    def is_customized(self):
        return self.options.exists()

    def get_subtotal(self):
        return self.get_unit_price() * self.quantity

    def get_to_order_quantity(self):
        return self.quantity - self.available_quantity

    def get_unit_price(self):
        if self.order.status == OrderStatus.DRAFT:
            try:
                return self.article.calculate_price(self.options.all())
            except Compatibility.DoesNotExist:
                # Bozza precedente al blocco della sostituzione delle opzioni.
                return self.unit_price
        return self.unit_price

    def has_missing_options(self):
        return self.options.exclude(compatibilities__article_id=self.article_id).exists()

    def assign_availability(self):
        article = self.article
        if not article.is_active:
            if self.is_customized():
                raise ValidationError(f"L'articolo {article.name} è stato ritirato e non può più essere personalizzato.")
            if self.quantity > article.stock:
                raise ValidationError(f"Giacenza insufficiente per l'articolo ritirato {article.name}. Pezzi disponibili: {article.stock}.")
        if self.is_customized():
            self.available_quantity = 0
        else:
            self.available_quantity = min(article.stock, self.quantity)
            if self.available_quantity > 0:
                article.decrease_stock(self.available_quantity)
        if self.available_quantity == self.quantity:
            self.status = LineStatus.AVAILABLE
        else:
            self.status = LineStatus.TO_ORDER
        self.save()

    def mark_ordered(self, expected_arrival_date):
        if self.status != LineStatus.TO_ORDER:
            raise ValidationError('La riga non è in stato "Da ordinare".')
        self.status = LineStatus.ORDERED
        self.expected_arrival_date = expected_arrival_date
        self.save()

    def mark_arrived(self):
        if self.status != LineStatus.ORDERED:
            raise ValidationError('La riga non è in stato "Ordinata".')
        self.available_quantity = self.quantity
        self.status = LineStatus.AVAILABLE
        self.save()

class Payment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    paid_at = models.DateField(default=timezone.localdate)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='payment_amount_positive'),
        ]

    def __str__(self):
        return f'Pagamento {self.amount} - ordine {self.order_id}'


class Shipment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='shipment')
    street = models.CharField(max_length=200)
    street_number = models.CharField(max_length=10)
    postal_code = models.CharField(max_length=10)
    city = models.CharField(max_length=100)
    expected_date = models.DateField()
    actual_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=ShipmentStatus.choices, default=ShipmentStatus.PLANNED
    )

    def __str__(self):
        return f'Spedizione ordine {self.order_id}'

    def is_delivered(self):
        return self.status == ShipmentStatus.DELIVERED
    
    def start_transit(self):
        if self.status != ShipmentStatus.PLANNED:
            raise ValidationError('La spedizione non è in stato "Pianificata".')
        if self.order.lines.exclude(status=LineStatus.AVAILABLE).exists():
            raise ValidationError('Non tutti gli articoli sono disponibili.')
        self.status = ShipmentStatus.IN_TRANSIT
        self.save()

    def deliver(self, actual_date):
        if self.status != ShipmentStatus.IN_TRANSIT:
            raise ValidationError('La spedizione non è in transito.')
        if actual_date > timezone.localdate():
            raise ValidationError('La data effettiva di consegna non può essere futura.')
        self.actual_date = actual_date
        self.status = ShipmentStatus.DELIVERED
        self.save()
