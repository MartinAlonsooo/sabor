def carrito_context(request):
    """
    Context processor para hacer el carrito disponible en todas las plantillas
    """
    carrito = request.session.get('carrito', {})
    
    cantidad_items = sum(item['cantidad'] for item in carrito.values())
    subtotal = sum(item['cantidad'] * item['precio'] for item in carrito.values())
    
    return {
        'carrito': carrito,
        'carrito_cantidad': cantidad_items,
        'carrito_subtotal': subtotal,
    }