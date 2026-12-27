from django.core.exceptions import ValidationError
from django.db import models

from .accounts import TenantModel


class Ingredient(TenantModel):
    name = models.CharField(max_length=80)
    unit = models.CharField(max_length=10, default='kg')
    stock = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    low_limit = models.DecimalField(max_digits=10, decimal_places=3, default=0)

    def __str__(self):
        return f'{self.name} ({self.restaurant})'


class RecipeLine(models.Model):
    menu_item = models.ForeignKey('myapp.MenuItem', models.CASCADE, related_name='recipe')
    ingredient = models.ForeignKey(Ingredient, models.PROTECT)
    qty = models.DecimalField(max_digits=10, decimal_places=3)

    def clean(self):
        if self.menu_item_id and self.ingredient_id and self.menu_item.restaurant_id != self.ingredient.restaurant_id:
            raise ValidationError('Ingredient belongs to another restaurant.')


class StockMovement(TenantModel):
    same_restaurant = ('ingredient',)
    ingredient = models.ForeignKey(Ingredient, models.CASCADE)
    change = models.DecimalField(max_digits=10, decimal_places=3)
    reason = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)