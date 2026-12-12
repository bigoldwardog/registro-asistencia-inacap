from django.views.decorators.cache import never_cache
from django.db import IntegrityError
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST, require_http_methods
from django.views.decorators.debug import sensitive_post_parameters
from django.db import transaction
from .access import acceso, cuenta_configurada, firma_credencial
from .identidad import validar_identidad, nombre_completo
from django.conf import settings
from django.middleware.csrf import rotate_token
import hashlib
from .models import Usuarios, AccesoUsuario, RolAcceso
from .permissions import migrar_cuentas
from .views import auditar
from .organizacion import (elegir_perfiles, guardar_perfil, guardar_ambitos, datos_perfil, ambito_comun,
                           serializar_ambitos, seleccion_publicada)
from .models import AreaAcademica, SedeAcademica


def password_valida(password):
    if len(password) > 256:
        raise ValidationError('La contraseña es demasiado larga.')
    validate_password(password)


@never_cache
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters('codigo', 'password', 'password2')
def configuracion_inicial(request):
    from .instalacion import (CLAVE_SESION, estado_bloqueado, cerrada, codigo_vigente,
                             autorizada, verificar_codigo, crear_cuenta_inicial)
    from .models import ConfiguracionInicial
    from django.db import OperationalError
    if cuenta_configurada():
        return redirect('login')
    estado, _ = ConfiguracionInicial.objects.get_or_create(pk=1)
    if not codigo_vigente(estado):
        return render(request, 'cuenta.html', {'modo': 'local', 'titulo': 'Configurar sistema',
            'error': 'La configuración inicial no está habilitada o su código ha vencido. Solicita un código de configuración inicial al responsable de la instalación.'}, status=503)
    error = ''
    status = 200
    try:
        if request.method == 'POST' and request.POST.get('accion') == 'verificar_codigo':
            permiso, error, status = verificar_codigo(request.POST.get('codigo', ''))
            if permiso:
                request.session.cycle_key()
                request.session[CLAVE_SESION] = permiso
                rotate_token(request)
                return redirect('configuracion_inicial')
        elif request.method == 'POST':
            if not autorizada(request.session, estado):
                error, status = 'Valida el código de configuración inicial para continuar.', 403
            else:
                identidad = validar_identidad(request.POST)
                nombre = nombre_completo(identidad)
                correo = request.POST.get('correo', '').strip().lower()
                password = request.POST.get('password', '')
                validate_email(correo)
                sedes_elegidas, areas_elegidas = elegir_perfiles(request.POST)
                sede, area = sedes_elegidas[0], areas_elegidas[0]
                password_valida(password)
                if password != request.POST.get('password2'):
                    raise ValidationError('Las contraseñas no coinciden.')
                with transaction.atomic():
                    estado = estado_bloqueado()
                    if cerrada(estado):
                        return redirect('login')
                    if not autorizada(request.session, estado):
                        raise ValidationError('Tu autorización venció. Valida nuevamente el código de configuración inicial.')
                    usuario = crear_cuenta_inicial(estado, nombre, correo, password, sede, area, identidad=identidad, sedes=sedes_elegidas, areas=areas_elegidas)
                    request.actor = usuario
                    auditar(request, 'CREAR_ADMINISTRADOR_INICIAL', 'usuario', usuario.id)
                request.session.flush()
                request.session['usuario_id'] = usuario.id
                request.session['credencial_firma'] = firma_credencial(usuario)
                rotate_token(request)
                return redirect('administrador')
    except ValidationError as exc:
        error, status = ' '.join(exc.messages), 400
    except IntegrityError:
        if cuenta_configurada():
            return redirect('login')
        error, status = 'No se pudo completar el alta. Revisa tus datos e inténtalo nuevamente.', 409
    except OperationalError as exc:
        if 'locked' not in str(exc).lower():
            raise
        error, status = 'Hay otra configuración en curso. Espera unos segundos y vuelve a intentar.', 503
    modo = 'inicial' if autorizada(request.session, estado) else 'activacion'
    return render(request, 'cuenta.html', {'modo': modo, 'titulo': 'Crear cuenta de superusuario' if modo == 'inicial' else 'Configurar sistema',
        'seleccion_sedes':seleccion_publicada(request.POST,'sedes','sede'), 'seleccion_areas':seleccion_publicada(request.POST,'areas','area'),
        'error': error, 'sedes': SedeAcademica.objects.order_by('nombre'), 'areas': AreaAcademica.objects.order_by('nombre')}, status=status)


def login(request):
    if not cuenta_configurada():
        return redirect('configuracion_inicial')
    error = ''
    if request.method == 'POST':
        correo = request.POST.get('correo', '').strip().lower()
        key = 'login:' + hashlib.sha256(correo.encode('utf-8')).hexdigest()
        intentos = cache.get(key, 0)
        usuario = Usuarios.objects.filter(correo__iexact=correo, activo=1).first()
        if intentos >= 10:
            error = 'Demasiados intentos. Intenta nuevamente en diez minutos.'
        elif usuario and check_password(request.POST.get('password', ''), usuario.password_hash):
            cache.delete(key)
            request.session.flush()
            request.session['usuario_id'] = usuario.id
            request.session['credencial_firma'] = firma_credencial(usuario)
            rotate_token(request)
            request.session.set_expiry(8 * 60 * 60)
            return redirect('administrador')
        else:
            cache.set(key, intentos + 1, 600)
            error = 'Correo o contraseña incorrectos.'
    return render(request, 'cuenta.html', {'modo': 'login', 'titulo': 'Iniciar sesión', 'error': error})


@require_POST
def logout(request):
    request.session.flush()
    return redirect('login')


@acceso(pagina=True)
@never_cache
def mi_cuenta(request):
    actor = request.actor
    origen = 'administrador' if request.GET.get('panel') != 'anfitrion'  else 'anfitrion'
    seccion = 'password' if request.GET.get('seccion') == 'password' else 'informacion'
    error = mensaje = ''
    mostrar_datos = seccion == 'informacion'
    if request.method == 'POST':
        clave = request.POST.get('actual', '')
        clave_intentos = f'cuenta:confirmacion:{actor.id}'
        intentos = cache.get(clave_intentos, 0)
        try:
            if intentos >= 10:
                raise ValidationError('Demasiados intentos. Intenta nuevamente en diez minutos.')
            if len(clave) > 256 or not check_password(clave, actor.password_hash):
                cache.set(clave_intentos, intentos + 1, 600)
                raise ValidationError('La contraseña actual no es correcta.')
            cache.delete(clave_intentos)
            accion = request.POST.get('accion')
            if seccion == 'password' and accion == 'password':
                password = request.POST.get('password', '')
                password_valida(password)
                if password != request.POST.get('password2'):
                    raise ValidationError('Las contraseñas nuevas no coinciden.')
                with transaction.atomic():
                    actor.password_hash = make_password(password)
                    actor.save(update_fields=['password_hash'])
                    auditar(request, 'CAMBIAR_PASSWORD', 'usuario', actor.id)
                request.session.cycle_key()
                request.session['credencial_firma'] = firma_credencial(actor)
                rotate_token(request)
                mensaje = 'Contraseña actualizada.'
            elif seccion == 'informacion' and accion in ('ver', 'guardar'):
                mostrar_datos = True
                if accion == 'guardar':
                    identidad = validar_identidad(request.POST)
                    nombre = nombre_completo(identidad)
                    correo = request.POST.get('correo', '').strip().lower()
                    validate_email(correo)
                    telefono = request.POST.get('telefono')
                    if telefono is not None:
                        telefono = telefono.strip()
                    if telefono and (len(telefono) > 32 or any(c not in '0123456789+ ()-' for c in telefono)
                                     or not any(c.isdigit() for c in telefono)):
                        raise ValidationError('Indica un teléfono válido o deja el campo vacío.')
                    organizacion_nueva = elegir_perfiles(request.POST) if any(c in request.POST for c in ('sede','area','sedes','areas')) else None
                    with transaction.atomic():
                        if Usuarios.objects.filter(correo__iexact=correo).exclude(pk=actor.pk).exists():
                            raise ValidationError('Ya existe una cuenta con ese correo.')
                        actor.nombre, actor.correo = nombre, correo
                        for clave, valor in identidad.items(): setattr(actor, clave, valor)
                        campos = ['nombre', 'correo', *identidad]
                        if telefono is not None:
                            actor.telefono = telefono
                            campos.append('telefono')
                        actor.save(update_fields=campos)
                        if organizacion_nueva:
                            perfil = AccesoUsuario.objects.filter(usuario=actor).first()
                            if not perfil: raise ValidationError('La cuenta no tiene un perfil de acceso configurado. Contacta al administrador.')
                            guardar_perfil(perfil, *organizacion_nueva)
                        auditar(request, 'ACTUALIZAR_CUENTA', 'usuario', actor.id,
                                despues=datos_perfil(actor) if organizacion_nueva else None)
                    mensaje = 'Información actualizada.'
            else:
                raise ValidationError('Acción no disponible.')
        except ValidationError as exc:
            error = ' '.join(exc.messages)
        except IntegrityError:
            actor.refresh_from_db()
            error = 'No se pudo guardar la información. Comprueba el correo e inténtalo de nuevo.'
    return render(request, 'perfil.html', {
        'actor': actor, 'origen': origen, 'seccion': seccion,
        'sedes': SedeAcademica.objects.order_by('nombre'), 'areas': AreaAcademica.objects.order_by('nombre'),
        'organizacion': datos_perfil(actor), 'seleccion_sedes':datos_perfil(actor)['sedes_ids'], 'seleccion_areas':datos_perfil(actor)['areas_ids'], 'mostrar_datos': mostrar_datos, 'error': error, 'mensaje': mensaje,
    })


@acceso(pagina=True, permiso='superusuario')
@never_cache
def roles_permisos(request):
    from .permissions import PERMISOS, ALCANCES, migrar_cuentas
    migrar_cuentas()
    error = mensaje = ''
    errores_rol = {}
    if request.method == 'POST':
        try:
            with transaction.atomic():
                accion = request.POST.get('accion')
                if accion == 'rol':
                    nombre = request.POST.get('nombre', '').strip()
                    if not nombre or len(nombre) > 80:
                        raise ValidationError({'nombre': 'Indica un nombre de rol de hasta 80 caracteres.'})
                    rol_id = request.POST.get('rol_id')
                    rol = RolAcceso.objects.select_for_update().get(pk=rol_id) if rol_id else RolAcceso()
                    if RolAcceso.objects.filter(nombre__iexact=nombre).exclude(pk=rol.pk).exists():
                        raise ValidationError({'nombre': 'Ya existe un rol con ese nombre. Selecciónalo para modificarlo.'})
                    rol.nombre = nombre
                    rol.superusuario = request.POST.get('superusuario') == 'on'
                    for clave, etiqueta in PERMISOS:
                        alcance = request.POST.get(clave, 'NINGUNA')
                        if alcance not in ALCANCES:
                            raise ValidationError({clave: f'{etiqueta}: selecciona un alcance válido.'})
                        setattr(rol, clave, alcance)
                    rol.save()
                    guardar_ambitos(rol, request.POST, PERMISOS)
                    auditar(request, 'GUARDAR_ROL', 'rol', rol.pk,
                            despues={'nombre': nombre, **{clave: getattr(rol, clave) for clave, _ in PERMISOS}})
                    mensaje = 'Rol guardado.'
                elif accion == 'usuario':
                    identidad = validar_identidad(request.POST)
                    nombre = nombre_completo(identidad)
                    correo = request.POST.get('correo', '').strip().lower()
                    password = request.POST.get('password', '')
                    validate_email(correo)
                    password_valida(password)
                    sedes_elegidas, areas_elegidas = elegir_perfiles(request.POST)
                    if Usuarios.objects.filter(correo__iexact=correo).exists():
                        raise ValidationError('Ya existe una cuenta con ese correo.')
                    rol = RolAcceso.objects.get(pk=request.POST.get('rol'))
                    usuario = Usuarios.objects.create(nombre=nombre, **identidad, correo=correo,
                        password_hash=make_password(password), rol='ANFITRION', activo=1)
                    perfil = AccesoUsuario.objects.create(usuario=usuario, rol=rol)
                    guardar_perfil(perfil, sedes_elegidas, areas_elegidas)
                    auditar(request, 'CREAR_USUARIO', 'usuario', usuario.pk,
                            despues={'nombre': nombre, 'correo': correo, 'rol': rol.nombre})
                    mensaje = 'Cuenta creada. El usuario puede actualizar sus datos y contraseña desde Mi cuenta.'
                elif accion == 'perfil':
                    acceso_usuario = AccesoUsuario.objects.select_for_update().get(usuario_id=request.POST.get('usuario'))
                    sedes_elegidas, areas_elegidas = elegir_perfiles(request.POST)
                    guardar_perfil(acceso_usuario, sedes_elegidas, areas_elegidas)
                    auditar(request, 'ASIGNAR_ORGANIZACION', 'usuario', acceso_usuario.usuario_id,
                            despues={'sedes_ids':[x.pk for x in sedes_elegidas], 'areas_ids':[x.pk for x in areas_elegidas]})
                    mensaje = 'Sedes y áreas guardadas.'
                elif accion == 'asignar':
                    acceso_usuario = AccesoUsuario.objects.select_for_update().get(usuario_id=request.POST.get('usuario'))
                    if acceso_usuario.superusuario:
                        raise ValidationError('El superusuario base conserva todos sus permisos.')
                    rol = RolAcceso.objects.get(pk=request.POST.get('rol'))
                    acceso_usuario.rol = rol
                    acceso_usuario.save(update_fields=['rol'])
                    auditar(request, 'ASIGNAR_ROL', 'usuario', acceso_usuario.usuario_id,
                            despues={'rol': rol.nombre})
                    mensaje = 'Rol asignado.'
                else:
                    raise ValidationError('Acción no disponible.')
        except ValidationError as exc:
            error = ' '.join(exc.messages)
            if request.POST.get('accion') == 'rol':
                errores_rol = getattr(exc, 'message_dict', {})
        except (ValueError, TypeError, RolAcceso.DoesNotExist, AccesoUsuario.DoesNotExist):
            error = 'Selecciona un usuario y un rol válidos.'
        except IntegrityError:
            error = 'No se pudo guardar. Revisa el correo y el nombre del rol.'
        if not error:
            from django.contrib import messages
            messages.success(request, mensaje)
            if accion == 'rol':
                from django.urls import reverse
                return redirect(reverse('roles_permisos') + '?rol=' + str(rol.pk))
            from django.urls import reverse
            seccion = 'crear' if accion == 'usuario' else 'usuarios'
            return redirect(reverse('roles_permisos') + '?seccion=' + seccion)
    roles = list(RolAcceso.objects.order_by('nombre').prefetch_related('ambitos__sedes','ambitos__areas'))
    for rol in roles:
        rol.permisos_visibles = [{'clave': clave, 'etiqueta': etiqueta, 'activo': getattr(rol, clave)}
                                for clave, etiqueta in PERMISOS]
    return render(request, 'roles_permisos.html', {
        'seccion_roles': ({'usuario': 'crear', 'asignar': 'usuarios', 'perfil': 'usuarios'}.get(request.POST.get('accion'), 'configuracion') if request.method == 'POST' else request.GET.get('seccion', 'configuracion')),
        'actor': request.actor, 'roles': roles, 'permisos': PERMISOS, 'alcances': RolAcceso.ALCANCES,
        'roles_datos': [{**{clave: getattr(rol, clave) for clave in ('id', 'nombre', 'superusuario', *[p[0] for p in PERMISOS])},
                         'ambitos': serializar_ambitos(rol), 'ambito_comun':ambito_comun(rol)} for rol in roles],
        'sedes': SedeAcademica.objects.order_by('nombre'), 'areas': AreaAcademica.objects.order_by('nombre'),
        'usuarios_datos': [{**{k:getattr(p,k) for k in ('usuario_id','rol_id','superusuario','sede_id','area_id')}, **datos_perfil(p.usuario)} for p in AccesoUsuario.objects.select_related('usuario')],
        'cuentas': AccesoUsuario.objects.select_related('usuario', 'rol').order_by('usuario__nombre'),
        'seleccion_sedes':seleccion_publicada(request.POST,'sedes','sede') if request.POST.get('accion')=='usuario' else [],
        'seleccion_areas':seleccion_publicada(request.POST,'areas','area') if request.POST.get('accion')=='usuario' else [],
        'error': error, 'errores_rol': errores_rol,
        'rol_envio': ({clave: request.POST.getlist(clave) for clave in ('nombre','rol_id','superusuario','sedes_modo','areas_modo','sedes','areas', *[p[0] for p in PERMISOS], *[accion+suffix for accion,_ in PERMISOS for suffix in ('_sedes_modo','_areas_modo','_sedes','_areas')])} if error and request.POST.get('accion') == 'rol' else {}),
    })
