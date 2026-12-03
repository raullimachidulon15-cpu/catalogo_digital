import django.db.models.deletion
from django.db import migrations, models


def guardar_nombres_de_productos(apps, schema_editor):
    DetallePedido = apps.get_model('tienda', 'DetallePedido')
    for detalle in DetallePedido.objects.select_related('producto').iterator():
        detalle.producto_nombre = detalle.producto.nombre
        detalle.save(update_fields=['producto_nombre'])


class Migration(migrations.Migration):

    dependencies = [
        ('tienda', '0006_producto_categoria_cascade'),
    ]

    operations = [
        migrations.AddField(
            model_name='detallepedido',
            name='producto_nombre',
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.RunPython(
            guardar_nombres_de_productos,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name='detallepedido',
            name='producto',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='detalles_pedido',
                to='tienda.producto',
            ),
        ),
    ]
