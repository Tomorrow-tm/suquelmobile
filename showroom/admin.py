from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.core.exceptions import ValidationError
from showroom.forms import validate_unit_price
from showroom.models import (
    Article, Compatibility, Employee, EmployeeRole, Manufacturer, Option,
)

admin.site.site_header = 'SuQuelMobile - Gestione'
admin.site.site_title = 'SuQuelMobile'


def _is_active_employee(user):
    return user.is_active and (
        user.is_superuser or getattr(user, 'role', None) in EmployeeRole.values
    )


class AdministratorOnlyMixin:
    """Solo gli amministratori usano queste sezioni. Nessuno può eliminare dati:
    gli RF non lo prevedono (gli articoli si ritirano)."""

    @staticmethod
    def _is_administrator(request):
        user = request.user
        return user.is_active and (
            user.is_superuser or getattr(user, 'role', None) == EmployeeRole.ADMINISTRATOR
        )

    def has_module_permission(self, request):
        return self._is_administrator(request)

    def has_view_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_add_permission(self, request, obj=None):
        return self._is_administrator(request)

    def has_change_permission(self, request, obj=None):
        return self._is_administrator(request)

    @staticmethod
    def has_delete_permission(*_args, **_kwargs):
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
    list_display = ('email', 'first_name', 'last_name', 'role', 'is_superuser', 'is_active')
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
            return 'role', 'is_active'
        if isinstance(obj, Employee) and obj.is_superuser:
            return ('role',)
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

class CompatibilityForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and 'option' in self.fields:
            # Le bozze fanno riferimento a questa coppia articolo-opzione.
            self.fields['option'].disabled = True


class CompatibilityFormSet(forms.BaseInlineFormSet):
    def add_fields(self, form, index):
        super().add_fields(form, index)

        option_field = form.fields.get('option')
        if self.instance.pk and not form.instance.pk and isinstance(option_field, forms.ModelChoiceField):
            option_field.queryset = self.instance.get_associable_options()

    def clean(self):
        super().clean()
        if any(self.errors) or self.instance.base_price is None:
            return
        # Si può scegliere al massimo un'opzione per caratteristica. Anche le
        # opzioni disabilitate possono ancora appartenere a bozze da annullare.
        maximums = {}
        for form in self.forms:
            option: Option | None = form.cleaned_data.get('option')
            if option is not None:
                key = option.characteristic
                maximums[key] = max(maximums.get(key, 0), form.cleaned_data['surcharge'])
        validate_unit_price(self.instance.base_price + sum(maximums.values()))


class CompatibilityInline(AdministratorOnlyMixin, admin.TabularInline):
    model = Compatibility
    form = CompatibilityForm
    formset = CompatibilityFormSet
    extra = 0
    fields = ('option', 'surcharge', 'is_available')

    def has_add_permission(self, request, obj=None):
        allowed = super().has_add_permission(request, obj)
        return allowed and (obj is None or obj.is_active)

    def has_change_permission(self, request, obj=None):
        allowed = super().has_change_permission(request, obj)
        return allowed and (obj is None or obj.is_active)


class ArticleAdminForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = '__all__'

    def clean_name(self):
        name = self.cleaned_data['name']

        if self.instance.pk:
            duplicate = Article.objects.filter(
                manufacturer_id=self.instance.manufacturer_id,
                name=name,
            ).exclude(pk=self.instance.pk).exists()

            if duplicate:
                raise ValidationError(
                    'Esiste già un articolo con questo nome per lo stesso produttore.'
                )

        return name


@admin.register(Article)
class ArticleAdmin(AdministratorOnlyMixin, admin.ModelAdmin):
    form = ArticleAdminForm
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

    def get_object(self, request, object_id, from_field=None):
        article = super().get_object(request, object_id, from_field)
        if article is not None and request.method == 'POST':
            # Il salvataggio admin, inclusi gli inline, avviene in una transazione.
            article.refresh_from_db(from_queryset=Article.objects.select_for_update())
        return article

    def has_change_permission(self, request, obj=None):
        # Un articolo ritirato resta consultabile ma non modificabile.
        allowed = super().has_change_permission(request, obj)
        return allowed and (obj is None or obj.is_active)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            # produttore e giacenza non si cambiano qui; il ritiro passa dall'azione
            return 'manufacturer', 'stock', 'is_active'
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
