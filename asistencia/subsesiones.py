"""Subsesiones consecutivas con asistencia compartida de la actividad principal."""
from .identidad import identidad_de
import json
from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods, require_POST
from django.utils import timezone
from .access import acceso
from .domain import ErrorFormulario, fecha_chile, normalizar_rut, validar_png, json_guardado, EPP, PANOL
from .models import SubSesion, Usuarios, ProgramacionSesion, PlantillasSesion, FirmaSubSesion, Asistencias, Firmas
from .organizacion import pertenece_contexto
from .views import errores, cuerpo, obtener_sesion, auditar, validar_campos

MAX_SUBSESIONES = 30


def serializar(sub):
    return dict(id=sub.pk,nombre=sub.nombre,orden=sub.orden,estado=sub.estado,
        plantilla_id=sub.plantilla_id, plantilla=sub.plantilla.nombre if sub.plantilla_id else '',
        campos=json_guardado(sub.campos_json,dict), requiere_confirmacion=bool(sub.plantilla_id and sub.plantilla.nombre==EPP),
        recepciones=sub.confirmaciones.filter(tipo='RECEPCION').count(),
        devoluciones=sub.confirmaciones.filter(tipo='DEVOLUCION').count(),
        anfitrion_previsto_id=sub.anfitrion_previsto_id,
        anfitrion_previsto=sub.anfitrion_previsto.nombre if sub.anfitrion_previsto else '',
        anfitrion_id=sub.anfitrion_id,
        anfitrion=json_guardado(sub.datos_anfitrion_json,dict).get('nombre','Por confirmar al iniciar'),
        fecha_inicio=fecha_chile(sub.fecha_inicio),fecha_cierre=fecha_chile(sub.fecha_cierre),
        firma_anfitrion_registrada=bool(sub.fecha_inicio))


def lista(sesion):
    return [serializar(s) for s in sesion.subsesiones.select_related('anfitrion','anfitrion_previsto','plantilla').defer('firma_anfitrion')]


def validar_datos(datos, sede_id, area_id):
    if not isinstance(datos,dict): raise ErrorFormulario('Cada subsesión debe incluir su nombre y anfitrión previsto opcional.')
    nombre=datos.get('nombre','')
    if not isinstance(nombre,str) or not nombre.strip() or len(nombre)>200:
        raise ErrorFormulario('Cada subsesión necesita un nombre de hasta 200 caracteres.')
    identificador=datos.get('anfitrion_previsto_id')
    previsto=None
    if identificador not in (None,''):
        try: previsto=Usuarios.objects.get(pk=int(str(identificador)),activo=1)
        except (ValueError,TypeError,Usuarios.DoesNotExist): raise ErrorFormulario('Selecciona un anfitrión previsto válido para la subsesión.')
        if not pertenece_contexto(previsto,sede_id,area_id):
            raise ErrorFormulario('El anfitrión de la subsesión debe pertenecer a la sede y área de la actividad principal.')
    plantilla = None
    identificador_plantilla = datos.get('plantilla_id')
    campos = datos.get('campos', {})
    if identificador_plantilla not in (None, ''):
        try: plantilla = PlantillasSesion.objects.get(pk=int(str(identificador_plantilla)), activa=1, nombre__in=[EPP,PANOL])
        except (ValueError,TypeError,PlantillasSesion.DoesNotExist): raise ErrorFormulario('Selecciona una plantilla de EPP o pañol válida para la subsesión.')
        from .catalogo_plantillas import campos_por_etapa
        definicion = campos_por_etapa(list(plantilla.camposplantilla_set.order_by('orden','id').values('nombre','etiqueta','tipo','obligatorio','orden')))
        campos = validar_campos(definicion, campos, True)
    elif campos:
        raise ErrorFormulario('Selecciona una plantilla antes de guardar sus campos.')
    return {'nombre':nombre.strip(),'anfitrion_previsto':previsto,'plantilla':plantilla,'campos_json':json.dumps(campos,ensure_ascii=False)}


def validar_creacion(datos, sede_id, area_id):
    incluye=datos.get('contempla_subsesiones',False)
    filas=datos.get('subsesiones',[])
    if not isinstance(incluye,bool) or not isinstance(filas,list):
        raise ErrorFormulario('Indica si la actividad contempla subsesiones y una lista válida.')
    if not incluye:
        if filas: raise ErrorFormulario('Activa la opción de subsesiones antes de añadirlas.')
        return []
    if not 1<=len(filas)<=MAX_SUBSESIONES:
        raise ErrorFormulario(f'Agrega entre 1 y {MAX_SUBSESIONES} subsesiones.')
    return [validar_datos(fila,sede_id,area_id) for fila in filas]


def modificar_permitido(sesion):
    if sesion.estado=='CERRADA': raise ErrorFormulario('La actividad principal está cerrada.',409)


def obtener_sub(sesion,identificador):
    try: return sesion.subsesiones.select_for_update().get(pk=identificador)
    except SubSesion.DoesNotExist: raise ErrorFormulario('La subsesión no pertenece a esta actividad.',404)


@acceso(permiso='crear')
@require_POST
@errores
def agregar(request,sesion_id):
    datos=cuerpo(request)
    with transaction.atomic():
        sesion=obtener_sesion(request,sesion_id,lock=True,accion='crear')
        modificar_permitido(sesion)
        if sesion.subsesiones.count()>=MAX_SUBSESIONES: raise ErrorFormulario('Se alcanzó el máximo de 30 subsesiones.')
        if not hasattr(sesion,'programacion'): raise ErrorFormulario('Esta actividad antigua no admite programación de subsesiones.',409)
        valores=validar_datos(datos,sesion.contexto.sede_id,sesion.contexto.area_id)
        orden=(SubSesion.todos.filter(sesion=sesion).aggregate(maximo=Max('orden'))['maximo'] or 0)+1
        sub=SubSesion.objects.create(sesion=sesion,orden=orden,creador=request.actor,**valores)
        ProgramacionSesion.objects.filter(sesion=sesion).update(contempla_subsesiones=True)
        auditar(request,'AGREGAR_SUBSESION','sesion',sesion.pk,despues=serializar(sub))
    return JsonResponse(serializar(sub),status=201)


@acceso(permiso='crear')
@require_http_methods(['PATCH','DELETE'])
@errores
def editar(request,sesion_id,subsesion_id):
    with transaction.atomic():
        sesion=obtener_sesion(request,sesion_id,lock=True,accion='crear')
        modificar_permitido(sesion)
        sub=obtener_sub(sesion,subsesion_id)
        if sub.estado!='PROGRAMADA': raise ErrorFormulario('Una subsesión iniciada conserva sus datos y no se puede eliminar.',409)
        antes=serializar(sub)
        if request.method=='DELETE':
            sub.activo=False
            sub.save(update_fields=['activo'])
            if not sesion.subsesiones.exists(): ProgramacionSesion.objects.filter(sesion=sesion).update(contempla_subsesiones=False)
            auditar(request,'ELIMINAR_SUBSESION','sesion',sesion.pk,antes=antes)
            return JsonResponse({'mensaje':'Subsesión eliminada.'})
        valores=validar_datos(cuerpo(request),sesion.contexto.sede_id,sesion.contexto.area_id)
        for key,value in valores.items(): setattr(sub,key,value)
        sub.save(update_fields=['nombre','anfitrion_previsto','plantilla','campos_json'])
        auditar(request,'EDITAR_SUBSESION','sesion',sesion.pk,antes=antes,despues=serializar(sub))
    return JsonResponse(serializar(sub))


@acceso(permiso='crear')
@require_POST
@errores
def iniciar(request,sesion_id,subsesion_id):
    datos=cuerpo(request)
    with transaction.atomic():
        sesion=obtener_sesion(request,sesion_id,lock=True,accion='crear')
        if sesion.estado!='ABIERTA': raise ErrorFormulario('Primero inicia la actividad principal con la firma de su anfitrión.',409)
        sub=obtener_sub(sesion,subsesion_id)
        if sub.estado!='PROGRAMADA': raise ErrorFormulario('La subsesión ya inició. No se reemplazó su firma.',409)
        if sesion.subsesiones.filter(orden__lt=sub.orden).exclude(estado='CERRADA').exists():
            raise ErrorFormulario('Inicia y cierra primero las subsesiones anteriores, o elimina las que no se realizarán.',409)
        if sesion.subsesiones.filter(estado='ABIERTA').exists(): raise ErrorFormulario('Cierra la subsesión en curso antes de iniciar la siguiente.',409)
        try: anfitrion=Usuarios.objects.get(pk=int(str(datos.get('anfitrion_id'))),activo=1)
        except (ValueError,TypeError,Usuarios.DoesNotExist): raise ErrorFormulario('Selecciona el anfitrión presente.')
        if not pertenece_contexto(anfitrion,sesion.contexto.sede_id,sesion.contexto.area_id):
            raise ErrorFormulario('El anfitrión debe pertenecer a la sede y área de la actividad principal.')
        if not isinstance(datos.get('rut'),str): raise ErrorFormulario('Indica un RUT válido para el anfitrión.')
        rut=normalizar_rut(datos['rut'])
        firma=validar_png(datos.get('firma'))
        sub.anfitrion=anfitrion; sub.iniciada_por=request.actor; sub.fecha_inicio=timezone.now()
        sub.firma_anfitrion=firma; sub.estado='ABIERTA'
        sub.datos_anfitrion_json=json.dumps({'nombre':anfitrion.nombre,**identidad_de(anfitrion),'correo':anfitrion.correo,'telefono':anfitrion.telefono,'rut':rut},ensure_ascii=False)
        sub.save()
        auditar(request,'INICIAR_SUBSESION','sesion',sesion.pk,despues=serializar(sub))
    return JsonResponse(serializar(sub))


@acceso(permiso='cerrar')
@require_POST
@errores
def cerrar(request,sesion_id,subsesion_id):
    with transaction.atomic():
        sesion=obtener_sesion(request,sesion_id,lock=True,accion='cerrar')
        sub=obtener_sub(sesion,subsesion_id)
        if sub.estado=='CERRADA': return JsonResponse(serializar(sub))
        if sesion.estado!='ABIERTA' or sub.estado!='ABIERTA': raise ErrorFormulario('La subsesión no está en curso.',409)
        sub.estado='CERRADA'; sub.fecha_cierre=timezone.now(); sub.cerrada_por=request.actor
        sub.save(update_fields=['estado','fecha_cierre','cerrada_por'])
        auditar(request,'CERRAR_SUBSESION','sesion',sesion.pk,despues=serializar(sub))
    return JsonResponse(serializar(sub))


def confirmaciones_dispositivo(sesion, asistencia):
    if not asistencia or asistencia.estado != 'FIRMADO': return []
    filas = []
    for sub in sesion.subsesiones.filter(plantilla__nombre=EPP).select_related('plantilla'):
        firmas = {f.tipo:fecha_chile(f.fecha_creacion) for f in sub.confirmaciones.filter(asistencia=asistencia).defer('imagen')}
        filas.append({'id':sub.pk,'nombre':sub.nombre,'plantilla':sub.plantilla.nombre,'estado':sub.estado,
            'campos':json_guardado(sub.campos_json,dict),
            'recepcion':firmas.get('RECEPCION',''),'devolucion':firmas.get('DEVOLUCION',''),
            'puede_firmar':sesion.estado=='ABIERTA' and sub.estado=='ABIERTA'})
    return filas


@require_POST
@errores
def firmar_participante(request, token, subsesion_id):
    import uuid
    datos = cuerpo(request)
    try: registro = str(uuid.UUID(datos.get('registro_token','')))
    except (ValueError,TypeError,AttributeError): raise ErrorFormulario('No se reconoce el registro de este dispositivo.')
    tipo = datos.get('tipo')
    if tipo != 'DEVOLUCION': raise ErrorFormulario('Esta plantilla solo solicita una firma adicional de devolución.')
    imagen = validar_png(datos.get('firma'))
    with transaction.atomic():
        sesion = obtener_sesion(token=token,lock=True)
        sub = obtener_sub(sesion,subsesion_id)
        if not sub.plantilla_id or sub.plantilla.nombre!=EPP: raise ErrorFormulario('Esta subsesión no solicita una firma adicional del participante.')
        asistencia = Asistencias.objects.select_for_update().filter(sesion=sesion,registro_token=registro).first()
        if not asistencia: raise ErrorFormulario('No se encontró tu asistencia en esta actividad.',404)
        if asistencia.estado != 'FIRMADO' or not Firmas.objects.filter(asistencia=asistencia).exists():
            raise ErrorFormulario('Primero firma tu asistencia a la actividad principal.',409)
        previa = FirmaSubSesion.objects.filter(subsesion=sub,asistencia=asistencia,tipo=tipo).first()
        if previa:
            if bytes(previa.imagen) != imagen: raise ErrorFormulario('Esta confirmación ya está firmada y no se puede reemplazar.',409)
            return JsonResponse({'confirmaciones':confirmaciones_dispositivo(sesion,asistencia)})
        if sesion.estado != 'ABIERTA' or sub.estado != 'ABIERTA': raise ErrorFormulario('La subsesión no está en curso y no admite nuevas firmas.',409)
        FirmaSubSesion.objects.create(subsesion=sub,asistencia=asistencia,tipo=tipo,imagen=imagen)
        auditar(request,'FIRMAR_SUBSESION_'+tipo,'asistencia',asistencia.pk,despues={'sesion_id':sesion.pk,'subsesion_id':sub.pk})
    return JsonResponse({'confirmaciones':confirmaciones_dispositivo(sesion,asistencia)},status=201)


@acceso(permiso='observaciones')
@require_POST
@errores
def desarrollo(request,sesion_id,subsesion_id):
    datos=cuerpo(request)
    with transaction.atomic():
        sesion=obtener_sesion(request,sesion_id,lock=True,accion='observaciones')
        sub=obtener_sub(sesion,subsesion_id)
        if not sub.plantilla_id: raise ErrorFormulario('Esta subsesión no tiene campos de desarrollo.')
        from .catalogo_plantillas import campos_por_etapa
        definicion=[c for c in campos_por_etapa(list(sub.plantilla.camposplantilla_set.values('nombre','etiqueta','tipo','obligatorio'))) if c['etapa']=='desarrollo']
        nuevos=validar_campos(definicion,datos.get('campos',{}))
        antes=json_guardado(sub.campos_json,dict)
        sub.campos_json=json.dumps({**antes,**nuevos},ensure_ascii=False)
        sub.save(update_fields=['campos_json'])
        auditar(request,'DESARROLLO_SUBSESION','sesion',sesion.pk,antes=antes,despues={'subsesion_id':sub.pk,'campos':json_guardado(sub.campos_json,dict)})
    return JsonResponse(serializar(sub))
