from django.db import migrations


def fill(apps, schema_editor):
    """Old dine-in and takeaway orders get the restaurant name as their address."""
    Order = apps.get_model('myapp', 'Order')
    for order in Order.objects.exclude(order_type='DELIVERY').filter(address='').select_related('restaurant'):
        order.address = order.restaurant.name
        order.save(update_fields=['address'])


class Migration(migrations.Migration):
    dependencies = [('myapp', '0002_orderstatuslog_reason')]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]