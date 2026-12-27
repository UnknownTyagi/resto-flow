from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render

from .models import DiningTable, MenuItem, Restaurant, Role
from .permissions import home_url, memberships, restaurant_required


class LoginPage(LoginView):
    template_name = 'auth/login.html'
    redirect_authenticated_user = False

    def get_context_data(self, **kwargs):
        return super().get_context_data(google_client_id=settings.GOOGLE_CLIENT_ID, **kwargs)


def home(request):
    return redirect('go' if request.user.is_authenticated else 'login')


@login_required
def go(request):
    """Send each user to the page for their role."""
    if request.user.is_superuser:
        return redirect('admin:index')
    first = memberships(request.user).first()
    return redirect(home_url(first) if first else 'restaurants')


def restaurants(request):
    return render(request, 'customer/restaurants.html', {
        'title': 'Restaurants', 'restaurants': Restaurant.objects.filter(is_active=True).order_by('name')})


def restaurant_home(request, slug):
    restaurant = get_object_or_404(Restaurant, slug=slug, is_active=True)
    return render(request, 'customer/restaurant.html', {
        'title': restaurant.name, 'restaurant': restaurant,
        'dishes': MenuItem.objects.filter(restaurant=restaurant, is_available=True)})


def dashboard(request, title, heading, rows):
    return render(request, 'staff/dashboard.html', {'title': title, 'heading': heading, 'rows': rows})


@restaurant_required(Role.OWNER)
def owner(request):
    rows = [f'{m.user.username} - {m.get_role_display()}'
            for m in request.restaurant.membership_set.select_related('user')]
    return dashboard(request, 'Owner', 'Your staff', rows)


@restaurant_required(Role.WAITER)
def waiter(request):
    rows = [f'Table {t.number} - {t.get_status_display()}'
            for t in DiningTable.objects.filter(restaurant=request.restaurant).order_by('number')]
    return dashboard(request, 'Waiter', 'Tables', rows)


@restaurant_required(Role.KITCHEN)
def kitchen(request):
    rows = [f'{d.name} - {d.station}' for d in MenuItem.objects.filter(restaurant=request.restaurant)]
    return dashboard(request, 'Kitchen', 'Dishes by station', rows)