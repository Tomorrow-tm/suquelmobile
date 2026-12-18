from django.db import migrations, models


def mark_existing_shipments_as_home_delivery(apps, schema_editor):
    Order = apps.get_model('showroom', 'Order')
    Order.objects.filter(shipment__isnull=False).update(home_delivery_requested=True)


class Migration(migrations.Migration):

    dependencies = [
        ('showroom', '0007_alter_article_options_alter_compatibility_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='home_delivery_requested',
            field=models.BooleanField(default=False, verbose_name='Consegna a domicilio richiesta'),
        ),
        migrations.AddField(
            model_name='order',
            name='pickup_date',
            field=models.DateField(
                blank=True,
                null=True,
                verbose_name='Data di ritiro in negozio',
            ),
        ),
        migrations.RunPython(mark_existing_shipments_as_home_delivery, migrations.RunPython.noop),
    ]
