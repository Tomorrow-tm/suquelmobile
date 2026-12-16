from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.core.exceptions import ValidationError
from showroom.models import (
    Article, Compatibility, Employee, EmployeeRole, Manufacturer, Option,
)

<<<<<<< HEAD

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
=======
admin.site.site_header = 'SuQuelMobile - Gestione'
admin.site.site_title = 'SuQuelMobile'


def _is_active_employee(user):
    return user.is_active and (
        user.is_superuser or getattr(user, 'role', None) in EmployeeRole.values
    )
>>>>>>> admin-fix


class AdministratorOnlyMixin:
    """Solo gli amministratori usano queste sezioni. Nessuno può eliminare dati:
    gli RF non lo prevedono (gli articoli si ritirano)."""

    def _is_administrator(self, request):
        user = request.user
        return user.is_active and (
            user.is_superuser or getattr(user, 'role', None) == EmployeeRole.ADMINISTRATOR
        )

    def has_module_permission(self, request):
        return self._is_administrator(request)

    def has_view_permission(self, request, obj=None):
        return self._is_administrator(request)

<<<<<<< HEAD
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

=======
>>>>>>> admin-fix
    def has_add_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_change_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_delete_permission(self, request, obj=None):
        return False


# --- RF2: dipendenti ---

class EmployeeCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Employee
        fields = ('first_name', 'last_name', 'email', 'role')


class EmployeeChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Employee
        fields = '__all__'


@admin.register(Employee)
class EmployeeAdmin(AdministratorOnlyMixin, UserAdmin):
    add_form = EmployeeCreationForm
    form = EmployeeChangeForm
    list_display = ('email', 'first_name', 'last_name', 'role', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('last_name', 'first_name')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Dati', {'fields': ('first_name', 'last_name', 'role', 'is_active')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('first_name', 'last_name', 'email', 'role', 'password1', 'password2'),
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        # un amministratore non può cambiare ruolo o disattivare se stesso
        if obj and obj == request.user:
            return ('role', 'is_active')
        return ()


# --- RF6, RF9: produttori e opzioni ---

@admin.register(Manufacturer)
class ManufacturerAdmin(AdministratorOnlyMixin, admin.ModelAdmin):
    list_display = ('name', 'phone_number', 'email')
    search_fields = ('name', 'email', 'phone_number')
    ordering = ('name',)

    def has_module_permission(self, request):
        return _is_active_employee(request.user)

    def has_view_permission(self, request, obj=None):
        return _is_active_employee(request.user)


@admin.register(Option)
class OptionAdmin(AdministratorOnlyMixin, admin.ModelAdmin):
    list_display = ('characteristic', 'value')
    search_fields = ('characteristic', 'value')
    ordering = ('characteristic', 'value')

    def has_change_permission(self, request, obj=None):
        # RF9 prevede solo l'inserimento: un'opzione già associata non si modifica
        allowed = super().has_change_permission(request, obj)
        return allowed and (obj is None or not obj.compatibilities.exists())


# --- RF7, RF8, RF10: articoli e compatibilità ---

class CompatibilityInline(AdministratorOnlyMixin, admin.TabularInline):
    model = Compatibility
    autocomplete_fields = ('option',)
    extra = 0
    fields = ('option', 'surcharge', 'is_available')

    def has_add_permission(self, request, obj=None):
        allowed = super().has_add_permission(request, obj)
        return allowed and (obj is None or obj.is_active)

    def has_change_permission(self, request, obj=None):
        allowed = super().has_change_permission(request, obj)
        return allowed and (obj is None or obj.is_active)


@admin.register(Article)
class ArticleAdmin(AdministratorOnlyMixin, admin.ModelAdmin):
    list_display = (
        'name', 'manufacturer', 'room', 'type', 'base_price',
        'stock', 'reorder_threshold', 'is_active',
    )
    list_filter = ('is_active', 'manufacturer', 'room', 'type')
    search_fields = ('name', 'manufacturer__name')
    autocomplete_fields = ('manufacturer',)
    inlines = (CompatibilityInline,)
    ordering = ('name',)
    actions = ('withdraw_selected',)

    def has_change_permission(self, request, obj=None):
        # un articolo ritirato resta consultabile ma non modificabile (come nei services)
        allowed = super().has_change_permission(request, obj)
        return allowed and (obj is None or obj.is_active)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            # produttore e giacenza non si cambiano qui; il ritiro passa dall'azione
            return ('manufacturer', 'stock', 'is_active')
        return ('is_active',)

    @admin.action(description='Ritira dal catalogo gli articoli selezionati',
                  permissions=['change'])
    def withdraw_selected(self, request, queryset):
        done = 0
        for article in queryset:
            try:
                article.withdraw()
                done += 1
            except ValidationError as error:
                self.message_user(request, f'{article}: {error.messages[0]}', messages.WARNING)
        if done:
            self.message_user(request, f'Articoli ritirati: {done}.', messages.SUCCESS)