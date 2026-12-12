"""Exportaciones imprimibles con selección explícita de firmas."""
from django.http import HttpResponse
from django.conf import settings
from django.views.decorators.http import require_GET
from .access import acceso
from .domain import ErrorFormulario
from .views import errores, obtener_sesion


@acceso()
@require_GET
@errores
def exportar(request, formato):
    if formato not in ('pdf', 'xlsx'):
        raise ErrorFormulario('Formato de exportación no disponible.', 404)
    opcion_acta = request.GET.get('acta_general', '0')
    opcion_firmas = request.GET.get('firmas', '1')
    if opcion_acta not in ('', '0', '1') or opcion_firmas not in ('0', '1'):
        raise ErrorFormulario('Las opciones de exportación no son válidas.')
    acta_general, incluir_firmas = opcion_acta == '1', opcion_firmas == '1'
    if acta_general and formato != 'pdf':
        raise ErrorFormulario('El registro de acta general está disponible solo en PDF.')
    try:
        ids = list(dict.fromkeys(int(v) for v in request.GET.get('sesiones', '').split(',') if v))
    except ValueError:
        raise ErrorFormulario('La selección de sesiones no es válida.')
    if not ids:
        raise ErrorFormulario('Selecciona al menos una sesión para exportar.')
    sesiones = [obtener_sesion(request, sid, accion='exportar') for sid in ids]
    if acta_general:
        from .acta_general import pdf_actas_generales
        contenido = pdf_actas_generales(sesiones, incluir_firmas=incluir_firmas)
    else:
        from .documentos import construir_documento, pdf_documentos, xlsx_documentos
        documentos = [construir_documento(s, incluir_firmas=incluir_firmas) for s in sesiones]
        contenido = pdf_documentos(documentos) if formato == 'pdf' else xlsx_documentos(documentos)
    if settings.MAX_EXPORT_BYTES and len(contenido) > settings.MAX_EXPORT_BYTES:
        raise ErrorFormulario('El documento supera el tamaño disponible en la demostración. Exporta una actividad por separado.', 413)
    tipo = 'application/pdf' if formato == 'pdf' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response = HttpResponse(contenido, content_type=tipo)
    nombre = 'registro-acta-general' if acta_general else 'registros-asistencia'
    sufijo = 'con-firmas' if incluir_firmas else 'sin-firmas'
    response['Content-Disposition'] = f'attachment; filename="{nombre}-{sufijo}.{formato}"'
    response['Cache-Control'] = 'private, no-store'
    return response


@acceso()
def exportar_administrador(request, formato):
    return exportar(request, formato)
