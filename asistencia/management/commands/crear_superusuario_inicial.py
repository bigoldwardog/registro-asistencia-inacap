from getpass import getpass
import os
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.contrib.auth.password_validation import validate_password
from django.db import transaction, IntegrityError
from asistencia.models import Usuarios, SedeAcademica, AreaAcademica

class Command(BaseCommand):
    help = 'Crea la primera cuenta de la aplicación desde la consola como alternativa al formulario inicial.'
    def add_arguments(self, parser):
        parser.add_argument('--nombres', required=True)
        parser.add_argument('--apellido-paterno', required=True)
        parser.add_argument('--apellido-materno', default='')
        parser.add_argument('--correo', required=True)
        parser.add_argument('--sede-id', type=int, action='append', required=True)
        parser.add_argument('--area-id', type=int, action='append', required=True)
    def handle(self, *args, **options):
        if Usuarios.objects.exists():
            raise CommandError('Ya existen cuentas. No se sobrescribió ninguna.')
        try:
            correo = options['correo'].strip().lower()
            from asistencia.identidad import validar_identidad, nombre_completo
            identidad = validar_identidad(options)
            nombre = nombre_completo(identidad)
            validate_email(correo)
            sedes = list(SedeAcademica.objects.filter(pk__in=options['sede_id']).order_by('nombre'))
            areas = list(AreaAcademica.objects.filter(pk__in=options['area_id']).order_by('nombre'))
            if len(sedes)!=len(set(options['sede_id'])) or len(areas)!=len(set(options['area_id'])):
                raise ValidationError('Selecciona sedes y áreas válidas.')
            sede, area = sedes[0], areas[0]
            password = os.environ.get('INITIAL_ADMIN_PASSWORD')
            if password is None:
                password = getpass('Contraseña inicial (no se muestra): ')
                if password != getpass('Repetir contraseña: '): raise ValidationError('Las contraseñas no coinciden.')
            if len(password)>256: raise ValidationError('Contraseña demasiado larga.')
            validate_password(password)
            from asistencia.instalacion import estado_bloqueado, crear_cuenta_inicial
            with transaction.atomic():
                estado = estado_bloqueado()
                crear_cuenta_inicial(estado, nombre, correo, password, sede, area, identidad=identidad, sedes=sedes, areas=areas)
        except (ValidationError, SedeAcademica.DoesNotExist, AreaAcademica.DoesNotExist) as error:
            raise CommandError('Datos inválidos: ' + str(error)) from None
        except IntegrityError:
            raise CommandError('La cuenta ya existe o se creó simultáneamente. No se sobrescribió ninguna.') from None
        self.stdout.write(self.style.SUCCESS('Cuenta inicial creada. Inicia sesión en /ingresar/.'))
