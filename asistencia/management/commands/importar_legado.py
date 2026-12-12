import os
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from asistencia.legado import (
    leer_sqlite,
    leer_conexion_actual,
    leer_postgresql,
    importar,
)


class Command(BaseCommand):
    help = "Copia el modelo anterior a tablas normalizadas vacías, conservando IDs y comprobando las firmas. No modifica el origen."

    def add_arguments(self, parser):
        grupo = parser.add_mutually_exclusive_group(required=True)
        grupo.add_argument("--sqlite")
        grupo.add_argument("--misma-base", action="store_true")
        grupo.add_argument(
            "--postgres-env",
            metavar="VARIABLE",
            help="Nombre de la variable privada con la URL PostgreSQL de origen.",
        )

    def handle(self, *args, **options):
        try:
            if options["sqlite"]:
                datos = leer_sqlite(options["sqlite"])
            elif options["postgres_env"]:
                url = os.environ.get(options["postgres_env"])
                if not url:
                    raise ValidationError(
                        "No está definida la variable privada de origen."
                    )
                datos = leer_postgresql(url)
            else:
                datos = leer_conexion_actual()
            if not datos:
                raise ValidationError("No se encontraron tablas del modelo anterior.")
            resumen, firmas = importar(datos)
        except Exception as error:
            if isinstance(error, ValidationError):
                mensaje = " ".join(error.messages)
            else:
                mensaje = "Fallo de lectura o de integridad; no se modificó el origen y se revirtieron los datos del destino."
            raise CommandError(mensaje) from None
        self.stdout.write(
            self.style.SUCCESS(
                f"Importación verificada: {len(resumen)} tablas; {firmas} imágenes originales comprobadas."
            )
        )
