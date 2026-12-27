from django.db import models

from .accounts import TenantModel


class Category(TenantModel):
    name = models.CharField(max_length=60)

    class Meta:
        verbose_name_plural = 'categories'
        constraints = [models.UniqueConstraint(fields=['restaurant', 'name'], name='unique_category')]

    def __str__(self):
        return f'{self.name} ({self.restaurant})'


class MenuItem(TenantModel):
    same_restaurant = ('category',)
    category = models.ForeignKey(Category, models.PROTECT)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=200, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    photo = models.ImageField(upload_to='dishes/', blank=True)
    station = models.CharField(max_length=40, default='Main Kitchen')
    is_vegetarian = models.BooleanField(default=False)
    is_popular = models.BooleanField(default=False)
    is_new = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.name} ({self.restaurant})'