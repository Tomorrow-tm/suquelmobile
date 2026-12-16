from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from showroom.models import (
    Article, Compatibility, Employee, EmployeeRole, Manufacturer, Option,
)


def _is_active_employee(user):
    return user.is_active and (
        user.is_superuser or getattr(user, 'role', None) in EmployeeRole.values
    )


class AdministratorAuthenticationForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        if not user.is_active:
            return super().confirm_login_allowed(user)
        if _is_active_employee(user):
            return
        raise ValidationError('Solo i dipendenti attivi possono accedere a Django Admin.')


class EmployeeAdminSite(admin.AdminSite):
    login_form = AdministratorAuthenticationForm

    def has_permission(self, request):
        return _is_active_employee(request.user)


employee_admin_site = EmployeeAdminSite(name='suquelmobile_admin')


class AdministratorModelAdmin(admin.ModelAdmin):
    """Consente le operazioni di catalogo solo agli amministratori."""

    def _is_administrator(self, request):
        user = request.user
        return user.is_active and (
            user.is_superuser or getattr(user, 'role', None) == EmployeeRole.ADMINISTRATOR
        )

    def has_module_permission(self, request):
        return self._is_administrator(request)

    def has_view_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_add_permission(self, request):
        return self._is_administrator(request)

    def has_change_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_administrator(request)


class EmployeeCreationForm(forms.ModelForm):
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Conferma password', widget=forms.PasswordInput)

    class Meta:
        model = Employee
        fields = ('email', 'first_name', 'last_name', 'role', 'is_active')

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            self.add_error('password2', 'Le password non coincidono.')
        elif password1:
            try:
                validate_password(password1)
            except ValidationError as error:
                self.add_error('password1', error)
        return cleaned_data

    def save(self, commit=True):
        employee = super().save(commit=False)
        employee.set_password(self.cleaned_data['password1'])
        employee.is_staff = True
        if commit:
            employee.save()
        return employee


class EmployeeChangeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ('email', 'first_name', 'last_name', 'role', 'is_active')


@admin.register(Employee, site=employee_admin_site)
class EmployeeAdmin(AdministratorModelAdmin):
    list_display = ('email', 'first_name', 'last_name', 'role', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('email',)

    def get_form(self, request, obj=None, **kwargs):
        kwargs['form'] = EmployeeCreationForm if obj is None else EmployeeChangeForm
        return super().get_form(request, obj, **kwargs)

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return [(None, {'fields': (
                'email', 'first_name', 'last_name', 'role', 'is_active',
                'password1', 'password2',
            )})]
        return [(None, {'fields': (
            'email', 'first_name', 'last_name', 'role', 'is_active', 'password',
        )})]

    def get_readonly_fields(self, request, obj=None):
        return ('password',) if obj else ()

    def save_model(self, request, obj, form, change):
        obj.is_staff = True
        super().save_model(request, obj, form, change)


@admin.register(Manufacturer, site=employee_admin_site)
class ManufacturerAdmin(AdministratorModelAdmin):
    list_display = ('name', 'phone_number', 'email')
    search_fields = ('name', 'email', 'phone_number')
    ordering = ('name',)

    def has_module_permission(self, request):
        return _is_active_employee(request.user)

    def has_view_permission(self, request, obj=None):
        return _is_active_employee(request.user)


@admin.register(Option, site=employee_admin_site)
class OptionAdmin(AdministratorModelAdmin):
    list_display = ('characteristic', 'value')
    search_fields = ('characteristic', 'value')
    ordering = ('characteristic', 'value')


class CompatibilityInline(admin.TabularInline):
    model = Compatibility
    autocomplete_fields = ('option',)
    extra = 0
    fields = ('option', 'surcharge', 'is_available')

    def _is_administrator(self, request):
        user = request.user
        return user.is_active and (
            user.is_superuser or getattr(user, 'role', None) == EmployeeRole.ADMINISTRATOR
        )

    def has_view_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_add_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_change_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_administrator(request)


@admin.register(Article, site=employee_admin_site)
class ArticleAdmin(AdministratorModelAdmin):
    list_display = (
        'name', 'manufacturer', 'room', 'type', 'base_price',
        'stock', 'reorder_threshold', 'is_active',
    )
    list_filter = ('is_active', 'manufacturer', 'room', 'type')
    search_fields = ('name', 'manufacturer__name')
    autocomplete_fields = ('manufacturer',)
    inlines = (CompatibilityInline,)
    ordering = ('name',)

    def get_readonly_fields(self, request, obj=None):
        # La giacenza iniziale si inserisce alla creazione; gli aggiornamenti
        # successivi restano nell'area Magazzino dell'applicazione.
        return ('stock',) if obj else ()
