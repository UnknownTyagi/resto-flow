from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, DiningTable, Membership, MenuItem, Order, Restaurant
from .services.orders import move_order


class TrackingTests(TestCase):
    def setUp(self):
        for slug in ('one', 'two'):
            shop = Restaurant.objects.create(name=slug, slug=slug)
            category = Category.objects.create(restaurant=shop, name='Food')
            MenuItem.objects.create(restaurant=shop, category=category, name='Tea <b>', price='20')
            DiningTable.objects.create(restaurant=shop, number=1, seats=4)
        self.table = DiningTable.objects.get(restaurant__slug='one')
        self.user = User.objects.create_user('c')
        for name, slug, role in (('w', 'one', 'WAITER'), ('k', 'one', 'KITCHEN'), ('k2', 'two', 'KITCHEN')):
            Membership.objects.create(user=User.objects.create_user(name), role=role,
                                      restaurant=Restaurant.objects.get(slug=slug))

    def place(self, user=None, **data):
        self.client.force_login(user or self.user)
        dish = MenuItem.objects.get(restaurant__slug='one')
        self.client.post(reverse('cart_change', args=['one']), {'dish': dish.pk})
        data = {'order_type': 'DINE_IN', 'pax': 2, 'tables': [self.table.pk], **data}
        return self.client.post(reverse('checkout', args=['one']), data)

    def status(self, user, value, **data):
        self.client.force_login(User.objects.get(username=user))
        return self.client.post(reverse('change_status', args=['one', 201]), {'status': value, **data}).status_code

    def test_address_is_saved_or_refused_never_dropped(self):
        self.place(address='12 MG Road')  # dine in with an address
        self.assertFalse(Order.objects.exists())
        self.place(order_type='DELIVERY', address='12 MG Road')
        self.assertEqual(Order.objects.get().address, '12 MG Road')

    def test_taken_or_small_table_is_refused(self):
        self.place(pax=5)
        self.assertFalse(Order.objects.exists())
        self.place()
        self.place(user=User.objects.create_user('other'))
        self.assertEqual(Order.objects.count(), 1)
        self.place()  # the same customer may add to their own table
        self.assertEqual(Order.objects.count(), 2)

    def test_other_restaurant_table_is_refused(self):
        self.place(tables=[DiningTable.objects.get(restaurant__slug='two').pk])
        self.assertFalse(Order.objects.exists())

    def test_only_allowed_moves_by_allowed_roles(self):
        self.place()
        self.assertEqual(self.status('k', 'READY'), 400)  # jump
        self.assertEqual(self.status('w', 'PREPARING'), 403)  # wrong role
        self.assertEqual(self.status('k2', 'ACCEPTED'), 403)  # other restaurant
        self.assertEqual(self.status('k', 'REJECTED'), 400)  # no reason
        for user, value in (('w', 'ACCEPTED'), ('k', 'PREPARING'), ('k', 'READY'), ('w', 'SERVED')):
            self.assertEqual(self.status(user, value), 200)
        self.assertEqual(Order.objects.get().logs.count(), 5)

    def test_paid_and_served_closes_and_frees_table(self):
        self.place()
        Order.objects.update(payment_status='PAID')
        order = Order.objects.get()
        for value in ('ACCEPTED', 'PREPARING', 'READY', 'SERVED'):
            order = move_order(order, value, self.user)
        self.table.refresh_from_db()
        self.assertEqual((order.status, self.table.status), ('CLOSED', 'AVAILABLE'))

    def test_cancel_only_before_acceptance(self):
        self.place()
        self.client.post(reverse('cancel', args=['one', 201]))
        self.table.refresh_from_db()
        self.assertEqual((Order.objects.get().status, self.table.status), ('CANCELLED', 'AVAILABLE'))
        self.place()
        move_order(Order.objects.get(number=202), 'ACCEPTED', self.user)
        self.client.post(reverse('cancel', args=['one', 202]))
        self.assertEqual(Order.objects.get(number=202).status, 'ACCEPTED')

    def test_tracking_and_receipt_are_private(self):
        self.place()
        token = Order.objects.get().tracking_token
        for name in ('track', 'order_status', 'receipt'):
            url = reverse(name, args=['one', 201])
            self.client.force_login(self.user)
            self.assertEqual(self.client.get(url).status_code, 200)
            self.client.force_login(User.objects.get_or_create(username='x')[0])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.client.logout()
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.get(f'{url}?t={token}').status_code, 200)
            self.assertEqual(self.client.get(reverse(name, args=['two', 201]) + f'?t={token}').status_code, 404)

    def test_receipt_downloads_once_and_history_shows_order(self):
        done = self.place().url
        self.assertContains(self.client.get(done), 'data-auto')
        self.assertNotContains(self.client.get(done), 'data-auto')
        pdf = self.client.get(reverse('receipt', args=['one', 201]))
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        self.assertIn('attachment', pdf['Content-Disposition'])
        self.assertContains(self.client.get(reverse('history', args=['one'])), 'RF201')

    def test_admin_order_pages(self):
        self.place(order_type='DELIVERY', address='12 MG Road')
        self.client.force_login(User.objects.create_superuser('boss', 'b@x.com', 'pw'))
        listing = reverse('admin:myapp_order_changelist')
        self.assertContains(self.client.get(listing), '12 MG Road')
        pk = Order.objects.get().pk
        self.assertContains(self.client.get(reverse('admin:myapp_order_change', args=[pk])), '12 MG Road')
        self.client.post(listing, {'action': 'next_step', '_selected_action': [pk]})
        self.assertEqual(Order.objects.get().status, 'ACCEPTED')
        self.assertEqual(self.client.get(reverse('admin:myapp_diningtable_changelist')).status_code, 200)

    def test_non_delivery_address_is_restaurant_name(self):
        self.place()
        self.place(order_type='TAKEAWAY')
        self.assertEqual(list(Order.objects.values_list('address', flat=True)), ['one', 'one'])

    def test_big_group_takes_several_tables(self):
        shop = self.table.restaurant
        second = DiningTable.objects.create(restaurant=shop, number=2, seats=4)
        third = DiningTable.objects.create(restaurant=shop, number=3, seats=4)
        both = [self.table.pk, second.pk]
        self.place(pax=7)  # one table is not enough
        self.place(pax=7, tables=both + [third.pk])  # one table too many
        self.assertFalse(Order.objects.exists())
        self.place(pax=7, tables=both)
        self.assertEqual(Order.objects.get().table_numbers(), '1, 2')
        self.assertEqual(DiningTable.objects.filter(restaurant=shop, status='OCCUPIED').count(), 2)
        self.client.post(reverse('cancel', args=['one', 201]))
        self.assertFalse(DiningTable.objects.filter(status='OCCUPIED').exists())