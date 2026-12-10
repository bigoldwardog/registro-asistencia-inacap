from pathlib import Path
import secrets
import os
from django.conf import settings
from datetime import timedelta
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from asistencia.instalacion import estado_bloqueado, cerrada


class Command(BaseCommand):
    help = 'Genera o reemplaza el código privado para configurar una instancia aún vacía.'

    def add_arguments(self, parser):
        parser.add_argument('--salida', required=True, help='Archivo privado nuevo, fuera del repositorio público.')
        parser.add_argument('--horas', type=int, default=72)

    def handle(self, *args, **options):
        if not 1 <= options['horas'] <= 168:
            raise CommandError('El vencimiento debe ser de 1 a 168 horas.')
        destino = Path(options['salida']).expanduser().resolve()
        if destino.is_relative_to(Path(settings.BASE_DIR).resolve()):
            raise CommandError('Guarda el código fuera de la carpeta del proyecto para evitar publicarlo.')
        codigo = 'INICIO-' + '-'.join(secrets.token_hex(4).upper() for _ in range(4))
        creado = False
        try:
            with transaction.atomic():
                estado = estado_bloqueado()
                if cerrada(estado):
                    raise CommandError('La instancia ya tiene cuentas o su configuración inicial fue completada.')
                estado.codigo_hash = make_password(codigo)
                estado.codigo_vence_en = timezone.now() + timedelta(hours=options['horas'])
                estado.intentos = 0
                estado.bloqueada_hasta = None
                # No sobrescribir archivos; si falla la escritura no se reemplaza el código anterior.
                descriptor = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                creado = True
                with os.fdopen(descriptor, 'w', encoding='utf-8') as archivo:
                    archivo.write('Código de configuración inicial: ' + codigo + '\nVence: ' + estado.codigo_vence_en.isoformat() + '\n')
                estado.save()
        except OSError:
            if creado:
                destino.unlink(missing_ok=True)
            raise CommandError('No se pudo guardar el archivo privado. Usa una carpeta existente y un nombre de archivo nuevo.') from None
        except Exception:
            if creado:
                destino.unlink(missing_ok=True)
            raise
        self.stdout.write(self.style.SUCCESS('Código guardado en el archivo privado indicado. Entrégalo al cliente y no lo subas a Git.'))
