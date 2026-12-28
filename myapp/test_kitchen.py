from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Membership, MenuItem, Order, OrderItem, Restaurant


class KitchenTests(TestCase):
    def setUp(self):
        self.dish = {}
        for number, slug in enumerate(('one', 'two'), 1):
            shop = Restaurant.objects.create(name=slug, slug=slug)
            category = Category.objects.create(restaurant=shop, name='Food')
            self.dish[slug] = MenuItem.objects.create(
                restaurant=shop, category=category, name=f'Dish {slug}', price='10', station='Grill')
            order = Order.objects.create(restaurant=shop, number=200 + number, order_type='TAKEAWAY')
            OrderItem.objects.create(order=order, menu_item=self.dish[slug], name_snapshot=f'Dish {slug}', qty=1)
        for name in ('chef_a', 'chef_b'):
            Membership.objects.create(user=User.objects.create_user(name), role='KITCHEN',
                                      restaurant=Restaurant.objects.get(slug='one'))
        self.client.force_login(User.objects.get(username='chef_a'))

    def move(self, status, **data):
        return self.client.post(reverse('change_status', args=['one', 201]), {'status': status, **data})

    def test_board_shows_only_this_restaurant(self):
        data = self.client.get(reverse('kitchen_data', args=['one'])).json()
        self.assertEqual(data['new'], [201])
        self.assertIn('Dish one', data['html'])
        self.assertNotIn('Dish two', data['html'])
        for name in ('kitchen', 'kitchen_data'):
            self.assertEqual(self.client.get(reverse(name, args=['two'])).status_code, 403)

    def test_station_filter(self):
        url = reverse('kitchen_data', args=['one'])
        self.assertEqual(self.client.get(url, {'station': 'Bar'}).json()['new'], [])
        self.assertEqual(self.client.get(url, {'station': 'Grill'}).json()['new'], [201])

    def test_accept_to_served_and_order_leaves_board(self):
        for status in ('ACCEPTED', 'PREPARING', 'READY', 'SERVED'):
            self.assertEqual(self.move(status).status_code, 200)
        self.assertNotIn('RF201', self.client.get(reverse('kitchen_data', args=['one'])).json()['html'])

    def test_reject_keeps_reason(self):
        self.move('REJECTED', reason='No gas')
        self.assertEqual(Order.objects.get(number=201).logs.get().reason, 'No gas')

    def test_least_busy_chef_is_assigned(self):
        busy = User.objects.get(username='chef_a')
        Order.objects.create(restaurant=Restaurant.objects.get(slug='one'), number=300, status='PREPARING', chef=busy)
        self.move('ACCEPTED')
        self.assertEqual(Order.objects.get(number=201).chef.username, 'chef_b')

    def test_sold_out_only_own_dishes(self):
        self.client.post(reverse('sold_out', args=['one', self.dish['one'].pk]))
        self.assertFalse(MenuItem.objects.get(pk=self.dish['one'].pk).is_available)
        other = self.client.post(reverse('sold_out', args=['one', self.dish['two'].pk]))
        self.assertEqual(other.status_code, 404)
        self.assertEqual(self.client.get(reverse('sold_out', args=['one', self.dish['one'].pk])).status_code, 405)