"""Salida PDF adicional basada en Registro de ACTA General.docx del cliente."""
import io
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Image, Spacer, PageBreak
from reportlab.lib.utils import ImageReader
from .documentos import FORMATOS, construir_documento, fecha, seguro, recortar_firma
from .domain import fecha_chile, json_guardado
from datetime import datetime

ANCHO = letter[0] - 71 - 65


def datos_acta_general(sesion, incluir_firmas=True):
    # Reutiliza la lista y las firmas oficiales, incluido el anfitrión en primera posición.
    documento = construir_documento(sesion, incluir_firmas=incluir_firmas)
    valores = json_guardado(sesion.campos_valores_json, dict)
    contexto = getattr(sesion, 'contexto', None)
    programacion = getattr(sesion, 'programacion', None)
    inicio = sesion.fecha_inicio or (programacion.fecha_programada if programacion else None)
    temas = []
    for clave in ('temas_a_tratar', 'tema_o_asunto', 'tema', 'objetivo_de_la_reunion', 'objetivo_del_conversatorio'):
        valor = valores.get(clave, '')
        if isinstance(valor, str) and valor.strip() and valor.strip() not in temas:
            for linea in valor.splitlines():
                linea = linea.strip()
                if linea and linea not in temas: temas.append(linea)
    if not temas: temas = [sesion.nombre]
    observaciones = []
    for clave, etiqueta in (
        ('temas_tratados', 'Temas tratados'), ('observaciones_y_acuerdos', 'Observaciones y acuerdos'),
        ('acuerdos_y_compromisos', 'Acuerdos y compromisos'), ('responsables_y_fechas_limite', 'Responsables y fechas límite'),
        ('desarrollo_de_la_entrevista', 'Desarrollo de la entrevista'), ('minuta_de_reunion', 'Minuta de reunión'),
        ('metodologia_del_conversatorio', 'Metodología del conversatorio'), ('fecha_proxima_reunion', 'Próxima reunión'),
    ):
        if valores.get(clave): observaciones.append(etiqueta + ': ' + str(valores[clave]))
    subs = []
    for sub in sesion.subsesiones.select_related('anfitrion_previsto'):
        identidad = json_guardado(sub.datos_anfitrion_json, dict)
        subs.append({'nombre': sub.nombre,
            'anfitrion': identidad.get('nombre') or (sub.anfitrion_previsto.nombre if sub.anfitrion_previsto else 'Por confirmar'),
            'inicio': sub.fecha_inicio, 'cierre': sub.fecha_cierre,
            'firma': bytes(sub.firma_anfitrion) if incluir_firmas and sub.firma_anfitrion else None})
    return {**documento, 'valores': valores, 'inicio': inicio,
        'sede': contexto.sede.nombre if contexto else valores.get('sede', ''),
        'area': contexto.area.nombre if contexto else valores.get('area_o_tematica', ''),
        'temas': temas, 'observaciones': observaciones, 'subsesiones': subs}


def pdf_actas_generales(sesiones, incluir_firmas=True):
    salida = io.BytesIO()
    normal = ParagraphStyle('acta', fontName='Helvetica', fontSize=9, leading=12, spaceAfter=0, wordWrap='CJK')
    blanco = ParagraphStyle('banda', parent=normal, fontName='Helvetica-Bold', textColor=colors.white)
    titulo = ParagraphStyle('encabezado', parent=normal, fontName='Helvetica-Bold', fontSize=14, leading=18)
    contenido = []
    def texto(valor, estilo=normal):
        return Paragraph(escape(seguro(valor)).replace('\n', '<br/>'), estilo)
    def firma(datos):
        datos=recortar_firma(datos)
        reader=ImageReader(io.BytesIO(datos));w,h=reader.getSize();escala=min(90/w,32/h)
        return Image(io.BytesIO(datos),width=w*escala,height=h*escala,hAlign='CENTER')
    def tabla(filas, anchos, repetir=0, comandos=(), alturas=None):
        t=Table(filas,colWidths=[ANCHO*f for f in anchos],rowHeights=alturas,repeatRows=repetir,hAlign='LEFT',splitByRow=1,splitInRow=1)
        t.setStyle(TableStyle([
            ('GRID',(0,0),(-1,-1),.5,colors.black),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
            ('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),
            ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),*comandos]))
        contenido.append(t);contenido.append(Spacer(1,10))
    def banda(etiqueta):
        t=Table([[texto(etiqueta,blanco)]],colWidths=[ANCHO],hAlign='LEFT');t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,-1),colors.black),('LEFTPADDING',(0,0),(-1,-1),6),
            ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));t.keepWithNext=True;contenido.append(t)
    def hora(valor):
        return datetime.fromisoformat(fecha_chile(valor)).strftime('%H:%M') if valor else 'Por registrar'
    for indice,sesion in enumerate(sesiones):
        d=datos_acta_general(sesion,incluir_firmas=incluir_firmas)
        if indice:contenido.append(PageBreak())
        logo=Image(str(FORMATOS/'logo-acta-general.png'),width=115,height=29)
        titulo_tipo='Acta de evento' if d['subsesiones'] else sesion.plantilla.nombre
        tabla([[logo,[texto(titulo_tipo),texto(sesion.nombre,titulo),texto(d['area'])]]],[.33,.67])
        banda('INFORMACIÓN DEL ACTA')
        filas=[('Institución',d['valores'].get('institucion') or 'INACAP'),
            ('Sede/unidad de Casa Central',' / '.join(v for v in (d['sede'],d['area']) if v)),
            ('Actividad',sesion.nombre),
            ('Fecha y hora',fecha(d['inicio'])+' — Inicio: '+hora(sesion.fecha_inicio)+' — Término: '+hora(sesion.fecha_cierre)),
            ('Lugar',d['valores'].get('lugar') or d['valores'].get('lugar_de_uso') or '')]
        if sesion.estado=='PROGRAMADA':filas[3]=('Fecha y hora','Programada: '+fecha(d['inicio'])+' '+hora(d['inicio'])+' — Inicio real: por registrar')
        tabla([[texto(a),texto(b)] for a,b in filas],[.39,.61],comandos=[('BACKGROUND',(0,0),(0,-1),colors.HexColor('#bfbfbf'))])
        if d['subsesiones']:
            banda('ACTIVIDADES')
            tabla([[texto(sub['nombre']+' (Horario de '+hora(sub['inicio'])+' a '+hora(sub['cierre'])+' — Responsable: '+sub['anfitrion']+')')] for sub in d['subsesiones']],[1])
        banda('TEMAS A TRATAR')
        temas=list(d['temas'])
        tabla([[texto(str(i+1)),texto(temas[i] if i<len(temas) else '')] for i in range(max(4,len(temas)))],[.06,.94])
        # Encabezados repetidos; los renglones firmados crecen sin deformar la firma.
        filas=[[texto('PARTICIPANTES',blanco),'','','',''],[texto(v) for v in ('N°','Nombre participante','RUT\nparticipante','Cargo','Firma asistencia')]]
        alturas=[None,None]
        for i in range(max(50,len(d['asistentes']))):
            a=d['asistentes'][i] if i<len(d['asistentes']) else None
            imagen=d['firmas'].get(a.id) if a else None
            filas.append([texto(str(i+1)),texto(a.nombre_registrado if a else ''),texto(a.rut_registrado if a else ''),texto(a.cargo_registrado if a else ''),firma(imagen) if imagen else ''])
            alturas.append(None)
        tabla(filas,[.05,.35,.16,.20,.24],repetir=2,comandos=[('SPAN',(0,0),(-1,0)),('BACKGROUND',(0,0),(-1,0),colors.black),('BACKGROUND',(0,1),(-1,1),colors.HexColor('#bfbfbf'))])
        banda('OBSERVACIONES Y/O ACUERDOS')
        tabla([[texto('\n\n'.join(d['observaciones']) or 'Sin observaciones registradas.')]], [1])
        firmadas=[s for s in d['subsesiones'] if s['firma']]
        if firmadas:
            banda('FIRMAS DE ANFITRIONES DE ACTIVIDADES')
            tabla([[texto('Actividad'),texto('Anfitrión'),texto('Firma')]]+[[texto(s['nombre']),texto(s['anfitrion']),firma(s['firma'])] for s in firmadas],[.4,.36,.24],repetir=1)
        if sesion.subsesiones.filter(plantilla__isnull=False).exists():
            from .documentos import bloques_subsesiones
            contenido.append(PageBreak())
            for bloque in bloques_subsesiones(sesion,incluir_firmas):
                if bloque['tipo']=='pagina': contenido.append(PageBreak())
                elif bloque['tipo']=='titulo': banda(bloque['texto'])
                elif bloque['tipo']=='parrafo': contenido.extend([texto(bloque['texto']),Spacer(1,8)])
                else:
                    filas=[[firma(v['imagen']) if isinstance(v,dict) else texto(v) for v in fila] for fila in bloque['filas']]
                    tabla(filas,bloque['anchos'],repetir=1 if bloque['cabecera'] else 0)
    def pie(canvas,doc):
        canvas.saveState();canvas.drawImage(str(FORMATOS/'pie-acta-general.png'),0,0,width=letter[0],height=31,mask='auto')
        canvas.setFont('Helvetica',7);canvas.drawRightString(letter[0]-65,38,f'Página {doc.page}');canvas.restoreState()
    doc=SimpleDocTemplate(salida,pagesize=letter,leftMargin=71,rightMargin=65,topMargin=46,bottomMargin=53,title='Registro de acta general',author='INACAP')
    doc.build(contenido,onFirstPage=pie,onLaterPages=pie)
    return salida.getvalue()
