from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models


class EmployeeRole(models.TextChoices):
    STANDARD = 'STANDARD', 'Dipendente'
    ADMINISTRATOR = 'ADMINISTRATOR', 'Amministratore'


class EmployeeManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'email è obbligatoria")
        if extra_fields.get('role') == EmployeeRole.ADMINISTRATOR:
            extra_fields['is_staff'] = True
        email = self.normalize_email(email)
        employee = self.model(email=email, **extra_fields)
        employee.set_password(password)
        employee.save(using=self._db)
        return employee

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('role', EmployeeRole.ADMINISTRATOR)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class Employee(AbstractBaseUser, PermissionsMixin):
    first_name = models.CharField('Nome', max_length=100)
    last_name = models.CharField('Cognome', max_length=100)
    email = models.EmailField('E-mail', unique=True)
    role = models.CharField('Ruolo', max_length=20, choices=EmployeeRole.choices, default=EmployeeRole.STANDARD)
    is_active = models.BooleanField('Attivo', default=True)
    is_staff = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'dipendente'
        verbose_name_plural = 'dipendenti'

    objects = EmployeeManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'

    def is_administrator(self):
        return bool(self.is_active and (self.is_superuser or self.role == EmployeeRole.ADMINISTRATOR))

    def __str__(self):
        return self.get_full_name()

    def save(self, *args, **kwargs):
        self.is_staff = bool(self.is_superuser or self.role in EmployeeRole.values)
        super().save(*args, **kwargs)



class CustomerType(models.TextChoices):
    PRIVATE = 'PRIVATE', 'Privato'
    COMPANY = 'COMPANY', 'Azienda'


class Customer(models.Model):
    type = models.CharField(max_length=10, choices=CustomerType.choices)
    
    #Privato
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    tax_code = models.CharField(max_length=16, null=True, blank=True, unique=True)
    
    #Azienda
    company_name = models.CharField(max_length=200, blank=True)
    vat_number = models.CharField(max_length=11, null=True, blank=True, unique=True)
    
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)

    def clean(self):
        # Trasforma eventuali stringhe vuote in None (NULL) per non rompere unique=True
        if self.tax_code == '':
            self.tax_code = None
        if self.vat_number == '':
            self.vat_number = None

        # Controlla i campi in base al tipo di cliente
        if self.type == CustomerType.PRIVATE:
            if not self.first_name or not self.last_name or not self.tax_code:
                raise ValidationError("Per un privato devi inserire nome, cognome e codice fiscale.")
            if self.company_name or self.vat_number:
                raise ValidationError("Un privato non può avere denominazione o partita IVA.")

        elif self.type == CustomerType.COMPANY:
            if not self.company_name or not self.vat_number:
                raise ValidationError("Per un'azienda devi inserire denominazione e partita IVA.")
            if self.first_name or self.last_name or self.tax_code:
                raise ValidationError("Un'azienda non può avere nome, cognome o codice fiscale.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def get_display_name(self):
        if self.type == CustomerType.PRIVATE:
            return f'{self.first_name} {self.last_name}'
        return self.company_name

    def get_fiscal_code(self):
        return self.tax_code if self.type == CustomerType.PRIVATE else self.vat_number

    def __str__(self):
        return self.get_display_name()