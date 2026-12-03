from django.urls import path
from . import views

urlpatterns =[
    path('', views.inicio, name='inicio'),
    path('carrito/', views.ver_carrito, name='ver_carrito'),
    path('carrito/agregar/<int:producto_id>/',views.agregar_carrito,name='agregar_carrito'),
    path('carrito/actualizar/<int:producto_id>/',views.actualizar_carrito,name='actualizar_carrito'),
    path('carrito/eliminar/<int:producto_id>/',views.eliminar_carrito,name='eliminar_carrito'),
    path('carrito/vaciar/',views.vaciar_carrito,name='vaciar_carrito'),
    path('finalizar-compra/', views.finalizar_compra, name='finalizar_compra'),
    path('pedido-exitoso/<uuid:codigo>/', views.pedido_exitoso, name='pedido_exitoso'),
    path('historial/', views.historial_pedidos, name='historial_pedidos'),
]