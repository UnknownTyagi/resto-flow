from django.db import models


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'CASH'
        CARD = 'CARD'
        UPI = 'UPI'
        ONLINE = 'ONLINE'

    class Status(models.TextChoices):
        PENDING = 'PENDING'
        SUCCESS = 'SUCCESS'
        FAILED = 'FAILED'

    order = models.ForeignKey('myapp.Order', models.PROTECT, related_name='payments')
    method = models.CharField(max_length=10, choices=Method)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    reference = models.CharField(max_length=60, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=['order'], condition=models.Q(status='SUCCESS'), name='one_successful_payment')]


class Receipt(models.Model):
    payment = models.OneToOneField(Payment, models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)