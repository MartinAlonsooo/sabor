from django.core.management.base import BaseCommand
from restaurante.models import Categoria

class Command(BaseCommand):
    help = 'Crea/actualiza las categorías base con emojis'

    def handle(self, *args, **options):
        categorias_base = [
            {'nombre': 'Abarrotes', 'emoji': '🏪', 'orden': 1},
            {'nombre': 'Bebidas', 'emoji': '🥤', 'orden': 2},
            {'nombre': 'Limpieza', 'emoji': '🧹', 'orden': 3},
            {'nombre': 'Panadería', 'emoji': '🥖', 'orden': 4},
            {'nombre': 'Lácteos', 'emoji': '🥛', 'orden': 5},
        ]
        
        for cat_data in categorias_base:
            cat, created = Categoria.objects.update_or_create(
                nombre=cat_data['nombre'],
                defaults={
                    'emoji': cat_data['emoji'],
                    'orden': cat_data['orden'],
                    'activo': True
                }
            )
            status = "✓ Creada" if created else "○ Actualizada"
            self.stdout.write(f"{status}: {cat}")
        
        self.stdout.write(self.style.SUCCESS(f'\n✓ Total: {Categoria.objects.count()} categorías'))