"""Importación transaccional del esquema anterior sin modificar su origen."""

import hashlib, json, sqlite3
from contextlib import closing
from datetime import datetime, timezone as tz
from graphlib import TopologicalSorter
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.color import no_style
from django.db import connection, transaction, models
from django.utils import timezone

PUENTES = {
    "AccesoUsuario_sedes": "PerfilSede",
    "AccesoUsuario_areas": "PerfilArea",
    "AmbitoPermiso_sedes": "PermisoSede",
    "AmbitoPermiso_areas": "PermisoArea",
}


def inventario():
    return json.loads(
        (Path(settings.BASE_DIR) / "database/legado_modelo.json").read_text(
            encoding="utf-8"
        )
    )


def leer_sqlite(ruta):
    archivo = Path(ruta).expanduser().resolve(strict=True)
    with closing(sqlite3.connect(archivo.as_uri() + "?mode=ro", uri=True)) as origen:
        tablas = {
            r[0]
            for r in origen.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        datos = {}
        for entrada in inventario():
            tabla = entrada["table"]
            if tabla in tablas:
                cur = origen.execute('SELECT * FROM "' + tabla.replace('"', '""') + '"')
                columnas = [c[0] for c in cur.description]
                datos[tabla] = [dict(zip(columnas, r)) for r in cur.fetchall()]
    return datos


def leer_conexion_actual():
    tablas = set(connection.introspection.table_names())
    datos = {}
    with connection.cursor() as cursor:
        for entrada in inventario():
            tabla = entrada["table"]
            if tabla in tablas:
                cursor.execute("SELECT * FROM " + connection.ops.quote_name(tabla))
                columnas = [c[0] for c in cursor.description]
                datos[tabla] = [dict(zip(columnas, r)) for r in cursor.fetchall()]
    return datos


def leer_postgresql(url):
    """Snapshot consistente y de solo lectura; la URL se obtiene de una variable privada."""
    from urllib.parse import urlparse

    if urlparse(url).scheme not in ("postgres", "postgresql"):
        raise ValidationError(
            "La variable de origen debe contener una conexión PostgreSQL."
        )
    import psycopg
    from psycopg import sql

    datos = {}
    with psycopg.connect(
        url, connect_timeout=15, options="-c default_transaction_read_only=on"
    ) as origen:
        with origen.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
            tablas = {r[0] for r in cursor.fetchall()}
            for entrada in inventario():
                tabla = entrada["table"]
                if tabla in tablas:
                    cursor.execute(
                        sql.SQL("SELECT * FROM {}").format(sql.Identifier(tabla))
                    )
                    columnas = [c.name for c in cursor.description]
                    datos[tabla] = [
                        dict(zip(columnas, fila)) for fila in cursor.fetchall()
                    ]
    return datos


def convertir_fecha(valor, campo):
    if valor in ("", None):
        if campo.null:
            return None
        raise ValidationError("Falta una fecha obligatoria en el legado.")
    try:
        dato = (
            valor if isinstance(valor, datetime) else datetime.fromisoformat(str(valor))
        )
    except ValueError:
        raise ValidationError(
            "Hay una fecha histórica ilegible; no se modificó el origen."
        )
    return timezone.make_aware(dato, tz.utc) if timezone.is_naive(dato) else dato


def importar(datos):
    entradas = {
        PUENTES.get(e["model"], e["model"]): e
        for e in inventario()
        if e["table"] in datos
    }
    modelos = {nombre: apps.get_model("asistencia", nombre) for nombre in entradas}
    if any(m._base_manager.exists() for m in modelos.values()):
        raise ValidationError(
            "El destino debe estar vacío. Migra e importa antes de cargar catálogos o crear cuentas."
        )
    dependencias = {
        n: {
            f.remote_field.model.__name__
            for f in m._meta.local_fields
            if f.remote_field and f.remote_field.model.__name__ in modelos
        }
        for n, m in modelos.items()
    }
    resumen = {}
    firmas = []
    with transaction.atomic():
        for nombre in TopologicalSorter(dependencias).static_order():
            modelo = modelos[nombre]
            entrada = entradas[nombre]
            columnas = {f["attname"]: f["column"] for f in entrada["fields"]}
            pk = next(f["column"] for f in entrada["fields"] if f["pk"])
            for fila in datos[entrada["table"]]:
                valores = {"id": fila[pk]}
                for campo in modelo._meta.local_fields:
                    if campo.primary_key or campo.generated:
                        continue
                    columna = columnas.get(campo.attname)
                    if columna is None or columna not in fila:
                        continue
                    valor = fila[columna]
                    if isinstance(campo, models.DateTimeField):
                        valor = convertir_fecha(valor, campo)
                    if isinstance(campo, models.BooleanField) and valor not in (
                        0,
                        1,
                        False,
                        True,
                    ):
                        raise ValidationError("Indicador histórico inválido.")
                    if isinstance(valor, memoryview):
                        valor = bytes(valor)
                    valores[campo.attname] = valor
                if nombre in ("Usuarios", "Asistentes") and not any(
                    valores.get(k)
                    for k in ("nombres", "apellido_paterno", "apellido_materno")
                ):
                    valores["nombres"] = valores.get("nombre", "")
                if nombre == "Asistencias" and not any(
                    valores.get(k)
                    for k in (
                        "nombres_registrados",
                        "apellido_paterno_registrado",
                        "apellido_materno_registrado",
                    )
                ):
                    valores["nombres_registrados"] = valores.get(
                        "nombre_registrado", ""
                    )
                for documento in getattr(modelo, "_documentos_relacionales", ()):
                    if documento in fila:
                        valor = fila[documento]
                        # Los prototipos usaban {} o null como definición vacía.
                        if documento == "campos_definicion_json" and valor in (
                            "{}",
                            "null",
                            "",
                            None,
                        ):
                            valor = "[]"
                        valores[documento] = valor or "{}"

                objeto = modelo(**valores)
                objeto.save(force_insert=True)
                guardado = modelo._base_manager.get(pk=objeto.pk)
                for atributo, original in valores.items():
                    if atributo in getattr(modelo, "_documentos_relacionales", ()):
                        continue
                    actual = getattr(guardado, atributo)
                    if isinstance(actual, memoryview):
                        actual = bytes(actual)
                    if actual != original:
                        raise ValidationError(
                            f"No coincide un valor importado en {modelo._meta.db_table}.{atributo}; se revierte la importación."
                        )
                for campo in modelo._meta.local_fields:
                    if isinstance(campo, models.BinaryField) and valores.get(
                        campo.name
                    ):
                        firmas.append(
                            (
                                modelo,
                                objeto.pk,
                                campo.name,
                                hashlib.sha256(bytes(valores[campo.name])).digest(),
                            )
                        )
            cantidad = modelo._base_manager.count()
            if cantidad != len(datos[entrada["table"]]):
                raise ValidationError("No coinciden los recuentos de la importación.")
            resumen[modelo._meta.db_table] = cantidad
        for modelo, pk, campo, digest in firmas:
            if (
                hashlib.sha256(
                    bytes(getattr(modelo._base_manager.get(pk=pk), campo))
                ).digest()
                != digest
            ):
                raise ValidationError(
                    "Una firma no coincide con el original; se revierte la importación."
                )
        Usuarios = apps.get_model("asistencia", "Usuarios")
        Estado = apps.get_model("asistencia", "ConfiguracionInicial")
        if Usuarios._base_manager.exists():
            estado, _ = Estado.objects.get_or_create(pk=1)
            if not estado.completada_en:
                estado.completada_en = timezone.now()
                estado.save(update_fields=["completada_en"])
        connection.check_constraints(
            table_names=[m._meta.db_table for m in modelos.values()]
        )
        marca, _ = Estado.objects.get_or_create(pk=1)
        marca.normalizada_en = timezone.now()
        marca.save(update_fields=["normalizada_en"])
        # Las PK importadas se conservan; la siguiente alta debe continuar tras el máximo.
        with connection.cursor() as cursor:
            for sql in connection.ops.sequence_reset_sql(
                no_style(), list(modelos.values())
            ):
                cursor.execute(sql)
    return resumen, len(firmas)
