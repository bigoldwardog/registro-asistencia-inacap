import json
from pathlib import Path
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from .models import AccesoUsuario, AmbitoPermiso, AreaAcademica, ContextoSesion, SedeAcademica

MODOS = ('PERFIL', 'SELECCION', 'TODAS')


@transaction.atomic
def cargar_catalogo():
    datos = json.loads((Path(settings.BASE_DIR) / 'database/catalogo_organizacion.json').read_text(encoding='utf-8'))
    for clave, modelo, campo in (('sedes', SedeAcademica, 'sede'), ('areas', AreaAcademica, 'area')):
        for nombre in datos[clave]:
            consulta = Q(nombre__iexact=nombre)
            if clave == 'areas' and nombre == 'Energía':
                consulta |= Q(nombre__iexact='Electricidad, Electrónica y Telecomunicaciones') | Q(nombre__iexact='Energías Renovables y Eficiencia Energética')
            existentes = list(modelo.objects.filter(consulta).order_by('id'))
            existentes.sort(key=lambda x: (x.nombre.casefold() != nombre.casefold(), x.pk))
            principal = existentes[0] if existentes else modelo.objects.create(nombre=nombre)
            for duplicado in existentes[1:]:
                AccesoUsuario.objects.filter(**{campo: duplicado}).update(**{campo: principal})
                ContextoSesion.objects.filter(**{campo: duplicado}).update(**{campo: principal})
                for perfil in AccesoUsuario.objects.filter(**{clave: duplicado}):
                    getattr(perfil, clave).add(principal)
                    getattr(perfil, clave).remove(duplicado)
                for regla in AmbitoPermiso.objects.filter(**{clave: duplicado}):
                    getattr(regla, clave).add(principal)
                    getattr(regla, clave).remove(duplicado)
                duplicado.delete()
            if principal.nombre != nombre:
                principal.nombre = nombre
                principal.save(update_fields=['nombre'])


def perfil_usuario(usuario):
    if 'acceso_configurado' in usuario._state.fields_cache:
        return usuario._state.fields_cache['acceso_configurado']
    return AccesoUsuario.objects.select_related('sede', 'area').prefetch_related('sedes','areas').filter(usuario_id=usuario.id).first()


def ids_perfil(perfil, dimension):
    if not perfil: return []
    ids = [x.pk for x in getattr(perfil, dimension).all()]
    singular = 'sede' if dimension == 'sedes' else 'area'
    anterior = getattr(perfil, singular + '_id')
    return ids or ([anterior] if anterior else [])


def datos_perfil(usuario):
    perfil = perfil_usuario(usuario)
    sedes = list(perfil.sedes.all()) if perfil else []
    areas = list(perfil.areas.all()) if perfil else []
    if not sedes and perfil and perfil.sede_id: sedes = [perfil.sede]
    if not areas and perfil and perfil.area_id: areas = [perfil.area]
    sedes.sort(key=lambda x:x.nombre); areas.sort(key=lambda x:x.nombre)
    return {'sede_id': sedes[0].pk if sedes else None, 'area_id': areas[0].pk if areas else None,
            'sedes_ids': [x.pk for x in sedes], 'areas_ids': [x.pk for x in areas],
            'sedes': [{'id': x.pk, 'nombre': x.nombre} for x in sedes],
            'areas': [{'id': x.pk, 'nombre': x.nombre} for x in areas],
            'sede': ', '.join(x.nombre for x in sedes) or 'Sin sede asignada',
            'area': ', '.join(x.nombre for x in areas) or 'Sin área asignada'}


def elegir_perfiles(datos):
    grupos = []
    for plural, singular, modelo in [('sedes','sede',SedeAcademica),('areas','area',AreaAcademica)]:
        valores = datos.getlist(plural) if plural in datos else [datos.get(singular)]
        try:
            ids = {int(x) for x in valores}
        except (ValueError, TypeError):
            raise ValidationError('Selecciona una sede y un área académica válidas. Puedes agregar más de una.')
        opciones = list(modelo.objects.filter(pk__in=ids).order_by('nombre'))
        if not ids or len(opciones) != len(ids):
            raise ValidationError('Selecciona una sede y un área académica válidas. Puedes agregar más de una.')
        grupos.append(opciones)
    return tuple(grupos)


def elegir_perfil(datos):
    sedes, areas = elegir_perfiles(datos)
    return sedes[0], areas[0]


@transaction.atomic
def guardar_perfil(perfil, sedes, areas):
    AccesoUsuario.objects.select_for_update().get(pk=perfil.pk)
    perfil.sede, perfil.area = sedes[0], areas[0]
    perfil.save(update_fields=['sede','area'])
    perfil.sedes.set(sedes)
    perfil.areas.set(areas)


def pertenece_contexto(usuario, sede_id, area_id):
    perfil = perfil_usuario(usuario)
    return sede_id in ids_perfil(perfil,'sedes') and area_id in ids_perfil(perfil,'areas')


def filtro_organizacion(usuario, accion):
    perfil = perfil_usuario(usuario)
    if perfil and (perfil.superusuario or perfil.rol.superusuario):
        return Q()
    regla = AmbitoPermiso.objects.filter(rol_id=perfil.rol_id, accion=accion).first() if perfil else None
    if regla is None:
        return Q(contexto__sede_id__in=ids_perfil(perfil,'sedes'), contexto__area_id__in=ids_perfil(perfil,'areas'))
    filtro = Q()
    for dimension in ('sedes', 'areas'):
        singular = 'sede' if dimension == 'sedes' else 'area'
        modo = getattr(regla, 'modo_' + dimension)
        campo = 'contexto__' + singular + '_id'
        if modo == 'PERFIL':
            filtro &= Q(**{campo + '__in': ids_perfil(perfil, dimension)})
        elif modo == 'SELECCION':
            filtro &= Q(**{campo + '__in': getattr(regla, dimension).values('id')})
    return filtro


def permite_contexto(usuario, accion, sede_id, area_id):
    perfil = perfil_usuario(usuario)
    if perfil and (perfil.superusuario or perfil.rol.superusuario):
        return True
    regla = AmbitoPermiso.objects.filter(rol_id=perfil.rol_id, accion=accion).first() if perfil else None
    if regla is None:
        return pertenece_contexto(usuario, sede_id, area_id)
    for dimension, singular, valor in (('sedes', 'sede', sede_id), ('areas', 'area', area_id)):
        modo = getattr(regla, 'modo_' + dimension)
        if modo == 'PERFIL' and valor not in ids_perfil(perfil, dimension):
            return False
        if modo == 'SELECCION' and not getattr(regla, dimension).filter(pk=valor).exists():
            return False
    return True


def guardar_ambitos(rol, datos, acciones):
    comun = 'sedes_modo' in datos or 'areas_modo' in datos
    for accion, etiqueta in acciones:
        prefijo = '' if comun else accion + '_'
        etiqueta = 'Sedes y áreas permitidas' if comun else etiqueta
        modos = {dimension: datos.get(prefijo + dimension + '_modo', 'PERFIL')
                 for dimension in ('sedes', 'areas')}
        if any(modo not in MODOS for modo in modos.values()):
            raise ValidationError({prefijo+'sedes_modo': f'{etiqueta}: selecciona un ámbito válido para sedes y áreas.'})
        regla, _ = AmbitoPermiso.objects.get_or_create(rol=rol, accion=accion)
        for dimension, modelo in (('sedes', SedeAcademica), ('areas', AreaAcademica)):
            valores = datos.getlist(prefijo + dimension)
            try:
                ids = {int(valor) for valor in valores}
            except (ValueError, TypeError):
                raise ValidationError({prefijo+dimension+'_modo': f'{etiqueta}: selecciona {dimension} del catálogo.'})
            opciones = modelo.objects.filter(pk__in=ids)
            if opciones.count() != len(ids):
                raise ValidationError({prefijo+dimension+'_modo': f'{etiqueta}: hay {dimension} seleccionadas que ya no existen.'})
            if modos[dimension] == 'SELECCION' and not ids:
                raise ValidationError({prefijo+dimension+'_modo': f'{etiqueta}: selecciona al menos '+('una sede' if dimension=='sedes' else 'un área')+' en Sedes y áreas autorizadas.'})
            setattr(regla, 'modo_' + dimension, modos[dimension])
            getattr(regla, dimension).set(opciones if modos[dimension] == 'SELECCION' else [])
        regla.save()


def serializar_ambitos(rol):
    reglas = rol.ambitos.all()
    if 'ambitos' not in getattr(rol,'_prefetched_objects_cache',{}): reglas=reglas.prefetch_related('sedes','areas')
    return {regla.accion: {'sedes_modo': regla.modo_sedes, 'areas_modo': regla.modo_areas,
                          'sedes': sorted(x.pk for x in regla.sedes.all()),
                          'areas': sorted(x.pk for x in regla.areas.all())}
            for regla in reglas}



def ambito_comun(rol):
    reglas = list(serializar_ambitos(rol).values())
    defecto = {'sedes_modo':'PERFIL','areas_modo':'PERFIL','sedes':[],'areas':[]}
    if not reglas: return {**defecto, 'requiere_revision':False}
    primera = reglas[0]
    iguales = all(r == primera for r in reglas)
    return {**(primera if iguales else defecto), 'requiere_revision':not iguales}


def seleccion_publicada(datos, plural, singular):
    valores = datos.getlist(plural) if plural in datos else datos.getlist(singular)
    return [int(v) for v in valores if str(v).isdigit()]
