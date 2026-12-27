import os
import tempfile
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings

from .models import Category, MenuItem, Restaurant


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
@patch.dict(os.environ, {'DEMO_PASSWORD': 'only-for-tests-123'})
class DataTests(TestCase):
    def test_seed_twice_makes_no_duplicates(self):
        call_command('seed_demo', verbosity=0)
        call_command('seed_demo', verbosity=0)
        self.assertEqual(Restaurant.objects.count(), 2)
        self.assertEqual(MenuItem.objects.count(), 6)

    def test_cannot_use_other_restaurants_category(self):
        call_command('seed_demo', verbosity=0)
        first, second = Restaurant.objects.order_by('pk')
        item = MenuItem(restaurant=first, name='X', price=1,
                        category=Category.objects.filter(restaurant=second).first())
        with self.assertRaises(ValidationError):
            item.full_clean()