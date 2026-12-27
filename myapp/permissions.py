from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.urls import reverse

from .models import Membership, Restaurant, Role

PAGES = {Role.OWNER: 'owner', Role.WAITER: 'waiter', Role.KITCHEN: 'kitchen'}


def memberships(user):
    return (Membership.objects.filter(user=user, restaurant__is_active=True)
            .select_related('restaurant').order_by('pk'))


def home_url(membership):
    return reverse(PAGES[membership.role], args=[membership.restaurant.slug])


def restaurant_required(*roles):
    """Allow only staff of this restaurant who have one of these roles."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, slug, **kwargs):
            restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
            mine = list(memberships(request.user))
            current = next((m for m in mine if m.restaurant_id == restaurant.pk), None)
            if current is None or current.role not in roles:
                raise PermissionDenied
            request.restaurant = restaurant
            request.switcher = [(m.restaurant.name, home_url(m), m == current) for m in mine]
            request.role = current.role
            return view(request, **kwargs)

        return wrapper

    return decorator