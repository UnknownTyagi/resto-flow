import os
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image, ImageDraw

from myapp.models import (Category, DiningTable, Ingredient, Membership, MenuItem,
                          RecipeLine, Restaurant, Role)

# slug: (name, [(category, dish, price, vegetarian, ingredient)])
DATA = {
    'spice-route': ('Spice Route', [
        ('Main Course', 'Paneer Butter Masala', 260, True, 'Paneer'),
        ('Main Course', 'Chicken Biryani', 320, False, 'Chicken'),
        ('Beverages', 'Mango Lassi', 90, True, 'Curd')]),
    'cafe-verde': ('Cafe Verde', [
        ('Pizza', 'Margherita Pizza', 280, True, 'Mozzarella'),
        ('Burgers', 'Classic Chicken Burger', 220, False, 'Burger Bun'),
        ('Desserts', 'Chocolate Lava Cake', 160, True, 'Chocolate')]),
}


def placeholder(text):
    image = Image.new('RGB', (600, 450), '#2a2a2a')
    ImageDraw.Draw(image).text((300, 225), text, fill='white', anchor='mm', font_size=36)
    buffer = BytesIO()
    image.save(buffer, 'JPEG')
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = 'Create demo data for two restaurants (safe to run again).'

    def user(self, name, password):
        user, new = User.objects.get_or_create(username=name)
        if new:
            user.set_password(password)
            user.save()
        return user

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv('DEMO_PASSWORD')
        if not password or password == 'change-me':
            raise CommandError('Set your own DEMO_PASSWORD in .env first.')
        self.user('customer01', password)
        for index, (slug, (name, dishes)) in enumerate(DATA.items(), 1):
            shop, _ = Restaurant.objects.get_or_create(slug=slug, defaults={'name': name})
            for prefix, role in (('owner', Role.OWNER), ('waiter', Role.WAITER), ('chef', Role.KITCHEN)):
                Membership.objects.get_or_create(
                    user=self.user(f'{prefix}0{index}', password), restaurant=shop,
                    defaults={'role': role})
            for number, seats in enumerate((2, 2, 4, 4, 4, 4, 6, 8), 1):
                DiningTable.objects.get_or_create(restaurant=shop, number=number, defaults={'seats': seats})
            for category_name, dish, price, veg, stock_name in dishes:
                category, _ = Category.objects.get_or_create(restaurant=shop, name=category_name)
                item, _ = MenuItem.objects.get_or_create(
                    restaurant=shop, name=dish,
                    defaults={'category': category, 'price': price, 'is_vegetarian': veg})
                if not item.photo or not item.photo.storage.exists(item.photo.name):
                    item.photo.save(f'{slug}-{item.pk}.jpg', placeholder(dish))
                stock, _ = Ingredient.objects.get_or_create(
                    restaurant=shop, name=stock_name, defaults={'stock': 20, 'low_limit': 3})
                RecipeLine.objects.get_or_create(menu_item=item, ingredient=stock, defaults={'qty': '0.2'})
        self.stdout.write(self.style.SUCCESS('Demo data ready.'))