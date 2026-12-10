from django.db import migrations, models

TABLAS = {
    'usuarios': ('nombre', ('nombres', 'apellido_paterno', 'apellido_materno')),
    'asistentes': ('nombre', ('nombres', 'apellido_paterno', 'apellido_materno')),
    'asistencias': ('nombre_registrado', ('nombres_registrados', 'apellido_paterno_registrado', 'apellido_materno_registrado')),
}


def ampliar_identidad(apps, schema_editor):
    conexion = schema_editor.connection
    quote = schema_editor.quote_name
    for tabla, (original, campos) in TABLAS.items():
        with conexion.cursor() as cursor:
            existentes = {c.name for c in conexion.introspection.get_table_description(cursor, tabla)}
            for campo in campos:
                if campo not in existentes:
                    cursor.execute(f"ALTER TABLE {quote(tabla)} ADD COLUMN {quote(campo)} TEXT NOT NULL DEFAULT ''")
            # No se infieren apellidos: el nombre histórico se conserva íntegro.
            cursor.execute(f"UPDATE {quote(tabla)} SET {quote(campos[0])} = {quote(original)} WHERE {quote(campos[0])} = '' AND {quote(campos[1])} = '' AND {quote(campos[2])} = ''")


class Migration(migrations.Migration):
    dependencies = [('asistencia', '0008_programacionsesion_contempla_subsesiones_subsesion')]
    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunPython(ampliar_identidad)],
            state_operations=[
                migrations.AddField(model_name=modelo, name=campo, field=models.TextField(default=''))
                for modelo, campos in (
                    ('usuarios', ('nombres','apellido_paterno','apellido_materno')),
                    ('asistentes', ('nombres','apellido_paterno','apellido_materno')),
                    ('asistencias', ('nombres_registrados','apellido_paterno_registrado','apellido_materno_registrado')),
                ) for campo in campos
            ],
        ),
    ]
