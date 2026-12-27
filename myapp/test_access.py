from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Membership, Restaurant, Role

PAGES = {Role.OWNER: 'owner', Role.WAITER: 'waiter', Role.KITCHEN: 'kitchen'}


class AccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.shops = [Restaurant.objects.create(name=s, slug=s) for s in ('one', 'two')]
        cls.staff = {}
        for shop in cls.shops:
            for role in PAGES:
                user = User.objects.create_user(f'{shop.slug}-{role}')
                Membership.objects.create(user=user, restaurant=shop, role=role)
                cls.staff[shop.slug, role] = user

    def test_each_role_opens_only_its_own_page(self):
        for (slug, role), user in self.staff.items():
            self.client.force_login(user)
            for shop in self.shops:
                for page_role, name in PAGES.items():
                    expected = 200 if (shop.slug, page_role) == (slug, role) else 403
                    response = self.client.get(reverse(name, args=[shop.slug]))
                    self.assertEqual(response.status_code, expected, f'{user} -> {shop} {name}')
            self.assertRedirects(self.client.get(reverse('go')), reverse(PAGES[role], args=[slug]))

    def test_visitor_and_customer(self):
        url = reverse('owner', args=['one'])
        self.assertRedirects(self.client.get(url), f'{reverse("login")}?next={url}')
        self.client.force_login(User.objects.create_user('customer'))
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertRedirects(self.client.get(reverse('go')), reverse('restaurants'))

    def test_only_superuser_opens_admin(self):
        self.client.force_login(User.objects.create_user('helper', is_staff=True))
        self.assertEqual(self.client.get('/admin/').status_code, 302)
        self.client.force_login(User.objects.create_superuser('boss'))
        self.assertEqual(self.client.get('/admin/').status_code, 200)