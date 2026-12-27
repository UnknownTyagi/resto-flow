from django.db import models

from .accounts import TenantModel


class DiningTable(TenantModel):
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE'
        OCCUPIED = 'OCCUPIED'
        RESERVED = 'RESERVED'

    number = models.PositiveIntegerField()
    seats = models.PositiveIntegerField(default=4)
    status = models.CharField(max_length=10, choices=Status, default=Status.AVAILABLE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['restaurant', 'number'], name='unique_table')]

    def __str__(self):
        return f'T{self.number} ({self.restaurant})'


class Reservation(TenantModel):
    same_restaurant = ('table',)
    table = models.ForeignKey(DiningTable, models.CASCADE)
    name = models.CharField(max_length=80)
    phone = models.CharField(max_length=20, blank=True)
    pax = models.PositiveIntegerField(default=2)
    time = models.DateTimeField()