
from decimal import Decimal
from tienda.models import Producto
class Carrito:
    def __init__(self, request):
        self.session = request.session
        carrito = self.session.get('carrito')
        if carrito is None:
            carrito = {}
            self.session['carrito'] = carrito
        self.carrito = carrito
    
    def agregar(self, producto, cantidad=1):
        producto_id = str(producto.id)
        if producto_id in self.carrito:
            nueva_cantidad = (self.carrito[producto_id]['cantidad']+ cantidad)
        else:
            nueva_cantidad = cantidad
        if nueva_cantidad > producto.stock:
            return False
        self.carrito[producto_id] = {'cantidad': nueva_cantidad}
        self.guardar()
        return True
    
    def guardar(self):
        self.session['carrito'] = self.carrito
        self.session.modified = True
    
    def eliminar(self, producto):
        producto_id = str(producto.id)
        if producto_id in self.carrito:
            del self.carrito[producto_id]
            self.guardar()
    
    def actualizar(self, producto, cantidad):
        producto_id = str(producto.id)
        if producto_id not in self.carrito:
            return False
        if cantidad <= 0:
            self.eliminar(producto)
            return True
        if cantidad > producto.stock:
            return False
        self.carrito[producto_id] = {'cantidad': cantidad}
        self.guardar()
        return True
    
    def obtener_productos(self):
        productos = []
        for producto_id, datos in self.carrito.items():
            try:
                producto = Producto.objects.get(id=int(producto_id),disponible=True)
            except Producto.DoesNotExist:
                continue
            cantidad = datos['cantidad']
            subtotal = (producto.precio * cantidad)
            productos.append({
                'producto': producto,
                'cantidad': cantidad,
                'subtotal': subtotal,
            })
        return productos
    
    def calcular_total(self):
        total = Decimal('0.00')
        productos = self.obtener_productos()
        for item in productos:
            total += item['subtotal']
        return total
    
    def cantidad_total(self):
        cantidad = 0
        for datos in self.carrito.values():
            cantidad += datos['cantidad']
        return cantidad
    
    def vaciar(self):
        self.session['carrito'] = {}
        self.carrito = {}
        self.guardar()