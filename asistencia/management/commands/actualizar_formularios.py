from django.core.management.base import BaseCommand, CommandError

class Command(BaseCommand):
    help='Comando antiguo; el esquema normalizado se actualiza con preparar_sistema.'
    def handle(self,*args,**options):
        raise CommandError('Este reparador SQL del legado se retiró. Usa preparar_sistema o importar_legado para una migración controlada.')
