"""Audita el esquema físico de negocio contra el diccionario del cliente."""

import json
import re
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, models


class Command(BaseCommand):
    help = "Verifica PK BIGINT, prefijos, fechas nativas, UK y relaciones REL sin cascadas."

    def handle(self, *args, **options):
        registro = json.loads(
            (Path(settings.BASE_DIR) / "database/modelo_normativo.json").read_text(
                encoding="utf-8"
            )
        )
        relaciones = {
            (r["tabla"], r["columna"]): r["nombre"] for r in registro["relaciones"]
        }
        errores = []
        total_relaciones = 0
        prefijos = set()
        modelos = list(apps.get_app_config("asistencia").get_models())
        with connection.cursor() as cursor:
            for modelo in modelos:
                meta = modelo._meta
                tabla = meta.db_table
                prefijo = meta.pk.column.split("_")[0]
                if not re.fullmatch("[a-z]+(?:_[a-z]+)*", tabla):
                    errores.append(f"{tabla}: nombre de tabla inválido.")
                if not re.fullmatch("[a-z]{3}", prefijo) or prefijo in prefijos:
                    errores.append(f"{tabla}: prefijo inválido o repetido.")
                prefijos.add(prefijo)
                if (
                    meta.pk.remote_field
                    or meta.pk.column != prefijo + "_id"
                    or not isinstance(
                        meta.pk, (models.BigAutoField, models.BigIntegerField)
                    )
                ):
                    errores.append(f"{tabla}: PK no cumple BIGINT propio.")
                columnas = {
                    c.name: c
                    for c in connection.introspection.get_table_description(
                        cursor, tabla
                    )
                }
                restricciones = connection.introspection.get_constraints(cursor, tabla)
                pks = [
                    r["columns"] for r in restricciones.values() if r.get("primary_key")
                ]
                if pks != [[meta.pk.column]]:
                    errores.append(f"{tabla}: PK física distinta de la declarada.")
                ddl = ""
                if connection.vendor == "sqlite":
                    cursor.execute(
                        "SELECT sql FROM sqlite_master WHERE type='table' AND name=%s",
                        [tabla],
                    )
                    ddl = cursor.fetchone()[0]
                for unica in (u for u in registro["unicas"] if u["tabla"] == tabla):
                    actual = next(
                        (
                            r
                            for n, r in restricciones.items()
                            if n.upper() == unica["nombre"].upper()
                        ),
                        None,
                    )
                    if (
                        not actual
                        or not actual.get("unique")
                        or actual.get("columns") != unica["columnas"]
                    ):
                        errores.append(
                            f"{tabla}: falta o difiere la UK {unica['nombre']}."
                        )
                for campo in meta.local_fields:
                    if campo.column not in columnas:
                        errores.append(f"{tabla}.{campo.column}: falta columna.")
                        continue
                    tipo = connection.introspection.get_field_type(
                        columnas[campo.column].type_code, columnas[campo.column]
                    )
                    if (
                        campo.primary_key
                        and connection.vendor != "sqlite"
                        and tipo not in ("BigAutoField", "BigIntegerField")
                    ):
                        errores.append(f"{tabla}: PK física no es BIGINT ({tipo}).")
                    if campo.remote_field:
                        esperado = relaciones.get((tabla, campo.column))
                        total_relaciones += 1
                        if not esperado:
                            errores.append(
                                f"{tabla}.{campo.column}: relación sin registro REL."
                            )
                        # SQLite no expone los nombres de FK mediante introspección; se verifican en su DDL.
                        if connection.vendor == "sqlite":
                            patron = (
                                r'CONSTRAINT\s+["`\[]?'
                                + re.escape(esperado or "")
                                + r'["`\]]?\s+REFERENCES'
                            )
                            if not esperado or not re.search(
                                patron, ddl, re.IGNORECASE
                            ):
                                errores.append(
                                    f"{tabla}.{campo.column}: falta {esperado} en el DDL."
                                )
                        else:
                            if not esperado or not any(
                                n.upper() == esperado.upper() and c.get("foreign_key")
                                for n, c in restricciones.items()
                            ):
                                errores.append(
                                    f"{tabla}.{campo.column}: falta {esperado}."
                                )
                        objetivo = campo.target_field.column
                        if campo.column != objetivo and not campo.column.startswith(
                            objetivo + "_"
                        ):
                            errores.append(
                                f"{tabla}.{campo.column}: FK no conserva el nombre de destino."
                            )
                        if campo.remote_field.on_delete is not models.PROTECT:
                            errores.append(
                                f"{tabla}.{campo.column}: borrado no protegido."
                            )
                    elif not campo.column.startswith(prefijo + "_"):
                        errores.append(f"{tabla}.{campo.column}: falta prefijo.")
                    if (
                        isinstance(campo, models.DateTimeField)
                        and tipo != "DateTimeField"
                    ):
                        errores.append(f"{tabla}.{campo.column}: fecha no nativa.")
                    if isinstance(campo, models.DateField) and not isinstance(
                        campo, models.DateTimeField
                    ):
                        errores.append(f"{tabla}.{campo.column}: DATE no autorizado.")
                for nombre, restriccion in restricciones.items():
                    if (
                        restriccion.get("unique")
                        and not restriccion.get("primary_key")
                        and not nombre.upper().startswith("UK_" + prefijo.upper() + "_")
                    ):
                        errores.append(
                            f"{tabla}: clave única sin nomenclatura: {nombre}."
                        )
            if connection.vendor == "mysql":
                cursor.execute(
                    "SELECT TABLE_NAME,CONSTRAINT_NAME,DELETE_RULE,UPDATE_RULE FROM INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE()"
                )
                propias = {m._meta.db_table for m in modelos}
                for tabla, nombre, borrar, actualizar in cursor.fetchall():
                    if tabla in propias and (
                        "CASCADE" in (borrar, actualizar)
                        or "SET NULL" in (borrar, actualizar)
                    ):
                        errores.append(
                            f"{tabla}.{nombre}: acción automática no permitida."
                        )
        if errores:
            raise CommandError("\n".join(errores))
        self.stdout.write(
            self.style.SUCCESS(
                f"Modelado conforme: {len(modelos)} tablas de negocio, {total_relaciones} relaciones registradas; PK, FK, UK, prefijos y fechas verificados ({connection.vendor})."
            )
        )
        self.stdout.write(
            "Las tablas técnicas de Django (auth, sesiones, migraciones, caché) conservan el esquema del framework y se documentan separadamente."
        )
