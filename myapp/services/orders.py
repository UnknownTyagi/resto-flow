from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Max

from myapp.models import DiningTable, MenuItem, Order, OrderItem, OrderStatusLog, Restaurant


def totals(restaurant, lines):
    """lines = [(dish, qty)]. All money is worked out on the server."""
    subtotal = sum((d.price * q for d, q in lines), Decimal('0'))
    tax = (subtotal * restaurant.tax_percent / 100).quantize(Decimal('0.01'), ROUND_HALF_UP)
    return subtotal, tax, subtotal + tax


def cart_lines(restaurant, cart):
    dishes = MenuItem.objects.filter(restaurant=restaurant, pk__in=cart).order_by('name')
    return [(d, cart[str(d.pk)]) for d in dishes]


@transaction.atomic
def place_order(restaurant, user, cart, **details):
    Restaurant.objects.select_for_update().get(pk=restaurant.pk)  # one number at a time
    lines = cart_lines(restaurant, cart)
    if not lines or len(lines) != len(cart) or any(not d.is_available for d, _ in lines):
        raise ValueError('Your cart is empty or a dish is no longer available.')
    last = Order.objects.filter(restaurant=restaurant).aggregate(n=Max('number'))['n'] or 200
    subtotal, tax, total = totals(restaurant, lines)
    order = Order.objects.create(restaurant=restaurant, number=last + 1, customer=user,
                                 subtotal=subtotal, tax=tax, total=total, **details)
    OrderItem.objects.bulk_create([
        OrderItem(order=order, menu_item=d, name_snapshot=d.name, price_snapshot=d.price, qty=q)
        for d, q in lines])
    OrderStatusLog.objects.create(order=order, status=order.status, user=user)
    if order.table_id:
        DiningTable.objects.filter(pk=order.table_id).update(status=DiningTable.Status.OCCUPIED)
    return order