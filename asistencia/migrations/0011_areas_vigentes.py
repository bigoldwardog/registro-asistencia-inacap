from django.db import migrations


def consolidar_areas(apps, schema_editor):
    alias = schema_editor.connection.alias
    Area = apps.get_model('asistencia', 'AreaAcademica')
    Perfil = apps.get_model('asistencia', 'AccesoUsuario')
    Contexto = apps.get_model('asistencia', 'ContextoSesion')
    Regla = apps.get_model('asistencia', 'AmbitoPermiso')
    destino, _ = Area.objects.using(alias).get_or_create(nombre='Energía')
    for nombre in ('Electricidad, Electrónica y Telecomunicaciones', 'Energías Renovables y Eficiencia Energética'):
        for anterior in Area.objects.using(alias).filter(nombre__iexact=nombre):
            Perfil.objects.using(alias).filter(area_id=anterior.pk).update(area_id=destino.pk)
            Contexto.objects.using(alias).filter(area_id=anterior.pk).update(area_id=destino.pk)
            for modelo in (Perfil, Regla):
                for objeto in modelo.objects.using(alias).filter(areas=anterior):
                    objeto.areas.add(destino)
            anterior.delete(using=alias)


class Migration(migrations.Migration):
    dependencies = [('asistencia', '0010_perfiles_sedes_areas_multiples')]
    operations = [migrations.RunPython(consolidar_areas, migrations.RunPython.noop)]
