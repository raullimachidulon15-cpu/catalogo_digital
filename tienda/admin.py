
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import Sum
from django.utils.html import format_html
from django.urls import reverse
from .models import ( Categoria, Producto, Cliente, Pedido, DetallePedido)

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'activa', 'fecha_creacion', 'enlace_eliminar',)
    search_fields = ('nombre',)
    list_filter = ('activa',)
    list_per_page = 10
    @admin.display(description='Acciones')

    def enlace_eliminar(self, obj):
        url = reverse('admin:tienda_categoria_delete', args=[obj.pk])
        return format_html('<a class="button" href="{}">Eliminar</a>', url)

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ( 'id', 'nombre', 'categoria', 'precio', 'stock', 'disponible', 'enlace_eliminar',)
    search_fields = ('nombre', 'descripcion',)
    list_filter = ('categoria', 'disponible',)
    list_editable = ('precio', 'stock', 'disponible',)
    list_per_page = 10

    @admin.display(description='Acciones')
    def enlace_eliminar(self, obj):
        url = reverse('admin:tienda_producto_delete', args=[obj.pk])
        return format_html('<a class="button" href="{}">Eliminar</a>', url)

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ( 'nombre', 'telefono', 'direccion', 'fecha_registro')
    search_fields = ('nombre', 'telefono')

class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ('producto', 'producto_nombre', 'cantidad', 'precio_unitario', 'subtotal')
 
@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'cliente', 'fecha', 'total', 'estado', 'stock_descontado',)
    list_filter = ('estado', 'fecha')
    search_fields = ('codigo', 'cliente__nombre', 'cliente__telefono')
    readonly_fields = ('codigo', 'cliente', 'fecha', 'total', 'stock_descontado',)
    inlines = [DetallePedidoInline]

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        estados_que_descontan = ['confirmado', 'preparando', 'en_camino', 'entregado',]
        if change:
            pedido_anterior = Pedido.objects.get(pk=obj.pk)
            # Descontar inventario al confirmar el pedido
            if ( obj.estado in estados_que_descontan and not pedido_anterior.stock_descontado):
                detalles = (obj.detalles.values('producto_id').annotate(cantidad_total=Sum('cantidad')))
                productos = []
                # Primero comprobar que existe suficiente stock
                for detalle in detalles:
                    producto = Producto.objects.select_for_update().get(pk=detalle['producto_id'])
                    cantidad = detalle['cantidad_total']
                    if producto.stock < cantidad:
                        self.message_user(request, f"No hay suficiente stock de {producto.nombre}. " f"Stock disponible: {producto.stock}. " f"Cantidad solicitada: {cantidad}.", level=messages.ERROR)
                        obj.estado = pedido_anterior.estado
                        obj.stock_descontado = pedido_anterior.stock_descontado
                        super().save_model( request, obj, form, change)
                        return
                    productos.append((producto, cantidad))
                # Si todos tienen stock, realizar los descuentos
                for producto, cantidad in productos:
                    producto.stock -= cantidad
                    producto.save(update_fields=['stock'])
                obj.stock_descontado = True
                self.message_user(request, "Stock descontado correctamente.", level=messages.SUCCESS)
            # Devolver inventario cuando se cancela el pedido
            elif (obj.estado == 'cancelado' and pedido_anterior.stock_descontado):
                detalles = (obj.detalles.values('producto_id').annotate(cantidad_total=Sum('cantidad')))
                for detalle in detalles:
                    producto = Producto.objects.select_for_update().get(pk=detalle['producto_id'])
                    producto.stock += detalle['cantidad_total']
                    producto.save(update_fields=['stock'])
                obj.stock_descontado = False
                self.message_user(request, "Pedido cancelado. El stock fue devuelto correctamente.", level=messages.SUCCESS)
        super().save_model(request, obj, form, change)