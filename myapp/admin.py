from django.apps import apps
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from unfold.admin import ModelAdmin, TabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import DiningTable, Order, OrderItem, OrderStatusLog
from .services.orders import MOVES, move_order

admin.site.unregister(User)


@admin.register(User)
class UnfoldUserAdmin(UserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


class ReadOnlyInline(TabularInline):
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class ItemInline(ReadOnlyInline):
    model = OrderItem
    fields = ('name_snapshot', 'qty', 'price_snapshot', 'note')


class LogInline(ReadOnlyInline):
    model = OrderStatusLog
    fields = ('status', 'user', 'reason', 'time')
    readonly_fields = ('time',)


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_display = ('__str__', 'order_type', 'table_list', 'address', 'status', 'total', 'created')
    list_filter = ('restaurant', 'status', 'order_type')
    search_fields = ('number', 'address', 'customer__username', 'customer__email')
    # status changes only through the buttons below; tables are chosen at checkout
    exclude = ('tables',)
    readonly_fields = ('status', 'table_list', 'created')
    inlines = [ItemInline, LogInline]
    actions = ['next_step', 'reject']

    @admin.display(description='Tables')
    def table_list(self, order):
        return order.table_numbers() or '-'

    def move(self, request, queryset, pick, reason=''):
        for order in queryset:
            try:
                move_order(order, pick(order), request.user, reason)
            except ValueError as error:
                self.message_user(request, str(error), messages.ERROR)

    @admin.action(description='Move to next step')
    def next_step(self, request, queryset):
        self.move(request, queryset, lambda o: MOVES.get(o.status, ('',))[0])

    @admin.action(description='Reject (new orders only)')
    def reject(self, request, queryset):
        self.move(request, queryset, lambda o: 'REJECTED', 'Rejected by the administrator')


@admin.register(DiningTable)
class DiningTableAdmin(ModelAdmin):
    list_display = ('__str__', 'seats', 'status')
    list_editable = ('seats', 'status')
    list_filter = ('restaurant', 'status')


@admin.register(OrderStatusLog)
class OrderStatusLogAdmin(ModelAdmin):
    """History only. To change a status, use the actions on the Orders page."""
    list_display = ('order', 'status', 'user', 'time')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


def basic_admin(model) -> type[ModelAdmin]:
    """A simple admin page for a model that needs nothing special."""
    has_restaurant = any(f.name == 'restaurant' for f in model._meta.fields)

    class BasicAdmin(ModelAdmin):
        list_display = ('__str__', 'restaurant') if has_restaurant else ('__str__',)
        list_filter = ('restaurant',) if has_restaurant else ()

    return BasicAdmin


for item in apps.get_app_config('myapp').get_models():
    if not admin.site.is_registered(item):
        admin.site.register(item, basic_admin(item))