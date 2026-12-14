from django.contrib import admin
from showroom.models import Article, Compatibility, EmployeeRole, Manufacturer, Option


class AdministratorModelAdmin(admin.ModelAdmin):
    """Consente le operazioni di catalogo solo agli amministratori."""

    def _is_administrator(self, request):
        user = request.user
        return user.is_superuser or getattr(user, 'role', None) == EmployeeRole.ADMINISTRATOR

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


@admin.register(Manufacturer)
class ManufacturerAdmin(AdministratorModelAdmin):
    list_display = ('name', 'phone_number', 'email')
    search_fields = ('name', 'email', 'phone_number')
    ordering = ('name',)


@admin.register(Option)
class OptionAdmin(AdministratorModelAdmin):
    list_display = ('characteristic', 'value')
    search_fields = ('characteristic', 'value')
    ordering = ('characteristic', 'value')


class CompatibilityInline(admin.TabularInline):
    model = Compatibility
    autocomplete_fields = ('option',)
    extra = 0
    fields = ('option', 'surcharge', 'is_available')


@admin.register(Article)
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
