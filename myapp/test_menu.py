from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Membership, MenuItem, Restaurant, Role


class MenuTests(TestCase):
    def setUp(self):
        self.one, self.two = (Restaurant.objects.create(name=s, slug=s) for s in ('one', 'two'))
        self.mine = Category.objects.create(restaurant=self.one, name='Food')
        self.theirs = Category.objects.create(restaurant=self.two, name='Food')
        self.other = MenuItem.objects.create(restaurant=self.two, category=self.theirs, name='Secret', price=5)
        owner = User.objects.create_user('o1')
        Membership.objects.create(user=owner, restaurant=self.one, role=Role.OWNER)
        self.client.force_login(owner)

    def add(self, category, name='Tea'):
        return self.client.post(reverse('dish_add', args=['one']), {
            'category': category.pk, 'name': name, 'price': '20', 'station': 'Main', 'is_available': 'on'})

    def test_add_dish_only_with_own_category(self):
        self.add(self.theirs)
        self.assertFalse(MenuItem.objects.filter(restaurant=self.one).exists())
        self.assertRedirects(self.add(self.mine), reverse('menu', args=['one']))

    def test_other_restaurants_data_is_unreachable(self):
        self.assertNotContains(self.client.get(reverse('menu', args=['one'])), 'Secret')
        self.assertEqual(self.client.get(reverse('menu', args=['two'])).status_code, 403)
        for name in ('dish_edit', 'dish_delete', 'dish_toggle'):
            response = self.client.post(reverse(name, args=['one', self.other.pk]))
            self.assertEqual(response.status_code, 404, name)

    def test_duplicate_category_and_delete_with_dishes(self):
        self.client.post(reverse('category_add', args=['one']), {'name': 'food'})
        self.add(self.mine)
        self.client.post(reverse('category_delete', args=['one', self.mine.pk]))
        self.assertEqual(Category.objects.filter(restaurant=self.one).count(), 1)

    def test_twelve_per_page(self):
        for n in range(13):
            self.add(self.mine, f'Dish {n}')
        self.assertEqual(len(self.client.get(reverse('menu', args=['one'])).context['page']), 12)