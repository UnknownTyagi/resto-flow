from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from .models import Category, DiningTable, MenuItem, Order, Restaurant
from .services.orders import cart_lines, place_order, totals

FILTERS = {'': ('All', {}), 'popular': ('Popular', {'is_popular': True}),
           'new': ('New', {'is_new': True}), 'veg': ('Vegetarian', {'is_vegetarian': True})}


def shop(slug):
    return get_object_or_404(Restaurant, slug=slug, is_active=True)


def get_cart(request, restaurant):
    """One cart per restaurant, kept in the session: {dish_id: qty}."""
    return request.session.get('carts', {}).get(str(restaurant.pk), {})


def save_cart(request, restaurant, cart):
    carts = request.session.get('carts', {})
    carts[str(restaurant.pk)] = cart
    request.session['carts'] = carts


def cart_context(request, restaurant):
    lines = cart_lines(restaurant, get_cart(request, restaurant))
    subtotal, tax, total = totals(restaurant, lines)
    return {'restaurant': restaurant, 'lines': [(d, q, d.price * q) for d, q in lines],
            'count': sum(q for _, q in lines), 'subtotal': subtotal, 'tax': tax, 'total': total}


def menu(request, slug):
    restaurant = shop(slug)
    q = request.GET.get('q', '').strip()
    f = request.GET.get('f', '')
    f = f if f in FILTERS else ''
    category = request.GET.get('category', '')
    category = category if category.isdigit() else ''
    dishes = MenuItem.objects.filter(restaurant=restaurant, **FILTERS[f][1]).order_by('name')
    if q:
        dishes = dishes.filter(name__icontains=q)
    if category:
        dishes = dishes.filter(category_id=category)

    def link(**change):
        return '?' + urlencode({'q': q, 'f': f, 'category': category, **change})

    cats = [('All items', link(category=''), not category)]
    cats += [(c.name, link(category=c.pk), str(c.pk) == category)
             for c in Category.objects.filter(restaurant=restaurant).order_by('name')]
    return render(request, 'customer/restaurant.html', {
        **cart_context(request, restaurant), 'title': restaurant.name, 'dishes': dishes, 'q': q,
        'f': f, 'category': category, 'categories': cats, 'query': request.GET.urlencode(),
        'filters': [(label, link(f=key), key == f) for key, (label, _) in FILTERS.items()]})


@require_POST
def cart_change(request, slug):
    restaurant = shop(slug)
    dish = get_object_or_404(MenuItem, pk=request.POST.get('dish') or 0, restaurant=restaurant)
    cart = get_cart(request, restaurant)
    key = str(dish.pk)
    qty = cart.get(key, 0) + (-1 if request.POST.get('step') == '-1' else 1)
    if qty <= 0 or not dish.is_available:
        cart.pop(key, None)
    else:
        cart[key] = min(qty, 20)
    save_cart(request, restaurant, cart)
    return redirect(reverse('restaurant', args=[slug]) + '?' + request.POST.get('query', ''))


class CheckoutForm(forms.Form):
    order_type = forms.ChoiceField(choices=[
        ('DINE_IN', 'Dine in'), ('TAKEAWAY', 'Takeaway'), ('DELIVERY', 'Delivery')])
    table = forms.ModelChoiceField(DiningTable.objects.none(), required=False, help_text='For dine in')
    pax = forms.IntegerField(min_value=1, max_value=20, initial=1, label='People')
    address = forms.CharField(max_length=200, required=False, help_text='For delivery')
    note = forms.CharField(max_length=200, required=False, label='Note for the kitchen')

    def __init__(self, restaurant, *args):
        super().__init__(*args)
        field = self.fields['table']
        field.queryset = DiningTable.objects.filter(restaurant=restaurant).order_by('number')
        field.label_from_instance = lambda t: f'Table {t.number}'

    def clean(self):
        data = super().clean()
        kind = data.get('order_type')
        if kind == 'DINE_IN' and not data.get('table'):
            self.add_error('table', 'Choose your table.')
        if kind == 'DELIVERY' and not data.get('address'):
            self.add_error('address', 'Enter the delivery address.')
        if kind != 'DINE_IN':
            data['table'] = None
        if kind != 'DELIVERY':
            data['address'] = ''
        return data


@login_required
def checkout(request, slug):
    restaurant = shop(slug)
    if not get_cart(request, restaurant):
        return redirect('restaurant', slug)
    form = CheckoutForm(restaurant, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            order = place_order(restaurant, request.user, get_cart(request, restaurant), **form.cleaned_data)
        except ValueError as error:
            messages.error(request, str(error))
            return redirect('restaurant', slug)
        save_cart(request, restaurant, {})
        return redirect('order_done', slug, order.number)
    return render(request, 'customer/checkout.html', {
        **cart_context(request, restaurant), 'title': 'Checkout', 'form': form})


@login_required
def order_done(request, slug, number):
    order = get_object_or_404(Order, restaurant=shop(slug), number=number, customer=request.user)
    return render(request, 'customer/done.html', {'title': 'Order placed', 'order': order})


def contact(request, slug):
    return render(request, 'customer/contact.html', {'title': 'Contact', 'restaurant': shop(slug)})