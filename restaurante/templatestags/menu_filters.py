# restaurante/templatetags/menu_filters.py

from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Obtiene un item de un diccionario por clave"""
    if dictionary:
        return dictionary.get(key, [])
    return []