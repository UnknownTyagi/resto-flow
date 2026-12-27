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
    list_display = ('__str__', 'order_type', 'table', 'address', 'status', 'total', 'created')
    list_filter = ('restaurant', 'status', 'order_type')
    search_fields = ('number', 'address', 'customer__username', 'customer__email')
    readonly_fields = ('status', 'created')  # status changes only through the buttons below
    inlines = [ItemInline, LogInline]
    actions = ['next_step', 'reject']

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


for model in apps.get_app_config('myapp').get_models():
    if admin.site.is_registered(model):
        continue
    has_restaurant = any(f.name == 'restaurant' for f in model._meta.fields)
    admin.site.register(model, type(f'{model.__name__}Admin', (ModelAdmin,), {
        'list_display': ('__str__', 'restaurant') if has_restaurant else ('__str__',),
        'list_filter': ('restaurant',) if has_restaurant else (),
    }))