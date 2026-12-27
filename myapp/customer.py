from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from .models import Category, DiningTable, MenuItem, Order, Restaurant
from .services.orders import (TableTaken, cart_lines, move_order, my_tables, place_order,
                              progress, table_problem, totals)
from .services.receipt import receipt_pdf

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
    pax = forms.IntegerField(min_value=1, max_value=20, initial=1, label='People')
    tables = forms.ModelMultipleChoiceField(DiningTable.objects.none(), required=False,
                                            widget=forms.CheckboxSelectMultiple)
    address = forms.CharField(max_length=200, required=False, label='Delivery address')
    note = forms.CharField(max_length=200, required=False, label='Note for the kitchen')

    def __init__(self, restaurant, user, data=None):
        super().__init__(data)
        self.mine = my_tables(restaurant, user)
        self.fields['tables'].queryset = DiningTable.objects.filter(restaurant=restaurant).order_by('number')

    def floor(self):
        """The tables, ready to be drawn on the checkout page."""
        chosen = {str(v) for v in self['tables'].value() or []}
        for t in self.fields['tables'].queryset:
            state = 'mine' if t.pk in self.mine else t.status.lower()
            yield {'table': t, 'state': state, 'free': state in ('available', 'mine'),
                   'checked': str(t.pk) in chosen,
                   'top': range((t.seats + 1) // 2), 'bottom': range(t.seats // 2)}

    def clean(self):
        data = super().clean()
        kind = data.get('order_type')
        if kind == 'DINE_IN':
            tables = data.get('tables')
            if not tables:
                self.add_error('tables', 'Choose your table.')
            else:
                problem = table_problem(tables, data.get('pax') or 1, self.mine)
                if problem:
                    self.add_error('tables', problem)
        else:
            data['tables'] = []
        if kind == 'DELIVERY' and not data.get('address'):
            self.add_error('address', 'Enter the delivery address.')
        if kind and kind != 'DELIVERY' and data.get('address'):
            # never throw away what the customer typed
            self.add_error('address', 'Choose Delivery to use an address, or clear this box.')
        return data


@login_required
def checkout(request, slug):
    restaurant = shop(slug)
    if not get_cart(request, restaurant):
        return redirect('restaurant', slug)
    form = CheckoutForm(restaurant, request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            order = place_order(restaurant, request.user, get_cart(request, restaurant), **form.cleaned_data)
        except TableTaken as error:
            form.add_error(None, str(error))
        except ValueError as error:
            messages.error(request, str(error))
            return redirect('restaurant', slug)
        else:
            save_cart(request, restaurant, {})
            request.session['download'] = order.pk  # download the receipt once
            return redirect('order_done', slug, order.number)
    return render(request, 'customer/checkout.html', {
        **cart_context(request, restaurant), 'title': 'Checkout', 'form': form})


def own_order(request, slug, number):
    return get_object_or_404(Order, restaurant=shop(slug), number=number, customer=request.user)


def visible_order(request, slug, number):
    """The logged-in owner of the order, or anyone holding its secret token."""
    order = get_object_or_404(Order, restaurant=shop(slug), number=number)
    owner = request.user.is_authenticated and order.customer_id == request.user.pk
    if not owner and request.GET.get('t') != str(order.tracking_token):
        raise Http404
    return order


@login_required
def order_done(request, slug, number):
    order = own_order(request, slug, number)
    download = request.session.get('download') == order.pk
    if download:
        del request.session['download']
    return render(request, 'customer/done.html', {
        'title': 'Order placed', 'restaurant': order.restaurant, 'order': order, 'download': download})


def receipt(request, slug, number):
    order = visible_order(request, slug, number)
    response = HttpResponse(receipt_pdf(order), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{slug}-RF{order.number}.pdf"'
    return response


def track(request, slug, number):
    order = visible_order(request, slug, number)
    return render(request, 'customer/track.html', {
        'title': f'Order RF{order.number}', 'restaurant': order.restaurant, 'order': order,
        'progress': progress(order), 'query': request.GET.urlencode(),
        'can_cancel': order.status == 'RECEIVED' and order.customer_id == request.user.pk})


@login_required
def track_search(request, slug):
    restaurant = shop(slug)
    typed = request.GET.get('number', '').strip().upper().removeprefix('#').removeprefix('RF')
    if typed:
        if typed.isdecimal() and len(typed) < 10 and Order.objects.filter(
                restaurant=restaurant, number=int(typed), customer=request.user).exists():
            return redirect('track', slug, int(typed))
        messages.error(request, 'No order of yours has that number.')
    return render(request, 'customer/track_search.html', {'title': 'Track order', 'restaurant': restaurant})


@login_required
def history(request, slug):
    restaurant = shop(slug)
    orders = (Order.objects.filter(restaurant=restaurant, customer=request.user)
              .prefetch_related('items').order_by('-created'))
    return render(request, 'customer/history.html', {
        'title': 'My orders', 'restaurant': restaurant, 'orders': orders})


@require_POST
@login_required
def cancel(request, slug, number):
    order = own_order(request, slug, number)
    try:
        move_order(order, 'CANCELLED', request.user)
        messages.success(request, 'Order cancelled.')
    except ValueError:
        messages.error(request, 'The restaurant has already accepted this order.')
    return redirect('track', slug, number)


def contact(request, slug):
    return render(request, 'customer/contact.html', {'title': 'Contact', 'restaurant': shop(slug)})