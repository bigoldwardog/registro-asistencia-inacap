"""SQLite reconstruye tablas al añadir restricciones; conservar nombres REL al hacerlo."""

from django.db import migrations


def reparar_nombres(apps, schema_editor):
    if schema_editor.connection.vendor != "sqlite":
        return
    from config.db.nombres import relacion

    modelos = [m for m in apps.get_models() if m._meta.app_label == "asistencia"]
    with schema_editor.connection.cursor() as cursor:
        for modelo in modelos:
            nombres = [
                relacion(modelo, f) for f in modelo._meta.local_fields if f.remote_field
            ]
            cursor.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=%s",
                [modelo._meta.db_table],
            )
            fila = cursor.fetchone()
            if fila and any(
                nombre and 'CONSTRAINT "' + nombre + '"' not in fila[0]
                for nombre in nombres
            ):
                # Operación nativa del backend SQLite de Django 5.2, fijado y probado.
                schema_editor._remake_table(modelo)


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("asistencia", "0001_modelo_normalizado")]
    operations = [
        migrations.RunPython(reparar_nombres, migrations.RunPython.noop, atomic=False)
    ]
