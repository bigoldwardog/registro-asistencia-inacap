class DatosPrivadosMiddleware:
    """No almacenar páginas de cuentas, QR o registros personales en cachés compartidas."""
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith('/static/'):
            response['Cache-Control'] = 'private, no-store'
        return response


class MantenimientoMiddleware:
    """Pausa explícita de solicitudes antes de acceder a sesiones o datos."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings
        if not settings.MANTENIMIENTO:
            return self.get_response(request)
        from django.http import HttpResponse
        response = HttpResponse("""<!doctype html><html lang="es"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sistema en mantenimiento</title><style>
body{margin:0;font:16px Arial,sans-serif;background:#f4f4f4;color:#222}
header{background:#1e1e1e;color:#fff;padding:24px;font-weight:bold}
main{box-sizing:border-box;max-width:640px;margin:10vh auto;padding:32px;background:white;border:1px solid #ddd;border-radius:12px}
h1{font-size:26px}p{line-height:1.6}
</style></head><body><header>INACAP · Registro de asistencia</header>
<main><h1>Estamos actualizando el sistema</h1><p>Intenta nuevamente en unos minutos.</p>
<p>Los datos guardados se conservan.</p></main></body></html>""",status=503)
        response['Retry-After']='120'
        response['Cache-Control']='no-store'
        return response
