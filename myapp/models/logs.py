from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .accounts import TenantModel

User = settings.AUTH_USER_MODEL


class AuditLog(TenantModel):
    user = models.ForeignKey(User, models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=60)
    target = models.CharField(max_length=100)
    time = models.DateTimeField(auto_now_add=True)


class Notification(TenantModel):
    user = models.ForeignKey(User, models.CASCADE)
    message = models.CharField(max_length=200)
    is_read = models.BooleanField(default=False)
    time = models.DateTimeField(auto_now_add=True)


def stars():
    return models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])


class Rating(models.Model):
    order = models.OneToOneField('myapp.Order', models.CASCADE)
    food = stars()
    waiter = stars()
    chef = stars()
    text = models.CharField(max_length=300, blank=True)