from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

User = settings.AUTH_USER_MODEL


class Role(models.TextChoices):
    OWNER = 'OWNER', 'Owner'
    WAITER = 'WAITER', 'Waiter'
    KITCHEN = 'KITCHEN', 'Kitchen'


class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    logo = models.ImageField(upload_to='logos/', blank=True)
    address = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    currency = models.CharField(max_length=3, default='INR')
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=10)
    timezone = models.CharField(max_length=40, default='Asia/Kolkata')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class TenantModel(models.Model):
    """A record that belongs to one restaurant."""
    restaurant = models.ForeignKey(Restaurant, models.CASCADE)
    same_restaurant = ()  # related fields that must match

    class Meta:
        abstract = True

    def clean(self):
        for name in self.same_restaurant:
            if getattr(self, f'{name}_id') and getattr(self, name).restaurant_id != self.restaurant_id:
                raise ValidationError({name: 'Belongs to another restaurant.'})


class Membership(TenantModel):
    user = models.ForeignKey(User, models.CASCADE, related_name='memberships')
    role = models.CharField(max_length=10, choices=Role)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'restaurant'], name='one_role_each')]

    def __str__(self):
        return f'{self.user} - {self.role} at {self.restaurant}'


class StaffInvite(TenantModel):
    email = models.EmailField()
    role = models.CharField(max_length=10, choices=Role)
    accepted = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['email', 'restaurant'], name='one_invite_each')]


class Profile(models.Model):
    user = models.OneToOneField(User, models.CASCADE)
    phone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to='profiles/', blank=True)