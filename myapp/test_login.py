from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Membership, Restaurant, Role, StaffInvite

APP = {'google': {'APPS': [{'client_id': 'test-id', 'secret': 'x'}], 'SCOPE': ['profile', 'email']}}


@override_settings(SOCIALACCOUNT_PROVIDERS=APP, GOOGLE_CLIENT_ID='test-id')
class GoogleLoginTests(TestCase):
    def google_login(self, email, verified=True):
        claims = {'sub': email, 'email': email, 'email_verified': verified}
        self.client.cookies['g_csrf_token'] = 'abc'
        with patch('allauth.socialaccount.internal.jwtkit.verify_and_decode', return_value=claims):
            return self.client.post(reverse('google_login_by_token'),
                                    {'credential': 'token', 'g_csrf_token': 'abc'})

    def test_invited_gmail_gets_its_role(self):
        shop = Restaurant.objects.create(name='One', slug='one')
        StaffInvite.objects.create(restaurant=shop, email='Chef@gmail.com', role=Role.KITCHEN)
        self.google_login('chef@gmail.com')
        self.assertEqual(Membership.objects.get().role, Role.KITCHEN)

    def test_unknown_gmail_is_a_customer(self):
        self.google_login('new@gmail.com')
        self.assertEqual(User.objects.get().email, 'new@gmail.com')
        self.assertFalse(Membership.objects.exists())

    def test_unverified_email_is_refused(self):
        self.google_login('bad@gmail.com', verified=False)
        self.assertFalse(User.objects.exists())

    def test_login_page_has_video_and_button(self):
        response = self.client.get(reverse('login'))
        self.assertContains(response, 'video/login.mp4')
        self.assertContains(response, 'Continue with Google')