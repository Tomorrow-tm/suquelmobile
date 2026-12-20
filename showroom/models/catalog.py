from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models


class Room(models.TextChoices):
    BEDROOM = 'BEDROOM', 'Camera da letto'
    KITCHEN = 'KITCHEN', 'Cucina'
    LIVING_ROOM = 'LIVING_ROOM', 'Soggiorno'
    BATHROOM = 'BATHROOM', 'Bagno'
    OFFICE = 'OFFICE', 'Ufficio'
    OUTDOOR = 'OUTDOOR', 'Esterno'
    OTHER = 'OTHER', 'Altro'


class ArticleType(models.TextChoices):
    BED = 'BED', 'Letto'
    SEATING = 'SEATING', 'Sedute'
    SOFA = 'SOFA', 'Divano'
    TABLE = 'TABLE', 'Tavolo'
    STORAGE = 'STORAGE', 'Contenitore'
    ACCESSORY = 'ACCESSORY', 'Accessorio'
    OTHER = 'OTHER', 'Altro'


class Characteristic(models.TextChoices):
    COLOR = 'COLOR', 'Colore'
    MATERIAL = 'MATERIAL', 'Materiale'
    FINISH = 'FINISH', 'Finitura'
    DIMENSIONS = 'DIMENSIONS', 'Dimensioni'
    SHAPE = 'SHAPE', 'Forma'
    HANDLES = 'HANDLES', 'Maniglie'


class Manufacturer(models.Model):
    name = models.CharField('Denominazione', max_length=200, unique=True)
    phone_number = models.CharField('Telefono', max_length=20)
    email = models.EmailField('E-mail')

    class Meta:
        verbose_name = 'produttore'
        verbose_name_plural = 'produttori'

    def __str__(self):
        return self.name


class Option(models.Model):
    characteristic = models.CharField('Caratteristica', max_length=20, choices=Characteristic.choices)
    value = models.CharField('Valore', max_length=100)

    class Meta:
        verbose_name = 'opzione'
        verbose_name_plural = 'opzioni'
        constraints = [
            models.UniqueConstraint(
                fields=['characteristic', 'value'],
                name='unique_option_characteristic_value',
            ),
        ]

    def __str__(self):
        return f'{self.get_characteristic_display()}: {self.value}'


class Article(models.Model):
    manufacturer = models.ForeignKey(
        Manufacturer, on_delete=models.PROTECT, related_name='articles',
        verbose_name='Produttore')
    name = models.CharField('Nome commerciale', max_length=200)
    room = models.CharField('Ambiente', max_length=20, choices=Room.choices)
    type = models.CharField('Tipologia', max_length=20, choices=ArticleType.choices)
    dimensions = models.CharField('Dimensioni', max_length=100)
    material = models.CharField('Materiale', max_length=100)
    color = models.CharField('Colore', max_length=100)
    finish = models.CharField('Finitura', max_length=100)
    base_price = models.DecimalField('Prezzo base', max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField('Giacenza', default=0)
    reorder_threshold = models.PositiveIntegerField('Soglia di riordino', default=0)
    is_active = models.BooleanField('In vendita', default=True)

    class Meta:
        verbose_name = 'articolo'
        verbose_name_plural = 'articoli'
        constraints = [
            models.UniqueConstraint(
                fields=['manufacturer', 'name'],
                name='unique_article_name_per_manufacturer',
            ),
            models.CheckConstraint(
                condition=models.Q(base_price__gt=0),
                name='article_base_price_positive',
            ),
        ]


    def withdraw(self):
        if not Article.objects.filter(pk=self.pk, is_active=True).update(is_active=False):
            raise ValidationError("L'articolo è già stato ritirato.")
        self.is_active = False

    def set_stock(self, quantity, *, expected_stock=None):
        if quantity < 0:
            raise ValidationError('La giacenza non può essere negativa.')
        # Confronto e scrittura in una sola istruzione, anche per moduli aperti da tempo.
        current = self.stock if expected_stock is None else expected_stock
        updated = Article.objects.filter(pk=self.pk, is_active=True, stock=current).update(stock=quantity)
        if not updated:
            raise ValidationError('La giacenza è cambiata o l’articolo è stato ritirato. Verifica i dati aggiornati.')
        self.stock = quantity

    def decrease_stock(self, quantity):
        # Anche un articolo ritirato può coprire una riga standard già in bozza.
        updated = Article.objects.filter(pk=self.pk, stock__gte=quantity).update(
            stock=models.F('stock') - quantity
        )
        if not updated:
            raise ValidationError('Giacenza insufficiente.')
        self.refresh_from_db(fields=['stock'])

    def get_available_options(self):
        return self.compatibilities.filter(is_available=True).select_related('option')

    def get_associable_options(self):
        return Option.objects.exclude(compatibilities__article=self)
    
    def get_compatibility(self, option):
        return self.compatibilities.get(option=option)

    def calculate_price(self, options):
        total = self.base_price
        for option in options:
            total += self.get_compatibility(option).surcharge
        return total

    def __str__(self):
        return self.name


class Compatibility(models.Model):
    article = models.ForeignKey(
        Article, on_delete=models.CASCADE, related_name='compatibilities',
        verbose_name='Articolo')
    option = models.ForeignKey(
        Option, on_delete=models.PROTECT, related_name='compatibilities',
        verbose_name='Opzione')
    surcharge = models.DecimalField('Sovrapprezzo', max_digits=10, decimal_places=2, default=Decimal('0.00'))
    is_available = models.BooleanField('Disponibile', default=True)

    class Meta:
        verbose_name = 'compatibilità'
        verbose_name_plural = 'compatibilità'
        constraints = [
            models.UniqueConstraint(
                fields=['article', 'option'],
                name='unique_compatibility_article_option',
            ),
            models.CheckConstraint(
                condition=models.Q(surcharge__gte=0),
                name='compatibility_surcharge_non_negative',
            ),
        ]

    def __str__(self):
        return f'{self.article} - {self.option}'
