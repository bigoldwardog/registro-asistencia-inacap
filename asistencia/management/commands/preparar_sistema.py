from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from contextlib import closing


class Command(BaseCommand):
    help = (
        "Prepara el modelo normalizado e importa el legado antes de cargar catálogos."
    )

    def handle(self, *args, **options):
        from asistencia.legado import leer_conexion_actual, importar
        from asistencia.models import Usuarios, ConfiguracionInicial

        legado = leer_conexion_actual()
        hay_legado = any(legado.values())
        tablas = set(connection.introspection.table_names())
        nuevo = Usuarios._meta.db_table in tablas and Usuarios.objects.exists()
        if ConfiguracionInicial._meta.db_table in tablas:
            with connection.cursor() as cursor:
                columnas = {
                    c.name
                    for c in connection.introspection.get_table_description(
                        cursor, ConfiguracionInicial._meta.db_table
                    )
                }
            if (
                "cin_normalizada_en" in columnas
                and ConfiguracionInicial.objects.filter(
                    pk=1, normalizada_en__isnull=False
                ).exists()
            ):
                nuevo = True
        # Nunca ocultar cuentas históricas tras una instalación aparentemente vacía.
        if hay_legado and not nuevo and connection.vendor == "sqlite":
            import sqlite3
            from datetime import datetime
            from pathlib import Path

            ruta = Path(connection.settings_dict["NAME"])
            if ruta.is_file():
                respaldo = ruta.with_name(
                    ruta.stem
                    + "-antes-normalizacion-"
                    + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                    + ".db"
                )
                with closing(sqlite3.connect(ruta)) as origen, closing(
                    sqlite3.connect(respaldo)
                ) as destino:
                    origen.backup(destino)
                self.stdout.write(
                    "Respaldo SQLite creado antes de modificar el esquema."
                )
        call_command("migrate", interactive=False, verbosity=0)
        if hay_legado and not nuevo:
            from django.core.exceptions import ValidationError

            try:
                resumen, firmas = importar(legado)
            except ValidationError as exc:
                raise CommandError(
                    "Importación detenida. El origen permanece intacto. "
                    + " ".join(exc.messages)
                ) from exc
            self.stdout.write(
                f"Legado importado: {sum(resumen.values())} registros; {firmas} firmas verificadas."
            )
        call_command("createcachetable", "asistencia_cache", verbosity=0)
        call_command("cargar_plantillas")
        from asistencia.organizacion import cargar_catalogo
        from asistencia.permissions import migrar_cuentas

        cargar_catalogo()
        migrar_cuentas()
        from django.utils import timezone

        estado, _ = ConfiguracionInicial.objects.get_or_create(pk=1)
        if not estado.normalizada_en:
            estado.normalizada_en = timezone.now()
            estado.save(update_fields=["normalizada_en"])
        self.stdout.write(
            self.style.SUCCESS(
                "Sistema preparado. No se cargaron sesiones ni personas de prueba."
            )
        )
