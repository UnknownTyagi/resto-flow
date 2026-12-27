"""JSON API: live order status (read) and staff status changes (write)."""
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .customer import visible_order
from .models import Order, Role
from .permissions import restaurant_required
from .services.orders import STAFF_MOVES, move_order, progress


def clock(value):
    return timezone.localtime(value).strftime('%I:%M %p').lstrip('0') if value else ''


@never_cache
def order_status(request, slug, number):
    data = progress(visible_order(request, slug, number))
    for step in data['steps']:
        step['time'] = clock(step['time'])
    data['eta'] = clock(data['eta'])
    return JsonResponse(data)


@require_POST
@restaurant_required(Role.WAITER, Role.KITCHEN)
def change_status(request, number):
    order = get_object_or_404(Order, restaurant=request.restaurant, number=number)
    status = request.POST.get('status', '')
    if request.role not in STAFF_MOVES.get(status, ()):
        return JsonResponse({'error': 'Your role cannot do this.'}, status=403)
    try:
        order = move_order(order, status, request.user, request.POST.get('reason', ''))
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)
    return JsonResponse({'status': order.status})