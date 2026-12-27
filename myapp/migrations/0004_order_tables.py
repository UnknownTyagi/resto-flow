from django.db import migrations, models


def copy_tables(apps, schema_editor):
    """Keep the table of every old order before the old column is removed."""
    for order in apps.get_model('myapp', 'Order').objects.filter(table__isnull=False):
        order.tables.add(order.table_id)


class Migration(migrations.Migration):
    dependencies = [('myapp', '0003_fill_order_address')]

    operations = [
        migrations.AddField(
            model_name='order',
            name='tables',
            field=models.ManyToManyField(blank=True, related_name='orders', to='myapp.diningtable'),
        ),
        migrations.RunPython(copy_tables, migrations.RunPython.noop),
        migrations.RemoveField(model_name='order', name='table'),
    ]