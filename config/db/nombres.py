"""Nombres físicos estables de las restricciones del modelo de negocio."""

import json, re
from pathlib import Path


def relacion(model, field):
    ruta = Path(__file__).resolve().parents[2] / "database/modelo_normativo.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    tabla = model._meta.db_table.removeprefix("new__")
    return next(
        (
            r["nombre"]
            for r in datos.get("relaciones", []) + datos.get("relaciones_retiradas", [])
            if r["tabla"] == tabla and r["columna"] == field.column
        ),
        None,
    )


class NombresNormativos:
    def column_sql(self, model, field, include_default=False):
        sql, params = super().column_sql(model, field, include_default)
        if (
            sql
            and model._meta.app_label == "asistencia"
            and field.unique
            and not field.primary_key
        ):
            sql = re.sub(r"\bUNIQUE\b", "", sql).strip()
            prefijo = model._meta.pk.column.split("_")[0].upper()
            nombre = "UK_" + prefijo + "_" + field.name.upper()
            self.deferred_sql.append(
                self._create_unique_sql(model, [field], name=nombre)
            )
        return sql, params

    def _fk_constraint_name(self, model, field, suffix):
        nombre = relacion(model, field)
        return (
            self.quote_name(nombre)
            if nombre
            else super()._fk_constraint_name(model, field, suffix)
        )

    def _create_fk_sql(self, model, field, suffix):
        sql = super()._create_fk_sql(model, field, suffix)
        nombre = relacion(model, field)
        if nombre:
            sql.parts["name"] = self.quote_name(nombre)
        return sql

    def table_sql(self, model):
        sql, params = super().table_sql(model)
        if self.connection.vendor == "sqlite" and model._meta.app_label == "asistencia":
            for field in model._meta.local_fields:
                if not field.remote_field:
                    continue
                nombre = relacion(model, field)
                if nombre:
                    patron = (
                        r"("
                        + re.escape(self.quote_name(field.column))
                        + r"[^,]*?) REFERENCES "
                    )
                    sql = re.sub(
                        patron,
                        lambda m: m[1]
                        + " CONSTRAINT "
                        + self.quote_name(nombre)
                        + " REFERENCES ",
                        sql,
                        count=1,
                    )
        return sql, params
