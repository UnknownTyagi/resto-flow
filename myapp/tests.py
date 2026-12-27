from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse


class FoundationTests(TestCase):
    def test_site_opens_on_login_page(self):
        response = self.client.get('/', follow=True)
        self.assertRedirects(response, reverse('login'))
        self.assertContains(response, 'css/theme.css')

    def test_static_files_exist(self):
        for path in ('css/theme.css', 'css/app.css', 'css/login.css', 'video/login.mp4'):
            self.assertIsNotNone(finders.find(path), path)

    def test_login_with_username_or_email(self):
        User.objects.create_user('chef9', 'chef9@gmail.com', 'pass-for-test-1')
        for name in ('chef9', 'Chef9@gmail.com'):
            response = self.client.post(reverse('login'), {'username': name, 'password': 'pass-for-test-1'})
            self.assertRedirects(response, reverse('go'), fetch_redirect_response=False)
            self.client.logout()

    def test_one_login_page_for_admin(self):
        response = self.client.get('/admin/', follow=True)
        self.assertTemplateUsed(response, 'auth/login.html')
        User.objects.create_superuser('boss', 'boss@x.com', 'pass-for-test-1')
        response = self.client.post(reverse('login'), {'username': 'boss', 'password': 'pass-for-test-1'}, follow=True)
        self.assertEqual(response.request['PATH_INFO'], '/admin/')