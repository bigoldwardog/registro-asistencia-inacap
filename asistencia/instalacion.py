"""Configuración inicial de una sola instancia; nunca depende de la IP del cliente."""
from datetime import timedelta
from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.db import transaction
from .models import ConfiguracionInicial, Usuarios, AccesoUsuario, RolAcceso
from .permissions import migrar_cuentas

CLAVE_SESION = 'configuracion_inicial_autorizada'


def estado_bloqueado():
    # Llamar dentro de transaction.atomic. La fila compartida serializa el alta en PostgreSQL.
    ConfiguracionInicial.objects.get_or_create(pk=1)
    return ConfiguracionInicial.objects.select_for_update().get(pk=1)


def cerrada(estado):
    return bool(estado.completada_en or Usuarios.objects.exists())


def codigo_vigente(estado):
    return bool(estado.codigo_hash and estado.codigo_vence_en and estado.codigo_vence_en > timezone.now())


def prueba_autorizacion(estado):
    return salted_hmac('asistencia.configuracion-inicial', estado.codigo_hash).hexdigest()


def autorizada(session, estado):
    permiso = session.get(CLAVE_SESION, {})
    return (isinstance(permiso, dict) and codigo_vigente(estado)
            and isinstance(permiso.get('vence'), (int, float))
            and permiso['vence'] > timezone.now().timestamp()
            and isinstance(permiso.get('prueba'), str)
            and constant_time_compare(permiso['prueba'], prueba_autorizacion(estado)))


@transaction.atomic
def verificar_codigo(codigo):
    estado = estado_bloqueado()
    if cerrada(estado) or not codigo_vigente(estado):
        return None, 'El código no es válido o ha vencido.', 403
    ahora = timezone.now()
    if estado.bloqueada_hasta and estado.bloqueada_hasta > ahora:
        return None, 'Demasiados intentos. Espera diez minutos antes de reintentar.', 429
    if not isinstance(codigo, str) or len(codigo) > 100 or not check_password(codigo.strip().upper(), estado.codigo_hash):
        estado.intentos += 1
        if estado.intentos >= 10:
            estado.intentos = 0
            estado.bloqueada_hasta = ahora + timedelta(minutes=10)
        estado.save(update_fields=['intentos', 'bloqueada_hasta'])
        return None, 'El código no es válido o ha vencido.', 403
    estado.intentos = 0
    estado.bloqueada_hasta = None
    estado.save(update_fields=['intentos', 'bloqueada_hasta'])
    return {'prueba': prueba_autorizacion(estado), 'vence': (ahora + timedelta(minutes=10)).timestamp()}, '', 200


def crear_cuenta_inicial(estado, nombre, correo, password, sede, area, *, identidad=None, sedes=None, areas=None):
    # El llamador conserva el bloqueo hasta terminar cuenta, perfil y marca de activación.
    if cerrada(estado):
        raise ValidationError('La configuración inicial ya fue completada.')
    migrar_cuentas()
    from .identidad import validar_identidad, nombre_completo
    identidad = validar_identidad(identidad or {})
    nombre = nombre_completo(identidad)
    usuario = Usuarios.objects.create(nombre=nombre, **identidad, correo=correo, password_hash=make_password(password), rol='ADMINISTRADOR', activo=1)
    rol = RolAcceso.objects.get(nombre='Superusuario')
    from .organizacion import guardar_perfil
    perfil = AccesoUsuario.objects.create(usuario=usuario, rol=rol, superusuario=True, sede=sede, area=area)
    guardar_perfil(perfil, sedes or [sede], areas or [area])
    estado.completada_en = timezone.now()
    estado.codigo_hash = ''
    estado.codigo_vence_en = None
    estado.intentos = 0
    estado.bloqueada_hasta = None
    estado.save()
    return usuario

