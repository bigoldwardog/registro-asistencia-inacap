from .formulario_relacional import FormularioRelacional, documento
from django.db import models
from django.utils import timezone


def fecha_actual():
    return timezone.now().isoformat()


class Asistencias(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="asi_id")
    sesion = models.ForeignKey("Sesiones", models.PROTECT, db_column="ses_id")
    asistente = models.ForeignKey("Asistentes", models.PROTECT, db_column="ast_id")
    nombre_registrado = models.TextField(db_column="asi_nombre_registrado")
    nombres_registrados = models.TextField(
        default="", db_column="asi_nombres_registrados"
    )
    apellido_paterno_registrado = models.TextField(
        default="", db_column="asi_apellido_paterno_registrado"
    )
    apellido_materno_registrado = models.TextField(
        default="", db_column="asi_apellido_materno_registrado"
    )
    cargo_registrado = models.TextField(default="", db_column="asi_cargo_registrado")
    campos_participante_json = models.TextField(
        default="{}", db_column="asi_campos_participante_json"
    )
    registro_token = models.CharField(
        unique=True,
        null=True,
        blank=True,
        max_length=36,
        db_column="asi_registro_token",
    )
    rut_registrado = models.TextField(db_column="asi_rut_registrado")
    telefono_registrado = models.TextField(db_column="asi_telefono_registrado")
    correo_registrado = models.TextField(db_column="asi_correo_registrado")
    estado = models.CharField(max_length=30, db_column="asi_estado")
    fecha_registro = models.DateTimeField(
        default=timezone.now, db_column="asi_fecha_registro"
    )
    fecha_firma = models.DateTimeField(
        blank=True, null=True, db_column="asi_fecha_firma"
    )

    class Meta:
        db_table = "asistencia"
        constraints = [
            models.UniqueConstraint(
                fields=["sesion", "asistente"], name="UK_ASI_SESION_ASISTENTE"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    estado__in=["PENDIENTE_FIRMA", "FIRMADO", "ANULADO"]
                ),
                name="CK_ASI_ESTADO_VALIDO",
            ),
        ]
        indexes = [models.Index(fields=["estado"], name="IX_ASI_ESTADO")]


class Asistentes(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="ast_id")
    activo = models.BooleanField(default=True, db_column="ast_activo")
    rut = models.CharField(
        unique=True, null=True, blank=True, max_length=12, db_column="ast_rut"
    )
    nombre = models.TextField(db_column="ast_nombre")
    nombres = models.TextField(default="", db_column="ast_nombres")
    apellido_paterno = models.TextField(default="", db_column="ast_apellido_paterno")
    apellido_materno = models.TextField(default="", db_column="ast_apellido_materno")
    telefono = models.TextField(db_column="ast_telefono")
    correo = models.CharField(max_length=254, db_column="ast_correo")
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="ast_fecha_creacion"
    )
    fecha_actualizacion = models.DateTimeField(
        default=timezone.now, db_column="ast_fecha_actualizacion"
    )

    class Meta:
        db_table = "asistente"


class Auditoria(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="aud_id")
    usuario = models.ForeignKey(
        "Usuarios", models.PROTECT, blank=True, null=True, db_column="usu_id"
    )
    accion = models.TextField(db_column="aud_accion")
    entidad = models.TextField(db_column="aud_entidad")
    entidad_id = models.BigIntegerField(
        blank=True, null=True, db_column="aud_entidad_id"
    )
    datos_anteriores_json = models.TextField(
        blank=True, null=True, db_column="aud_datos_anteriores_json"
    )
    datos_nuevos_json = models.TextField(
        blank=True, null=True, db_column="aud_datos_nuevos_json"
    )
    fecha = models.DateTimeField(default=timezone.now, db_column="aud_fecha")

    class Meta:
        db_table = "evento_auditoria"
        indexes = [models.Index(fields=["fecha"], name="IX_AUD_FECHA")]


class CamposPlantilla(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="cpl_id")
    plantilla = models.ForeignKey(
        "PlantillasSesion", models.PROTECT, db_column="pls_id"
    )
    nombre = models.CharField(max_length=100, db_column="cpl_nombre")
    etiqueta = models.TextField(db_column="cpl_etiqueta")
    tipo = models.CharField(max_length=30, db_column="cpl_tipo")
    obligatorio = models.BooleanField(db_column="cpl_obligatorio")
    orden = models.IntegerField(db_column="cpl_orden")

    class Meta:
        db_table = "campo_plantilla"
        constraints = [
            models.UniqueConstraint(
                fields=["plantilla", "nombre"], name="UK_CPL_PLANTILLA_NOMBRE"
            )
        ]


class Firmas(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="fir_id")
    asistencia = models.OneToOneField(Asistencias, models.PROTECT, db_column="asi_id")
    imagen = models.BinaryField(db_column="fir_imagen")
    formato = models.CharField(max_length=50, db_column="fir_formato")
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="fir_fecha_creacion"
    )

    class Meta:
        db_table = "firma_asistencia"


class PlantillasSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="pls_id")
    nombre = models.CharField(unique=True, max_length=200, db_column="pls_nombre")
    descripcion = models.TextField(blank=True, null=True, db_column="pls_descripcion")
    activa = models.BooleanField(db_column="pls_activa")
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="pls_fecha_creacion"
    )

    class Meta:
        db_table = "plantilla_sesion"


class Sesiones(FormularioRelacional, models.Model):
    _documentos_relacionales = ("campos_definicion_json", "campos_valores_json")
    campos_definicion_json = documento("campos_definicion_json")
    campos_valores_json = documento("campos_valores_json")
    id = models.BigAutoField(primary_key=True, db_column="ses_id")
    activo = models.BooleanField(default=True, db_column="ses_activo")
    plantilla = models.ForeignKey(PlantillasSesion, models.PROTECT, db_column="pls_id")
    anfitrion = models.ForeignKey(
        "Usuarios", models.PROTECT, null=True, blank=True, db_column="usu_id_anfitrion"
    )
    nombre = models.TextField(db_column="ses_nombre")
    fecha_inicio = models.DateTimeField(
        null=True, blank=True, db_column="ses_fecha_inicio"
    )
    fecha_cierre = models.DateTimeField(
        blank=True, null=True, db_column="ses_fecha_cierre"
    )
    estado = models.CharField(max_length=30, db_column="ses_estado")
    token_qr = models.CharField(unique=True, max_length=64, db_column="ses_token_qr")
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="ses_fecha_creacion"
    )

    class Meta:
        db_table = "sesion"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estado__in=["PROGRAMADA", "ABIERTA", "CERRADA"]),
                name="CK_SES_ESTADO_VALIDO",
            )
        ]
        indexes = [models.Index(fields=["fecha_inicio"], name="IX_SES_FECHA_INICIO")]


class Usuarios(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="usu_id")
    nombre = models.TextField(db_column="usu_nombre")
    nombres = models.TextField(default="", db_column="usu_nombres")
    apellido_paterno = models.TextField(default="", db_column="usu_apellido_paterno")
    apellido_materno = models.TextField(default="", db_column="usu_apellido_materno")
    correo = models.CharField(unique=True, max_length=254, db_column="usu_correo")
    telefono = models.TextField(default="", db_column="usu_telefono")
    password_hash = models.CharField(max_length=256, db_column="usu_password_hash")
    rol = models.CharField(max_length=30, db_column="usu_rol")
    activo = models.BooleanField(db_column="usu_activo")
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="usu_fecha_creacion"
    )

    @property
    def es_superusuario(self):
        from .permissions import permisos_usuario

        return permisos_usuario(self)["superusuario"]

    @property
    def puede_crear_sesiones(self):
        from .permissions import permisos_usuario

        return permisos_usuario(self)["crear"] != "NINGUNA"

    @property
    def puede_exportar(self):
        from .permissions import permisos_usuario

        permisos = permisos_usuario(self)
        return permisos["exportar"] != "NINGUNA"

    @property
    def puede_gestionar_sesiones(self):
        from .permissions import permisos_usuario

        permisos = permisos_usuario(self)
        return any(
            (
                permisos[accion] != "NINGUNA"
                for accion in ("crear", "observaciones", "cerrar")
            )
        )

    class Meta:
        db_table = "usuario"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rol__in=["ANFITRION", "ADMINISTRADOR"]),
                name="CK_USU_ROL_VALIDO",
            )
        ]


class FirmasDevolucion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="fde_id")
    asistencia = models.OneToOneField(Asistencias, models.PROTECT, db_column="asi_id")
    imagen = models.BinaryField(db_column="fde_imagen")
    formato = models.CharField(
        default="image/png", max_length=50, db_column="fde_formato"
    )
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="fde_fecha_creacion"
    )

    class Meta:
        db_table = "firma_devolucion"


class FirmasAdicionales(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="fad_id")
    asistencia = models.ForeignKey(Asistencias, models.PROTECT, db_column="asi_id")
    tipo = models.CharField(max_length=30, db_column="fad_tipo")
    imagen = models.BinaryField(db_column="fad_imagen")
    formato = models.CharField(
        default="image/png", max_length=50, db_column="fad_formato"
    )
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="fad_fecha_creacion"
    )

    class Meta:
        db_table = "firma_adicional"
        constraints = [
            models.UniqueConstraint(
                fields=["asistencia", "tipo"], name="UK_FAD_ASISTENCIA_TIPO"
            )
        ]


class RolAcceso(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="rol_id")
    activo = models.BooleanField(default=True, db_column="rol_activo")
    nombre = models.CharField(max_length=80, unique=True, db_column="rol_nombre")
    superusuario = models.BooleanField(default=False, db_column="rol_superusuario")
    ALCANCES = [("NINGUNA", "Ninguna"), ("PROPIAS", "Propias"), ("TODAS", "Todas")]
    consultar = models.CharField(
        max_length=8, choices=ALCANCES, default="PROPIAS", db_column="rol_consultar"
    )
    crear = models.CharField(
        max_length=8, choices=ALCANCES, default="NINGUNA", db_column="rol_crear"
    )
    observaciones = models.CharField(
        max_length=8, choices=ALCANCES, default="NINGUNA", db_column="rol_observaciones"
    )
    cerrar = models.CharField(
        max_length=8, choices=ALCANCES, default="NINGUNA", db_column="rol_cerrar"
    )
    exportar = models.CharField(
        max_length=8, choices=ALCANCES, default="NINGUNA", db_column="rol_exportar"
    )

    class Meta:
        db_table = "rol_acceso"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(**{campo + "__in": ["NINGUNA", "PROPIAS", "TODAS"]}),
                name="CK_ROL_" + campo.upper(),
            )
            for campo in ("consultar", "crear", "observaciones", "cerrar", "exportar")
        ]


class AccesoUsuario(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="acu_id")
    base_unica = models.GeneratedField(
        expression=models.Case(
            models.When(superusuario=True, then=models.Value(1)),
            default=models.Value(None),
        ),
        output_field=models.BigIntegerField(),
        db_persist=True,
        db_column="acu_base_unica",
        null=True,
        blank=True,
    )
    usuario = models.OneToOneField(
        Usuarios, models.PROTECT, related_name="acceso_configurado", db_column="usu_id"
    )
    rol = models.ForeignKey(RolAcceso, models.PROTECT, db_column="rol_id")
    superusuario = models.BooleanField(default=False, db_column="acu_superusuario")
    sede = models.ForeignKey(
        "SedeAcademica", models.PROTECT, null=True, blank=True, db_column="sed_id"
    )
    area = models.ForeignKey(
        "AreaAcademica", models.PROTECT, null=True, blank=True, db_column="are_id"
    )
    sedes = models.ManyToManyField(
        "SedeAcademica", blank=True, related_name="perfiles", through="PerfilSede"
    )
    areas = models.ManyToManyField(
        "AreaAcademica", blank=True, related_name="perfiles", through="PerfilArea"
    )

    class Meta:
        db_table = "acceso_usuario"
        constraints = [
            models.UniqueConstraint(
                fields=["base_unica"], name="UK_ACU_SUPERUSUARIO_BASE"
            )
        ]


class SedeAcademica(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="sed_id")
    activo = models.BooleanField(default=True, db_column="sed_activo")
    nombre = models.CharField(max_length=100, unique=True, db_column="sed_nombre")

    class Meta:
        db_table = "sede_academica"


class AreaAcademica(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="are_id")
    activo = models.BooleanField(default=True, db_column="are_activo")
    nombre = models.CharField(max_length=120, unique=True, db_column="are_nombre")

    class Meta:
        db_table = "area_academica"


class AmbitoPermiso(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="amb_id")
    MODOS = [
        ("PERFIL", "Del perfil"),
        ("SELECCION", "Seleccionadas"),
        ("TODAS", "Todas"),
    ]
    rol = models.ForeignKey(
        RolAcceso, models.PROTECT, related_name="ambitos", db_column="rol_id"
    )
    accion = models.CharField(max_length=20, db_column="amb_accion")
    modo_sedes = models.CharField(
        max_length=10, choices=MODOS, default="TODAS", db_column="amb_modo_sedes"
    )
    modo_areas = models.CharField(
        max_length=10, choices=MODOS, default="TODAS", db_column="amb_modo_areas"
    )
    sedes = models.ManyToManyField(SedeAcademica, blank=True, through="PermisoSede")
    areas = models.ManyToManyField(AreaAcademica, blank=True, through="PermisoArea")

    class Meta:
        db_table = "ambito_permiso"
        constraints = [
            models.UniqueConstraint(
                fields=["rol", "accion"], name="UK_AMB_AMBITO_UNICO_POR_ACCION"
            )
        ]


class ContextoSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="cse_id")
    sesion = models.OneToOneField(
        Sesiones, models.PROTECT, related_name="contexto", db_column="ses_id"
    )
    sede = models.ForeignKey(SedeAcademica, models.PROTECT, db_column="sed_id")
    area = models.ForeignKey(AreaAcademica, models.PROTECT, db_column="are_id")

    class Meta:
        db_table = "contexto_sesion"


class ProgramacionSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="prs_id")
    contempla_subsesiones = models.BooleanField(
        default=False, db_column="prs_contempla_subsesiones"
    )
    sesion = models.OneToOneField(
        Sesiones, models.PROTECT, related_name="programacion", db_column="ses_id"
    )
    creador = models.ForeignKey(
        Usuarios, models.PROTECT, related_name="+", db_column="usu_id_creador"
    )
    fecha_programada = models.DateTimeField(db_column="prs_fecha_programada")
    anfitrion_previsto = models.ForeignKey(
        Usuarios,
        models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_column="usu_id_anfitrion_previsto",
    )
    iniciada_por = models.ForeignKey(
        Usuarios,
        models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_column="usu_id_iniciada_por",
    )
    firma_anfitrion = models.BinaryField(
        null=True, blank=True, db_column="prs_firma_anfitrion"
    )
    datos_anfitrion_json = models.TextField(
        default="{}", db_column="prs_datos_anfitrion_json"
    )
    fecha_firma = models.DateTimeField(
        null=True, blank=True, db_column="prs_fecha_firma"
    )

    class Meta:
        db_table = "programacion_sesion"


class ConfiguracionInicial(models.Model):
    id = models.BigIntegerField(primary_key=True, default=1, db_column="cin_id")
    completada_en = models.DateTimeField(
        null=True, blank=True, db_column="cin_completada_en"
    )
    normalizada_en = models.DateTimeField(
        null=True, blank=True, db_column="cin_normalizada_en"
    )

    class Meta:
        db_table = "configuracion_inicial"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(id=1), name="CK_CIN_CONFIGURACION_INICIAL_UNICA"
            )
        ]


class FirmaSubSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="fsu_id")
    subsesion = models.ForeignKey(
        "SubSesion", models.PROTECT, related_name="confirmaciones", db_column="sub_id"
    )
    asistencia = models.ForeignKey(
        Asistencias,
        models.PROTECT,
        related_name="firmas_subsesiones",
        db_column="asi_id",
    )
    tipo = models.CharField(
        max_length=12,
        choices=[("RECEPCION", "Recepción"), ("DEVOLUCION", "Devolución")],
        db_column="fsu_tipo",
    )
    imagen = models.BinaryField(db_column="fsu_imagen")
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="fsu_fecha_creacion"
    )

    class Meta:
        db_table = "firma_subsesion"
        constraints = [
            models.UniqueConstraint(
                fields=["subsesion", "asistencia", "tipo"],
                name="UK_FSU_FIRMA_SUBSESION_UNICA",
            ),
            models.CheckConstraint(
                condition=models.Q(tipo__in=["RECEPCION", "DEVOLUCION"]),
                name="CK_FSU_TIPO_FIRMA_SUBSESION_VALIDO",
            ),
        ]


class SubsesionesActivas(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(activo=True)


class SubSesion(FormularioRelacional, models.Model):
    _documentos_relacionales = ("campos_json",)
    campos_json = documento("campos_json")
    objects = SubsesionesActivas()
    todos = models.Manager()
    id = models.BigAutoField(primary_key=True, db_column="sub_id")
    abierta_unica = models.GeneratedField(
        expression=models.Case(
            models.When(estado="ABIERTA", activo=True, then=models.F("sesion")),
            default=models.Value(None),
        ),
        output_field=models.BigIntegerField(),
        db_persist=True,
        db_column="sub_abierta_unica",
        null=True,
        blank=True,
    )
    activo = models.BooleanField(default=True, db_column="sub_activo")
    sesion = models.ForeignKey(
        Sesiones, models.PROTECT, related_name="subsesiones", db_column="ses_id"
    )
    nombre = models.CharField(max_length=200, db_column="sub_nombre")
    plantilla = models.ForeignKey(
        PlantillasSesion, models.PROTECT, null=True, blank=True, db_column="pls_id"
    )
    orden = models.PositiveSmallIntegerField(db_column="sub_orden")
    estado = models.CharField(
        max_length=10,
        default="PROGRAMADA",
        choices=[
            ("PROGRAMADA", "Programada"),
            ("ABIERTA", "En curso"),
            ("CERRADA", "Cerrada"),
        ],
        db_column="sub_estado",
    )
    creador = models.ForeignKey(
        Usuarios, models.PROTECT, related_name="+", db_column="usu_id_creador"
    )
    anfitrion_previsto = models.ForeignKey(
        Usuarios,
        models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_column="usu_id_anfitrion_previsto",
    )
    anfitrion = models.ForeignKey(
        Usuarios,
        models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_column="usu_id_anfitrion",
    )
    iniciada_por = models.ForeignKey(
        Usuarios,
        models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_column="usu_id_iniciada_por",
    )
    cerrada_por = models.ForeignKey(
        Usuarios,
        models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_column="usu_id_cerrada_por",
    )
    fecha_creacion = models.DateTimeField(
        default=timezone.now, db_column="sub_fecha_creacion"
    )
    fecha_inicio = models.DateTimeField(
        null=True, blank=True, db_column="sub_fecha_inicio"
    )
    fecha_cierre = models.DateTimeField(
        null=True, blank=True, db_column="sub_fecha_cierre"
    )
    firma_anfitrion = models.BinaryField(
        null=True, blank=True, db_column="sub_firma_anfitrion"
    )
    datos_anfitrion_json = models.TextField(
        default="{}", db_column="sub_datos_anfitrion_json"
    )

    class Meta:
        db_table = "subsesion"
        ordering = ["orden", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["sesion", "orden"], name="UK_SUB_ORDEN_SUBSESION_UNICO"
            ),
            models.UniqueConstraint(
                fields=["abierta_unica"], name="UK_SUB_SESION_ABIERTA"
            ),
            models.CheckConstraint(
                condition=models.Q(orden__gte=1), name="CK_SUB_ORDEN_SUBSESION_POSITIVO"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    estado="PROGRAMADA",
                    anfitrion__isnull=True,
                    iniciada_por__isnull=True,
                    fecha_inicio__isnull=True,
                    fecha_cierre__isnull=True,
                    firma_anfitrion__isnull=True,
                    cerrada_por__isnull=True,
                )
                | models.Q(
                    estado="ABIERTA",
                    anfitrion__isnull=False,
                    iniciada_por__isnull=False,
                    fecha_inicio__isnull=False,
                    fecha_cierre__isnull=True,
                    firma_anfitrion__isnull=False,
                    cerrada_por__isnull=True,
                )
                | models.Q(
                    estado="CERRADA",
                    anfitrion__isnull=False,
                    iniciada_por__isnull=False,
                    fecha_inicio__isnull=False,
                    fecha_cierre__isnull=False,
                    firma_anfitrion__isnull=False,
                    cerrada_por__isnull=False,
                ),
                name="CK_SUB_ESTADO_SUBSESION_COHERENTE",
            ),
        ]


class PerfilSede(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="pse_id")
    accesousuario = models.ForeignKey(AccesoUsuario, models.PROTECT, db_column="acu_id")
    sedeacademica = models.ForeignKey(SedeAcademica, models.PROTECT, db_column="sed_id")

    class Meta:
        db_table = "perfil_sede"
        constraints = [
            models.UniqueConstraint(
                fields=["accesousuario", "sedeacademica"], name="UK_PSE_ASOCIACION"
            )
        ]


class PerfilArea(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="par_id")
    accesousuario = models.ForeignKey(AccesoUsuario, models.PROTECT, db_column="acu_id")
    areaacademica = models.ForeignKey(AreaAcademica, models.PROTECT, db_column="are_id")

    class Meta:
        db_table = "perfil_area"
        constraints = [
            models.UniqueConstraint(
                fields=["accesousuario", "areaacademica"], name="UK_PAR_ASOCIACION"
            )
        ]


class PermisoSede(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="pms_id")
    ambitopermiso = models.ForeignKey(AmbitoPermiso, models.PROTECT, db_column="amb_id")
    sedeacademica = models.ForeignKey(SedeAcademica, models.PROTECT, db_column="sed_id")

    class Meta:
        db_table = "permiso_sede"
        constraints = [
            models.UniqueConstraint(
                fields=["ambitopermiso", "sedeacademica"], name="UK_PMS_ASOCIACION"
            )
        ]


class PermisoArea(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="pma_id")
    ambitopermiso = models.ForeignKey(AmbitoPermiso, models.PROTECT, db_column="amb_id")
    areaacademica = models.ForeignKey(AreaAcademica, models.PROTECT, db_column="are_id")

    class Meta:
        db_table = "permiso_area"
        constraints = [
            models.UniqueConstraint(
                fields=["ambitopermiso", "areaacademica"], name="UK_PMA_ASOCIACION"
            )
        ]


class CampoSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="cfs_id")
    sesion = models.ForeignKey(Sesiones, models.PROTECT, db_column="ses_id")
    clave = models.CharField(max_length=100, db_column="cfs_clave")
    etiqueta = models.CharField(max_length=200, db_column="cfs_etiqueta")
    tipo = models.CharField(max_length=20, default="texto", db_column="cfs_tipo")
    obligatorio = models.BooleanField(default=False, db_column="cfs_obligatorio")
    orden = models.PositiveSmallIntegerField(default=0, db_column="cfs_orden")
    etapa = models.CharField(max_length=20, default="apertura", db_column="cfs_etapa")

    class Meta:
        db_table = "campo_sesion"
        constraints = [
            models.UniqueConstraint(
                fields=["sesion", "clave"], name="UK_CFS_SESION_CLAVE"
            )
        ]


class ValorSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="vse_id")
    campo = models.OneToOneField(CampoSesion, models.PROTECT, db_column="cfs_id")
    texto = models.TextField(null=True, blank=True, db_column="vse_texto")
    fecha = models.DateTimeField(null=True, blank=True, db_column="vse_fecha")
    numero = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True, db_column="vse_numero"
    )

    class Meta:
        db_table = "valor_sesion"
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        texto__isnull=False, fecha__isnull=True, numero__isnull=True
                    )
                    | models.Q(
                        texto__isnull=True, fecha__isnull=False, numero__isnull=True
                    )
                    | models.Q(
                        texto__isnull=True, fecha__isnull=True, numero__isnull=False
                    )
                ),
                name="CK_VSE_VALOR_ATOMICO",
            )
        ]


class ValorSubSesion(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="vsu_id")
    subsesion = models.ForeignKey(SubSesion, models.PROTECT, db_column="sub_id")
    clave = models.CharField(max_length=100, db_column="vsu_clave")
    texto = models.TextField(null=True, blank=True, db_column="vsu_texto")
    fecha = models.DateTimeField(null=True, blank=True, db_column="vsu_fecha")
    numero = models.DecimalField(
        max_digits=24, decimal_places=6, null=True, blank=True, db_column="vsu_numero"
    )

    class Meta:
        db_table = "valor_subsesion"
        constraints = [
            models.UniqueConstraint(
                fields=["subsesion", "clave"], name="UK_VSU_SUBSESION_CLAVE"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        texto__isnull=False, fecha__isnull=True, numero__isnull=True
                    )
                    | models.Q(
                        texto__isnull=True, fecha__isnull=False, numero__isnull=True
                    )
                    | models.Q(
                        texto__isnull=True, fecha__isnull=True, numero__isnull=False
                    )
                ),
                name="CK_VSU_VALOR_ATOMICO",
            ),
        ]
