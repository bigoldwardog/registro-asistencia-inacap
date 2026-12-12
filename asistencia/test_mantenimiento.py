from django.http import HttpResponse
from django.test import SimpleTestCase, RequestFactory, override_settings
from .middleware import MantenimientoMiddleware


class MantenimientoTests(SimpleTestCase):
    @override_settings(MANTENIMIENTO=True)
    def test_pausa_paginas_y_escrituras_sin_acceder_a_la_base(self):
        for metodo,ruta in [('get','/'),('get','/ingresar/'),('post','/api/sesiones/crear/'),('post','/configuracion-inicial/')]:
            with self.subTest(metodo=metodo,ruta=ruta):
                r=getattr(self.client,metodo)(ruta)
                self.assertEqual(r.status_code,503)
                self.assertEqual(r['Retry-After'],'120')
                self.assertEqual(r['Cache-Control'],'no-store')
                self.assertContains(r,'Estamos actualizando el sistema',status_code=503)

    @override_settings(MANTENIMIENTO=False)
    def test_sin_pausa_conserva_el_flujo_normal(self):
        respuesta=HttpResponse('Normal')
        self.assertIs(MantenimientoMiddleware(lambda request:respuesta)(RequestFactory().get('/')),respuesta)
