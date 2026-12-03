
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q, Sum,Count
from django.db.models.functions import TruncMonth
from django.contrib import messages
from django.db import transaction
from django.urls import reverse
from .forms import ClienteForm
from .models import (Categoria,  Producto, Pedido, Cliente, DetallePedido)
from .carrito.carrito import Carrito
from urllib.parse import quote
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
NUMERO_WHATSAPP_ADMIN = "59176558456"
def inicio(request):
    categorias = Categoria.objects.filter(activa=True)
    productos = Producto.objects.filter(disponible=True, stock__gt=0, categoria__activa=True).select_related('categoria')
    # Obtener el texto de búsqueda
    busqueda = request.GET.get('buscar', '').strip()
    if busqueda:
        productos = productos.filter(Q(nombre__icontains=busqueda) | Q(descripcion__icontains=busqueda))
    # Obtener la categoría seleccionada
    categoria_id = request.GET.get('categoria', '')
    if categoria_id.isdigit():
        productos = productos.filter(categoria_id=int(categoria_id))
    contexto = {
        'categorias': categorias,
        'productos': productos,
        'busqueda': busqueda,
        'categoria_seleccionada': categoria_id,
    }
    return render(request, 'tienda/inicio.html', contexto)

def agregar_carrito(request, producto_id):
    if request.method == 'POST':
        producto = get_object_or_404(Producto, id=producto_id, disponible=True)
        try:
            cantidad = int(request.POST.get('cantidad', 1))
        except (ValueError, TypeError):
            cantidad = 1
        if cantidad < 1:
            messages.error(request,'La cantidad debe ser mayor que cero.')
        elif cantidad > producto.stock:
            messages.error(request, 'No hay suficientes unidades disponibles.')
        else:
            carrito = Carrito(request)
            if carrito.agregar(producto, cantidad):
                messages.success(request, 'Producto agregado al carrito.')
            else:
                messages.error(request, 'No hay suficiente stock disponible.')
    return redirect('inicio')

def ver_carrito(request):
    carrito = Carrito(request)
    productos = carrito.obtener_productos()
    contexto = {
        'productos': productos,
        'total': carrito.calcular_total(),
        'cantidad_carrito': carrito.cantidad_total(),
    }
    return render(request, 'tienda/carrito.html', contexto)

def actualizar_carrito(request, producto_id):
    if request.method == 'POST':
        producto = get_object_or_404(Producto, id=producto_id, disponible=True)
        try:
            cantidad = int(request.POST.get('cantidad', 1))
        except (ValueError, TypeError):
            cantidad = 1
        carrito = Carrito(request)
        if carrito.actualizar(producto, cantidad):
            messages.success(request, 'Cantidad actualizada.')
        else:
            messages.error(request, 'La cantidad supera las existencias disponibles.')
    return redirect('ver_carrito')

def eliminar_carrito(request, producto_id):
    if request.method == 'POST':
        carrito = Carrito(request)
        producto = get_object_or_404(Producto, id=producto_id)
        carrito.eliminar(producto)
        messages.success(request,'Producto eliminado del carrito.')
    return redirect('ver_carrito')

def vaciar_carrito(request):
    if request.method == 'POST':
        carrito = Carrito(request)
        carrito.vaciar()
        messages.success(request,'El carrito está vacío.')
    return redirect('ver_carrito')

def finalizar_compra(request):
    carrito = Carrito(request)
    productos_carrito = carrito.obtener_productos()
    if not productos_carrito:
        messages.error(request,'Tu carrito está vacío.')
        return redirect('ver_carrito')
    if request.method == 'POST':
        formulario = ClienteForm(request.POST)
        if formulario.is_valid():
            try:
                with transaction.atomic():
                    # Recuperar los productos actuales
                    ids = [
                        item['producto'].id
                        for item in productos_carrito
                    ]
                    productos_actuales = (Producto.objects.select_for_update().filter(id__in=ids).select_related('categoria'))
                    productos_dict = {
                        producto.id: producto
                        for producto in productos_actuales
                    }
                    total = 0
                    detalles = []
                    # Comprobar disponibilidad y calcular total
                    for item in productos_carrito:
                        producto_id = item['producto'].id
                        producto = productos_dict.get(producto_id)
                        cantidad = item['cantidad']
                        if (producto is None or not producto.disponible or not producto.categoria.activa or cantidad > producto.stock):
                            raise ValueError('Uno de los productos ya no está disponible ' 'o no tiene suficientes existencias.')
                        subtotal = (producto.precio * cantidad)
                        total += subtotal
                        detalles.append({
                            'producto': producto,
                            'cantidad': cantidad,
                            'precio_unitario': producto.precio,
                            'subtotal': subtotal,
                        })
                    # Guardar los datos del cliente
                    cliente = formulario.save()
                    # Crear el pedido
                    pedido = Pedido.objects.create(cliente=cliente, total=total)
                    # Guardar los productos del pedido
                    for detalle in detalles:
                        DetallePedido.objects.create(
                            pedido=pedido,
                            producto=detalle['producto'],
                            cantidad=detalle['cantidad'],
                            precio_unitario=detalle['precio_unitario'],
                            subtotal=detalle['subtotal']
                        )
                # Vaciar carrito después de guardar el pedido
                carrito.vaciar()
                messages.success(request, 'Tu pedido fue registrado correctamente.')
                return redirect('pedido_exitoso', codigo=pedido.codigo)
            except ValueError as error:
                messages.error(request, str(error))
                return redirect('ver_carrito')
    else:
        formulario = ClienteForm()
    contexto = {
        'formulario': formulario,
        'productos': productos_carrito,
        'total': carrito.calcular_total(),
    }
    return render(request, 'tienda/checkout.html', contexto)

def pedido_exitoso(request, codigo):
    pedido = get_object_or_404(Pedido.objects.select_related('cliente').prefetch_related('detalles__producto'),codigo=codigo)
    # Construir el mensaje para WhatsApp
    mensaje = (
        f"¡Hola! Quiero confirmar mi pedido.\n\n"
        f"*PEDIDO: {pedido.codigo}*\n\n"
        f"*DATOS DEL CLIENTE*\n"
        f"Nombre: {pedido.cliente.nombre}\n"
        f"Teléfono: {pedido.cliente.telefono}\n"
        f"Dirección: {pedido.cliente.direccion}\n"
        f"Referencia: {pedido.cliente.referencia or 'Sin referencia'}\n\n"
        f"*PRODUCTOS*\n"
    )
    for detalle in pedido.detalles.all():
        mensaje += (
            f"- {detalle.producto_nombre}\n"
            f"  Cantidad: {detalle.cantidad}\n"
            f"  Precio: Bs. {detalle.precio_unitario}\n"
            f"  Subtotal: Bs. {detalle.subtotal}\n\n"
        )
    mensaje += (
        f"*TOTAL: Bs. {pedido.total}*\n\n"
        f"Estado: {pedido.get_estado_display()}"
    )
    whatsapp_url = (
        f"https://wa.me/{NUMERO_WHATSAPP_ADMIN}"
        f"?text={quote(mensaje)}"
    )
    return render(request,'tienda/pedido_exitoso.html',{'pedido': pedido, 'whatsapp_url': whatsapp_url})

def historial_pedidos(request):
    pedidos = Pedido.objects.none()
    nombre = ''
    telefono = ''
    consultado = False
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        consultado = True
        if nombre and telefono:
            # Buscar todos los registros del cliente
            clientes = Cliente.objects.filter(nombre__iexact=nombre,telefono=telefono)
            # Recuperar todos sus pedidos
            pedidos = (
                Pedido.objects
                .filter(cliente__in=clientes)
                .select_related('cliente')
                .prefetch_related('detalles__producto')
                .order_by('-fecha')
            )
        else:
            messages.error(request, 'Debes ingresar tu nombre y número de teléfono.')
    contexto = {
        'pedidos': pedidos,
        'nombre': nombre,
        'telefono': telefono,
        'consultado': consultado,
    }
    return render(request,'tienda/historial.html',contexto)

@staff_member_required
def estadisticas(request):
    total_pedidos = Pedido.objects.count()
    importe_registrado = (Pedido.objects.aggregate(total=Sum('total'))['total'] or 0)
    total_clientes = Cliente.objects.count()
    total_productos = Producto.objects.count()
    pedidos_por_estado = (Pedido.objects.values('estado').annotate(cantidad=Count('id')).order_by('estado'))
    productos_mas_solicitados = (DetallePedido.objects.values('producto_nombre').annotate(cantidad=Sum('cantidad')).order_by('-cantidad')[:10])
    contexto = {
        'total_pedidos': total_pedidos,
        'importe_registrado': importe_registrado,
        'total_clientes': total_clientes,
        'total_productos': total_productos,
        'pedidos_por_estado': pedidos_por_estado,
        'productos_mas_solicitados': productos_mas_solicitados,
    }
    contexto.update(admin.site.each_context(request))
    return render(request, 'admin/estadisticas.html', contexto)