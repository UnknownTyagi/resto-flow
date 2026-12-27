from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, MenuItem, Order, Restaurant


class OrderingTests(TestCase):
    def setUp(self):
        self.dish = {}
        for slug in ('one', 'two'):
            shop = Restaurant.objects.create(name=slug, slug=slug)
            category = Category.objects.create(restaurant=shop, name='Food')
            self.dish[slug] = MenuItem.objects.create(restaurant=shop, category=category, name='Tea', price='20.50')
        self.user = User.objects.create_user('c')

    def add(self, slug, dish):
        return self.client.post(reverse('cart_change', args=[slug]), {'dish': dish.pk})

    def order(self, **data):
        return self.client.post(reverse('checkout', args=['one']),
                                {'order_type': 'TAKEAWAY', 'pax': 1, **data})

    def test_order_has_server_side_totals(self):
        self.add('one', self.dish['one'])
        self.add('one', self.dish['one'])
        self.client.force_login(self.user)
        self.assertRedirects(self.order(total='1'), reverse('order_done', args=['one', 201]))
        self.assertEqual(Order.objects.get().total, Decimal('45.10'))

    def test_restaurants_stay_separate(self):
        self.assertEqual(self.add('one', self.dish['two']).status_code, 404)
        self.add('two', self.dish['two'])
        self.assertEqual(self.client.get(reverse('restaurant', args=['one'])).context['count'], 0)

    def test_rules(self):
        self.add('one', self.dish['one'])
        url = reverse('checkout', args=['one'])
        self.assertRedirects(self.client.get(url), f'{reverse("login")}?next={url}')
        self.client.force_login(self.user)
        self.add('one', self.dish['one'])
        self.order(order_type='DELIVERY')  # no address
        MenuItem.objects.update(is_available=False)
        self.order()  # sold out
        self.assertFalse(Order.objects.exists())