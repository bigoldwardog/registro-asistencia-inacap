# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models
from django.utils import timezone

def fecha_actual():
    return timezone.now().isoformat()


class Asistencias(models.Model):
    sesion = models.ForeignKey('Sesiones', models.DO_NOTHING)
    asistente = models.ForeignKey('Asistentes', models.DO_NOTHING)
    nombre_registrado = models.TextField()
    nombres_registrados = models.TextField(default='')
    apellido_paterno_registrado = models.TextField(default='')
    apellido_materno_registrado = models.TextField(default='')
    cargo_registrado = models.TextField(default="")
    campos_participante_json = models.TextField(default="{}")
    registro_token = models.TextField(unique=True, null=True, blank=True)
    rut_registrado = models.TextField()
    telefono_registrado = models.TextField()
    correo_registrado = models.TextField()
    estado = models.TextField()
    fecha_registro = models.TextField(default=fecha_actual)
    fecha_firma = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'asistencias'


class Asistentes(models.Model):
    rut = models.TextField(unique=True, null=True, blank=True)
    nombre = models.TextField()
    nombres = models.TextField(default='')
    apellido_paterno = models.TextField(default='')
    apellido_materno = models.TextField(default='')
    telefono = models.TextField()
    correo = models.TextField()
    fecha_creacion = models.TextField(default=fecha_actual)
    fecha_actualizacion = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'asistentes'


class Auditoria(models.Model):
    usuario = models.ForeignKey('Usuarios', models.DO_NOTHING, blank=True, null=True)
    accion = models.TextField()
    entidad = models.TextField()
    entidad_id = models.IntegerField(blank=True, null=True)
    datos_anteriores_json = models.TextField(blank=True, null=True)
    datos_nuevos_json = models.TextField(blank=True, null=True)
    fecha = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'auditoria'


class CamposPlantilla(models.Model):
    plantilla = models.ForeignKey('PlantillasSesion', models.DO_NOTHING)
    nombre = models.TextField()
    etiqueta = models.TextField()
    tipo = models.TextField()
    obligatorio = models.IntegerField()
    orden = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'campos_plantilla'


class Firmas(models.Model):
    asistencia = models.OneToOneField(Asistencias, models.DO_NOTHING)
    imagen = models.BinaryField()
    formato = models.TextField()
    fecha_creacion = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'firmas'


class PlantillasSesion(models.Model):
    nombre = models.TextField(unique=True)
    descripcion = models.TextField(blank=True, null=True)
    activa = models.IntegerField()
    fecha_creacion = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'plantillas_sesion'


class Sesiones(models.Model):
    plantilla = models.ForeignKey(PlantillasSesion, models.DO_NOTHING)
    anfitrion = models.ForeignKey('Usuarios', models.DO_NOTHING, null=True, blank=True)
    nombre = models.TextField()
    fecha_inicio = models.TextField(null=True, blank=True)
    fecha_cierre = models.TextField(blank=True, null=True)
    estado = models.TextField()
    token_qr = models.TextField(unique=True)
    campos_definicion_json = models.TextField()
    campos_valores_json = models.TextField()
    fecha_creacion = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'sesiones'


class Usuarios(models.Model):
    nombre = models.TextField()
    nombres = models.TextField(default='')
    apellido_paterno = models.TextField(default='')
    apellido_materno = models.TextField(default='')
    correo = models.TextField(unique=True)
    telefono = models.TextField(default='')
    password_hash = models.TextField()
    rol = models.TextField()
    activo = models.IntegerField()
    fecha_creacion = models.TextField(default=fecha_actual)

    @property
    def es_superusuario(self):
        from .permissions import permisos_usuario
        return permisos_usuario(self)['superusuario']

    @property
    def puede_crear_sesiones(self):
        from .permissions import permisos_usuario
        return permisos_usuario(self)['crear'] != 'NINGUNA'

    @property
    def puede_exportar(self):
        from .permissions import permisos_usuario
        permisos = permisos_usuario(self)
        return permisos['exportar'] != 'NINGUNA'

    @property
    def puede_gestionar_sesiones(self):
        from .permissions import permisos_usuario
        permisos = permisos_usuario(self)
        return any(permisos[accion] != 'NINGUNA' for accion in ('crear', 'observaciones', 'cerrar'))

    class Meta:
        managed = False
        db_table = 'usuarios'


class FirmasDevolucion(models.Model):
    asistencia = models.OneToOneField(Asistencias, models.DO_NOTHING)
    imagen = models.BinaryField()
    formato = models.TextField(default="image/png")
    fecha_creacion = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'firmas_devolucion'


class FirmasAdicionales(models.Model):
    asistencia = models.ForeignKey(Asistencias, models.DO_NOTHING)
    tipo = models.TextField()
    imagen = models.BinaryField()
    formato = models.TextField(default='image/png')
    fecha_creacion = models.TextField(default=fecha_actual)

    class Meta:
        managed = False
        db_table = 'firmas_adicionales'
        unique_together = [('asistencia', 'tipo')]


class RolAcceso(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    superusuario = models.BooleanField(default=False)
    ALCANCES = [('NINGUNA', 'Ninguna'), ('PROPIAS', 'Propias'), ('TODAS', 'Todas')]
    consultar = models.CharField(max_length=8, choices=ALCANCES, default='PROPIAS')
    crear = models.CharField(max_length=8, choices=ALCANCES, default='NINGUNA')
    observaciones = models.CharField(max_length=8, choices=ALCANCES, default='NINGUNA')
    cerrar = models.CharField(max_length=8, choices=ALCANCES, default='NINGUNA')
    exportar = models.CharField(max_length=8, choices=ALCANCES, default='NINGUNA')

    class Meta:
        db_table = 'roles_acceso'


class AccesoUsuario(models.Model):
    usuario = models.OneToOneField(Usuarios, models.CASCADE, primary_key=True,
                                  related_name='acceso_configurado')
    rol = models.ForeignKey(RolAcceso, models.PROTECT)
    superusuario = models.BooleanField(default=False)
    sede = models.ForeignKey('SedeAcademica', models.PROTECT, null=True, blank=True)
    area = models.ForeignKey('AreaAcademica', models.PROTECT, null=True, blank=True)

    sedes = models.ManyToManyField('SedeAcademica', blank=True, related_name='perfiles')
    areas = models.ManyToManyField('AreaAcademica', blank=True, related_name='perfiles')

    class Meta:
        db_table = 'accesos_usuarios'
        constraints = [
            models.UniqueConstraint(fields=['superusuario'], condition=models.Q(superusuario=True),
                                    name='un_superusuario_base')
        ]


class SedeAcademica(models.Model):
    nombre = models.CharField(max_length=100, unique=True)


class AreaAcademica(models.Model):
    nombre = models.CharField(max_length=120, unique=True)


class AmbitoPermiso(models.Model):
    MODOS = [('PERFIL', 'Del perfil'), ('SELECCION', 'Seleccionadas'), ('TODAS', 'Todas')]
    rol = models.ForeignKey(RolAcceso, models.CASCADE, related_name='ambitos')
    accion = models.CharField(max_length=20)
    modo_sedes = models.CharField(max_length=10, choices=MODOS, default='TODAS')
    modo_areas = models.CharField(max_length=10, choices=MODOS, default='TODAS')
    sedes = models.ManyToManyField(SedeAcademica, blank=True)
    areas = models.ManyToManyField(AreaAcademica, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['rol', 'accion'], name='ambito_unico_por_accion')]


class ContextoSesion(models.Model):
    sesion = models.OneToOneField(Sesiones, models.CASCADE, primary_key=True,
                                 related_name='contexto')
    sede = models.ForeignKey(SedeAcademica, models.PROTECT)
    area = models.ForeignKey(AreaAcademica, models.PROTECT)


class ProgramacionSesion(models.Model):
    contempla_subsesiones = models.BooleanField(default=False)
    sesion = models.OneToOneField(Sesiones, models.CASCADE, primary_key=True, related_name='programacion')
    creador = models.ForeignKey(Usuarios, models.PROTECT, related_name='+')
    fecha_programada = models.DateTimeField()
    anfitrion_previsto = models.ForeignKey(Usuarios, models.PROTECT, null=True, blank=True, related_name='+')
    iniciada_por = models.ForeignKey(Usuarios, models.PROTECT, null=True, blank=True, related_name='+')
    firma_anfitrion = models.BinaryField(null=True, blank=True)
    datos_anfitrion_json = models.TextField(default='{}')
    fecha_firma = models.DateTimeField(null=True, blank=True)


class ConfiguracionInicial(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    completada_en = models.DateTimeField(null=True, blank=True)
    codigo_hash = models.CharField(max_length=256, blank=True, default='')
    codigo_vence_en = models.DateTimeField(null=True, blank=True)
    intentos = models.PositiveSmallIntegerField(default=0)
    bloqueada_hasta = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='configuracion_inicial_unica')]


class FirmaSubSesion(models.Model):
    subsesion = models.ForeignKey('SubSesion', models.CASCADE, related_name='confirmaciones')
    asistencia = models.ForeignKey(Asistencias, models.PROTECT, related_name='firmas_subsesiones')
    tipo = models.CharField(max_length=12, choices=[('RECEPCION','Recepción'),('DEVOLUCION','Devolución')])
    imagen = models.BinaryField()
    fecha_creacion = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['subsesion','asistencia','tipo'], name='firma_subsesion_unica'),
            models.CheckConstraint(condition=models.Q(tipo__in=['RECEPCION','DEVOLUCION']), name='tipo_firma_subsesion_valido')]


class SubSesion(models.Model):
    sesion = models.ForeignKey(Sesiones, models.CASCADE, related_name='subsesiones')
    nombre = models.CharField(max_length=200)
    plantilla = models.ForeignKey(PlantillasSesion, models.PROTECT, null=True, blank=True)
    campos_json = models.TextField(default='{}')
    orden = models.PositiveSmallIntegerField()
    estado = models.CharField(max_length=10, default='PROGRAMADA', choices=[('PROGRAMADA','Programada'),('ABIERTA','En curso'),('CERRADA','Cerrada')])
    creador = models.ForeignKey(Usuarios, models.PROTECT, related_name='+')
    anfitrion_previsto = models.ForeignKey(Usuarios, models.PROTECT, null=True, blank=True, related_name='+')
    anfitrion = models.ForeignKey(Usuarios, models.PROTECT, null=True, blank=True, related_name='+')
    iniciada_por = models.ForeignKey(Usuarios, models.PROTECT, null=True, blank=True, related_name='+')
    cerrada_por = models.ForeignKey(Usuarios, models.PROTECT, null=True, blank=True, related_name='+')
    fecha_creacion = models.DateTimeField(default=timezone.now)
    fecha_inicio = models.DateTimeField(null=True, blank=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)
    firma_anfitrion = models.BinaryField(null=True, blank=True)
    datos_anfitrion_json = models.TextField(default='{}')

    class Meta:
        ordering = ['orden','id']
        constraints = [
            models.UniqueConstraint(fields=['sesion','orden'],name='orden_subsesion_unico'),
            models.UniqueConstraint(fields=['sesion'],condition=models.Q(estado='ABIERTA'),name='una_subsesion_abierta'),
            models.CheckConstraint(condition=models.Q(orden__gte=1),name='orden_subsesion_positivo'),
            models.CheckConstraint(condition=(
                models.Q(estado='PROGRAMADA',anfitrion__isnull=True,iniciada_por__isnull=True,fecha_inicio__isnull=True,fecha_cierre__isnull=True,firma_anfitrion__isnull=True,cerrada_por__isnull=True)
                | models.Q(estado='ABIERTA',anfitrion__isnull=False,iniciada_por__isnull=False,fecha_inicio__isnull=False,fecha_cierre__isnull=True,firma_anfitrion__isnull=False,cerrada_por__isnull=True)
                | models.Q(estado='CERRADA',anfitrion__isnull=False,iniciada_por__isnull=False,fecha_inicio__isnull=False,fecha_cierre__isnull=False,firma_anfitrion__isnull=False,cerrada_por__isnull=False)),name='estado_subsesion_coherente')]
