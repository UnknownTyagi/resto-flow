import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from .accounts import Membership, Role, TenantModel

User = settings.AUTH_USER_MODEL


def choices(name, values):
    return models.TextChoices(name, values)


Channel = choices('Channel', 'ONLINE WAITER')
OrderType = choices('OrderType', 'DINE_IN TAKEAWAY DELIVERY')
Status = choices('Status', 'RECEIVED ACCEPTED PREPARING READY SERVED CLOSED REJECTED CANCELLED')
PaymentState = choices('PaymentState', 'UNPAID PENDING PAID FAILED')


def money():
    return models.DecimalField(max_digits=10, decimal_places=2, default=0)


class Order(TenantModel):
    number = models.PositiveIntegerField()
    channel = models.CharField(max_length=10, choices=Channel, default=Channel.ONLINE)
    order_type = models.CharField(max_length=10, choices=OrderType, default=OrderType.DINE_IN)
    tables = models.ManyToManyField('myapp.DiningTable', blank=True, related_name='orders')
    pax = models.PositiveIntegerField(default=1)
    customer = models.ForeignKey(User, models.SET_NULL, null=True, blank=True, related_name='orders')
    waiter = models.ForeignKey(User, models.SET_NULL, null=True, blank=True, related_name='served_orders')
    chef = models.ForeignKey(User, models.SET_NULL, null=True, blank=True, related_name='cooked_orders')
    status = models.CharField(max_length=10, choices=Status, default=Status.RECEIVED)
    payment_status = models.CharField(max_length=10, choices=PaymentState, default=PaymentState.UNPAID)
    address = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=200, blank=True)
    subtotal = money()
    discount = money()
    tax = money()
    total = money()
    tracking_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['restaurant', 'number'], name='unique_order_number')]

    def clean(self):
        super().clean()
        for field, role in (('waiter', Role.WAITER), ('chef', Role.KITCHEN)):
            user_id = getattr(self, f'{field}_id')
            if user_id and not Membership.objects.filter(
                    user_id=user_id, restaurant_id=self.restaurant_id, role=role).exists():
                raise ValidationError({field: 'Not this role in this restaurant.'})

    def table_numbers(self):
        """'3' or '3, 4' for the tables of this order."""
        return ', '.join(str(t.number) for t in self.tables.order_by('number'))

    def __str__(self):
        return f'RF{self.number} ({self.restaurant})'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name='items')
    menu_item = models.ForeignKey('myapp.MenuItem', models.PROTECT)
    name_snapshot = models.CharField(max_length=100)
    price_snapshot = money()
    qty = models.PositiveIntegerField(default=1)
    note = models.CharField(max_length=100, blank=True)

    def clean(self):
        if self.order_id and self.menu_item_id and self.order.restaurant_id != self.menu_item.restaurant_id:
            raise ValidationError('Dish belongs to another restaurant.')


class OrderStatusLog(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name='logs')
    status = models.CharField(max_length=10, choices=Status)
    user = models.ForeignKey(User, models.SET_NULL, null=True, blank=True)
    reason = models.CharField(max_length=200, blank=True)
    time = models.DateTimeField(auto_now_add=True)