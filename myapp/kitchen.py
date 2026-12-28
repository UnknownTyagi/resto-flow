"""Kitchen Display: the board of running orders and the sold out switches."""
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .models import MenuItem, Order, OrderItem, Role
from .permissions import restaurant_required

kitchen_only = restaurant_required(Role.KITCHEN)

COLUMNS = (  # status, title, next status, button
    ('RECEIVED', 'New', 'ACCEPTED', 'Accept'),
    ('ACCEPTED', 'Accepted', 'PREPARING', 'Start preparing'),
    ('PREPARING', 'Preparing', 'READY', 'Mark ready'),
    ('READY', 'Ready', 'SERVED', 'Mark as served'),
)
LATE_MINUTES = 20


def stations(restaurant):
    return sorted(set(MenuItem.objects.filter(restaurant=restaurant).values_list('station', flat=True)))


def board(restaurant, station=''):
    """The four columns, oldest order first. A station sees only its own dishes."""
    items = OrderItem.objects.select_related('menu_item').order_by('pk')
    orders = (Order.objects.filter(restaurant=restaurant, status__in=[c[0] for c in COLUMNS])
              .select_related('chef').prefetch_related(Prefetch('items', queryset=items), 'logs', 'tables')
              .order_by('created'))
    columns = [{'status': s, 'title': t, 'next': n, 'button': b, 'cards': []} for s, t, n, b in COLUMNS]
    by_status = {c['status']: c for c in columns}
    for order in orders:
        lines = list(order.items.all())
        shown = [i for i in lines if not station or i.menu_item.station == station]
        if not shown:
            continue
        since = max((log.time for log in order.logs.all() if log.status == order.status), default=order.created)
        by_status[order.status]['cards'].append({
            'order': order, 'items': shown, 'others': len(lines) - len(shown),
            'tables': ', '.join(str(t.number) for t in sorted(order.tables.all(), key=lambda t: t.number)),
            'created': int(order.created.timestamp()), 'since': int(since.timestamp())})
    return columns


@never_cache
@kitchen_only
def kitchen(request):
    station = request.GET.get('station', '')
    dishes = MenuItem.objects.filter(restaurant=request.restaurant).order_by('name')
    if station:
        dishes = dishes.filter(station=station)
    return render(request, 'kitchen/board.html', {
        'title': 'Kitchen', 'columns': board(request.restaurant, station), 'station': station,
        'stations': stations(request.restaurant), 'dishes': dishes, 'late': LATE_MINUTES,
        'query': urlencode({'station': station})})


@never_cache
@kitchen_only
def kitchen_data(request):
    """Asked every 5 seconds: the board again, and which orders are new."""
    columns = board(request.restaurant, request.GET.get('station', ''))
    html = render_to_string('kitchen/columns.html', {'columns': columns}, request=request)
    return JsonResponse({'html': html, 'new': [c['order'].number for c in columns[0]['cards']]})


@require_POST
@kitchen_only
def sold_out(request, pk):
    dish = get_object_or_404(MenuItem, pk=pk, restaurant=request.restaurant)
    dish.is_available = not dish.is_available
    dish.save(update_fields=['is_available'])
    query = urlencode({'station': request.POST.get('station', '')})
    return redirect(reverse('kitchen', args=[request.restaurant.slug]) + '?' + query)