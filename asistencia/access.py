from functools import wraps
from django.utils.crypto import salted_hmac, constant_time_compare

from django.http import JsonResponse
from django.shortcuts import redirect

from .models import Usuarios


def firma_credencial(usuario):
    return salted_hmac('asistencia.sesion', usuario.password_hash).hexdigest()


def usuario_actual(request):
    uid = request.session.get('usuario_id')
    usuario = Usuarios.objects.filter(id=uid, activo=1).first() if uid else None
    if usuario and constant_time_compare(request.session.get('credencial_firma', ''), firma_credencial(usuario)):
        return usuario
    if uid:
        request.session.flush()
    return None


def cuenta_configurada():
    from .models import ConfiguracionInicial
    return Usuarios.objects.exists() or ConfiguracionInicial.objects.filter(pk=1, completada_en__isnull=False).exists()


def acceso(admin=False, pagina=False, permiso=None):
    def decorador(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            usuario = usuario_actual(request)
            if not usuario:
                if pagina:
                    return redirect('login' if cuenta_configurada() else 'configuracion_inicial')
                return JsonResponse({'error': 'Inicia sesión para continuar.'}, status=401)
            from .permissions import tiene_permiso
            if (admin and not tiene_permiso(usuario, 'consultar')) or (permiso and not tiene_permiso(usuario, permiso)):
                if pagina:
                    return redirect('administrador')
                return JsonResponse({'error': 'No tienes permiso para realizar esta acción.'}, status=403)
            request.actor = usuario
            return view(request, *args, **kwargs)
        return wrapped
    return decorador
