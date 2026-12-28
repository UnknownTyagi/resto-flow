from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Count, Max, Q

from myapp.models import (DiningTable, Membership, MenuItem, Order, OrderItem, OrderStatusLog,
                          Restaurant, Role)

# The only status moves that are allowed (roadmap section 7)
MOVES = {
    'RECEIVED': ('ACCEPTED', 'REJECTED', 'CANCELLED'),
    'ACCEPTED': ('PREPARING',),
    'PREPARING': ('READY',),
    'READY': ('SERVED',),
    'SERVED': ('CLOSED',),
}
# Which staff role may make each move. CANCELLED is for the customer, CLOSED is automatic.
STAFF_MOVES = {
    'ACCEPTED': (Role.WAITER, Role.KITCHEN),
    'REJECTED': (Role.WAITER, Role.KITCHEN),
    'PREPARING': (Role.KITCHEN,),
    'READY': (Role.KITCHEN,),
    'SERVED': (Role.WAITER, Role.KITCHEN),
}
FINISHED = ('CLOSED', 'REJECTED', 'CANCELLED')  # these no longer hold a table
STEPS = ('RECEIVED', 'ACCEPTED', 'PREPARING', 'READY', 'SERVED')
MINUTES_LEFT = {'RECEIVED': 20, 'ACCEPTED': 18, 'PREPARING': 15}  # rough estimate


class TableTaken(ValueError):
    pass


def totals(restaurant, lines):
    """lines = [(dish, qty)]. All money is worked out on the server."""
    subtotal = sum((d.price * q for d, q in lines), Decimal('0'))
    tax = (subtotal * restaurant.tax_percent / 100).quantize(Decimal('0.01'), ROUND_HALF_UP)
    return subtotal, tax, subtotal + tax


def cart_lines(restaurant, cart):
    dishes = MenuItem.objects.filter(restaurant=restaurant, pk__in=cart).order_by('name')
    return [(d, cart[str(d.pk)]) for d in dishes]


def my_tables(restaurant, user):
    """Tables where this customer already has a running order."""
    return set(Order.objects.filter(restaurant=restaurant, customer=user, tables__isnull=False)
               .exclude(status__in=FINISHED).values_list('tables', flat=True))


def table_problem(tables, pax, mine):
    """Why these tables cannot be taken together, or '' if they can."""
    for table in tables:
        if table.pk not in mine and table.status != DiningTable.Status.AVAILABLE:
            return f'Table {table.number} is {table.status.lower()}. Choose another one.'
    seats = sum(t.seats for t in tables)
    if seats < pax:
        return f'These tables have {seats} seats for {pax} people. Choose more tables.'
    for table in tables:
        if table.pk not in mine and seats - table.seats >= pax:
            return f'You do not need table {table.number}. Please leave it for others.'
    return ''


@transaction.atomic
def place_order(restaurant, user, cart, **details):
    Restaurant.objects.select_for_update().get(pk=restaurant.pk)  # one order at a time
    lines = cart_lines(restaurant, cart)
    if not lines or len(lines) != len(cart) or any(not d.is_available for d, _ in lines):
        raise ValueError('Your cart is empty or a dish is no longer available.')
    # read the tables again inside the lock, and only from this restaurant
    chosen = details.pop('tables', None) or []
    tables = list(DiningTable.objects.filter(restaurant=restaurant, pk__in=[t.pk for t in chosen]))
    if chosen:
        if len(tables) != len(chosen):
            raise TableTaken('Choose tables of this restaurant only.')
        problem = table_problem(tables, details.get('pax', 1), my_tables(restaurant, user))
        if problem:
            raise TableTaken(problem)
    if details.get('order_type', 'DINE_IN') != 'DELIVERY':
        details['address'] = restaurant.name  # eaten or collected at the restaurant
    last = Order.objects.filter(restaurant=restaurant).aggregate(n=Max('number'))['n'] or 200
    subtotal, tax, total = totals(restaurant, lines)
    order = Order.objects.create(restaurant=restaurant, number=last + 1, customer=user,
                                 subtotal=subtotal, tax=tax, total=total, **details)
    OrderItem.objects.bulk_create([
        OrderItem(order=order, menu_item=d, name_snapshot=d.name, price_snapshot=d.price, qty=q)
        for d, q in lines])
    OrderStatusLog.objects.create(order=order, status=order.status, user=user)
    if tables:
        order.tables.set(tables)
        DiningTable.objects.filter(pk__in=[t.pk for t in tables]).update(status=DiningTable.Status.OCCUPIED)
    return order


def free_table(order):
    for table in order.tables.all():
        if not table.orders.exclude(status__in=FINISHED).exists():
            DiningTable.objects.filter(pk=table.pk).update(status=DiningTable.Status.AVAILABLE)


def least_busy_chef(restaurant):
    """The kitchen member with the fewest orders being cooked, or None."""
    chefs = Membership.objects.filter(restaurant=restaurant, role=Role.KITCHEN, user__is_active=True)
    busy = Count('user__cooked_orders', filter=Q(user__cooked_orders__restaurant=restaurant,
                                                 user__cooked_orders__status__in=('ACCEPTED', 'PREPARING')))
    member = chefs.annotate(busy=busy).order_by('busy', 'pk').first()
    return member.user if member else None


@transaction.atomic
def move_order(order, status, user, reason=''):
    """Change the status, write the log, free the table. Raises ValueError if not allowed."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if status not in MOVES.get(order.status, ()):
        raise ValueError(f'RF{order.number} cannot go from {order.status} to {status}.')
    if status == 'REJECTED' and not reason.strip():
        raise ValueError('Give a reason for rejecting.')
    if status == 'CLOSED' and order.payment_status != 'PAID':
        raise ValueError('An order closes only when it is served and paid.')
    order.status = status
    if status == 'ACCEPTED' and not order.chef_id:
        order.chef = least_busy_chef(order.restaurant)
    order.save(update_fields=['status', 'chef', 'updated'])
    OrderStatusLog.objects.create(order=order, status=status, user=user, reason=reason.strip()[:200])
    if status == 'SERVED' and order.payment_status == 'PAID':
        return move_order(order, 'CLOSED', user)
    if status in FINISHED:
        free_table(order)
    return order


def progress(order):
    """Everything the tracking page and its JSON need."""
    logs = {log.status: log for log in order.logs.order_by('time', 'pk')}
    status = 'SERVED' if order.status == 'CLOSED' else order.status
    reached = STEPS.index(status) if status in STEPS else -1
    eta = None
    if order.status in MINUTES_LEFT and order.status in logs:
        eta = logs[order.status].time + timedelta(minutes=MINUTES_LEFT[order.status])
    steps = [{'key': key, 'label': key.title(), 'done': i <= reached, 'current': i == reached,
              'time': logs[key].time if key in logs else None} for i, key in enumerate(STEPS)]
    ended = logs.get(order.status) if order.status in ('REJECTED', 'CANCELLED') else None
    return {'status': order.status, 'label': order.get_status_display().title(), 'steps': steps,
            'eta': eta, 'reason': ended.reason if ended else ''}