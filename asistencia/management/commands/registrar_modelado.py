"""Registro versionado de nombres físicos; nunca reutiliza un número REL retirado."""

import json
from pathlib import Path
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import UniqueConstraint


class Command(BaseCommand):
    help = "Actualiza o comprueba el diccionario del modelo conservando los identificadores REL."

    def add_arguments(self, parser):
        parser.add_argument("--comprobar", action="store_true")

    def handle(self, *args, **options):
        ruta = Path(settings.BASE_DIR) / "database/modelo_normativo.json"
        anterior = json.loads(ruta.read_text(encoding="utf-8"))
        historicas = anterior.get("relaciones_retiradas", []) + anterior.get(
            "relaciones", []
        )
        nombres = {(r["tabla"], r["columna"]): r["nombre"] for r in historicas}
        maximo = max([int(n[4:]) for n in nombres.values()] or [0])
        relaciones = []
        unicas = []
        tablas = []
        for modelo in sorted(
            apps.get_app_config("asistencia").get_models(),
            key=lambda m: m._meta.db_table,
        ):
            tabla = modelo._meta.db_table
            prefijo = modelo._meta.pk.column.split("_")[0]
            columnas = []
            for f in modelo._meta.local_fields:
                columnas.append(
                    {
                        "atributo": f.name,
                        "columna": f.column,
                        "tipo": f.get_internal_type(),
                        "pk": f.primary_key,
                        "nulo": f.null,
                    }
                )
                if f.remote_field:
                    clave = (tabla, f.column)
                    if clave not in nombres:
                        maximo += 1
                        nombres[clave] = f"REL_{maximo:03}"
                    relaciones.append(
                        {
                            "nombre": nombres[clave],
                            "tabla": tabla,
                            "columna": f.column,
                            "tabla_padre": f.target_field.model._meta.db_table,
                            "columna_padre": f.target_field.column,
                            "borrado": "RESTRICT",
                        }
                    )
                if f.unique and not f.primary_key:
                    unicas.append(
                        {
                            "tabla": tabla,
                            "nombre": "UK_" + prefijo.upper() + "_" + f.name.upper(),
                            "columnas": [f.column],
                        }
                    )
            for restriccion in modelo._meta.constraints:
                if isinstance(restriccion, UniqueConstraint):
                    unicas.append(
                        {
                            "tabla": tabla,
                            "nombre": restriccion.name,
                            "columnas": [
                                modelo._meta.get_field(k).column
                                for k in restriccion.fields
                            ],
                        }
                    )
            tablas.append(
                {
                    "modelo": modelo.__name__,
                    "tabla": tabla,
                    "prefijo": prefijo,
                    "columnas": columnas,
                }
            )
        vigentes = {(r["tabla"], r["columna"]) for r in relaciones}
        retiradas = {
            r["nombre"]: r
            for r in historicas
            if (r["tabla"], r["columna"]) not in vigentes
        }
        datos = {"tablas": tablas, "relaciones": relaciones, "unicas": unicas}
        if retiradas:
            datos["relaciones_retiradas"] = list(retiradas.values())
        if options["comprobar"]:
            if datos != anterior:
                raise CommandError(
                    "El diccionario difiere del modelo. Ejecuta registrar_modelado y revisa el cambio antes de migrar."
                )
            self.stdout.write(
                self.style.SUCCESS("Diccionario y registro REL sincronizados.")
            )
            return
        ruta.write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        lineas = [
            "# Relaciones del modelo de negocio",
            "",
            "Diagrama generado desde el diccionario físico. Cada tabla tiene una PK BIGINT propia. Las tablas técnicas de Django se documentan aparte.",
            "",
            "```mermaid",
            "erDiagram",
        ]
        for tabla in tablas:
            lineas.append("    " + tabla["tabla"] + " {")
            for campo in tabla["columnas"]:
                if campo["pk"]:
                    lineas.append("        bigint " + campo["columna"] + " PK")
                elif (tabla["tabla"], campo["columna"]) in vigentes:
                    lineas.append("        bigint " + campo["columna"] + " FK")
                elif "apellido" in campo["atributo"] or campo["atributo"] == "nombres":
                    lineas.append("        text " + campo["columna"])
            lineas.append("    }")
        modelos_por_tabla = {
            m._meta.db_table: m for m in apps.get_app_config("asistencia").get_models()
        }
        for r in relaciones:
            campo = next(
                f
                for f in modelos_por_tabla[r["tabla"]]._meta.local_fields
                if f.column == r["columna"]
            )
            izquierda = "|o" if campo.null else "||"
            derecha = "o|" if campo.one_to_one else "o{"
            lineas.append(
                f"    {r['tabla_padre']} {izquierda}--{derecha} {r['tabla']} : \"{r['nombre']}\""
            )
        lineas += [
            "```",
            "",
            "Las cardinalidades muestran nulabilidad y relaciones uno a uno; las restantes UK están en el diccionario. No hay borrados en cascada.",
        ]
        (Path(settings.BASE_DIR) / "docs/MODELO_RELACIONES.md").write_text(
            "\n".join(lineas) + "\n", encoding="utf-8"
        )
        self.stdout.write(
            f"Diccionario: {len(tablas)} tablas, {len(relaciones)} relaciones, {len(unicas)} UK. Diagrama actualizado."
        )
