"""Alta única por base de datos, accesible desde cualquier dispositivo."""
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import ConfiguracionInicial, Usuarios, AccesoUsuario, RolAcceso
from .permissions import migrar_cuentas


def estado_bloqueado():
    # Llamar dentro de transaction.atomic. La fila compartida serializa el alta en PostgreSQL.
    ConfiguracionInicial.objects.get_or_create(pk=1)
    return ConfiguracionInicial.objects.select_for_update().get(pk=1)


def cerrada(estado):
    return bool(estado.completada_en or Usuarios.objects.exists())


def crear_cuenta_inicial(estado, nombre, correo, password, sede, area, *, identidad=None, sedes=None, areas=None):
    # El llamador conserva el bloqueo hasta terminar cuenta, perfil y marca de instalación completada.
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
    estado.save()
    return usuario

