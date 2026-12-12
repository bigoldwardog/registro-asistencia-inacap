import io
import tempfile
from datetime import timedelta
from pathlib import Path
from django.test import TestCase, Client, override_settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password
from .models import ConfiguracionInicial, Usuarios, AccesoUsuario, SedeAcademica, AreaAcademica, Auditoria
from .instalacion import CLAVE_SESION


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class InstalacionTests(TestCase):
    def setUp(self):
        self.estado, _ = ConfiguracionInicial.objects.get_or_create(pk=1)
        self.codigo = 'INICIO-ABCD1234-EF567890-ABCDEF12-34567890'
        self.estado.completada_en = None
        self.estado.codigo_hash = make_password(self.codigo)
        self.estado.codigo_vence_en = timezone.now() + timedelta(hours=72)
        self.estado.intentos = 0
        self.estado.bloqueada_hasta = None
        self.estado.save()
        self.sede = SedeAcademica.objects.create(nombre='Sede de prueba inicial')
        self.area = AreaAcademica.objects.create(nombre='Área de prueba inicial')
        self.datos = {'nombres':'Cliente', 'apellido_paterno':'Inicial', 'apellido_materno':'','correo':'cliente@example.com',
            'password':'Clave-inicial-segura-2026!','password2':'Clave-inicial-segura-2026!',
            'sede':self.sede.pk,'area':self.area.pk}

    def autorizar(self, cliente=None):
        c = cliente or self.client
        r = c.post('/configuracion-inicial/', {'accion':'verificar_codigo','codigo':self.codigo},REMOTE_ADDR='203.0.113.5')
        self.assertEqual(r.status_code,302,r.content)
        return c

    def test_alta_remota_produccion_codigo_consumido_y_entrada(self):
        with override_settings(HOSTED=True):
            self.assertContains(self.client.get('/configuracion-inicial/',REMOTE_ADDR='203.0.113.5'),'Código de configuración inicial')
            self.autorizar()
            self.assertContains(self.client.get('/configuracion-inicial/'),'Crear cuenta de superusuario')
            r = self.client.post('/configuracion-inicial/',self.datos,REMOTE_ADDR='203.0.113.5')
        self.assertEqual(r.status_code,302,r.content)
        usuario = Usuarios.objects.get(correo='cliente@example.com')
        self.assertTrue(check_password(self.datos['password'],usuario.password_hash))
        self.assertEqual((usuario.nombres, usuario.apellido_paterno, usuario.apellido_materno), ('Cliente','Inicial',''))
        self.assertEqual(usuario.nombre,'Cliente Inicial')
        perfil = AccesoUsuario.objects.get(usuario=usuario)
        self.assertTrue(perfil.superusuario)
        self.assertEqual((perfil.sede_id,perfil.area_id),(self.sede.pk,self.area.pk))
        self.estado.refresh_from_db()
        self.assertTrue(self.estado.completada_en)
        self.assertEqual(self.estado.codigo_hash,'')
        self.assertIsNone(self.estado.codigo_vence_en)
        self.assertEqual(self.client.session['usuario_id'],usuario.pk)
        self.assertNotIn(CLAVE_SESION,self.client.session)
        self.assertTrue(Auditoria.objects.filter(accion='CREAR_ADMINISTRADOR_INICIAL',usuario=usuario).exists())
        self.assertEqual(self.client.get('/configuracion-inicial/').url,'/ingresar/')

    def test_codigo_incorrecto_y_alta_directa_no_crean_cuenta(self):
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,403)
        r=self.client.post('/configuracion-inicial/',{'accion':'verificar_codigo','codigo':'incorrecto'})
        self.assertEqual(r.status_code,403)
        self.assertNotIn(CLAVE_SESION,self.client.session)
        self.assertFalse(Usuarios.objects.exists())
        self.estado.refresh_from_db(); self.assertEqual(self.estado.intentos,1)

    def test_intentos_limitados_en_base_compartida(self):
        for _ in range(10):
            self.assertEqual(Client().post('/configuracion-inicial/',{'accion':'verificar_codigo','codigo':'incorrecto'}).status_code,403)
        self.assertEqual(self.client.post('/configuracion-inicial/',{'accion':'verificar_codigo','codigo':self.codigo}).status_code,429)
        self.estado.refresh_from_db()
        self.estado.bloqueada_hasta=timezone.now()-timedelta(seconds=1);self.estado.save()
        self.autorizar()

    def test_codigo_vencido_o_ausente_no_habilita_formulario(self):
        for hash_valor in ('', self.estado.codigo_hash):
            self.estado.codigo_hash=hash_valor
            self.estado.codigo_vence_en=timezone.now()-timedelta(seconds=1)
            self.estado.save()
            self.assertEqual(self.client.get('/configuracion-inicial/').status_code,503)
            self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,503)
        self.assertFalse(Usuarios.objects.exists())

    def test_csrf_y_codigo_no_reflejado_en_html(self):
        c=Client(enforce_csrf_checks=True)
        r=c.get('/configuracion-inicial/')
        self.assertIn('no-store',r['Cache-Control'])
        self.assertEqual(c.post('/configuracion-inicial/',{'accion':'verificar_codigo','codigo':self.codigo}).status_code,403)
        self.assertEqual(c.post('/configuracion-inicial/',{'accion':'verificar_codigo','codigo':self.codigo},HTTP_X_CSRFTOKEN=c.cookies['csrftoken'].value).status_code,302)
        self.assertNotContains(c.get('/configuracion-inicial/'),self.codigo)

    def test_error_validacion_no_consume_codigo_y_concesion_vence(self):
        self.autorizar()
        r=self.client.post('/configuracion-inicial/',dict(self.datos,password2='distinta'))
        self.assertEqual(r.status_code,400)
        self.assertFalse(Usuarios.objects.exists())
        self.estado.refresh_from_db(); self.assertTrue(self.estado.codigo_hash)
        session=self.client.session; session[CLAVE_SESION]={**session[CLAVE_SESION],'vence':timezone.now().timestamp()-1};session.save()
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,403)
        self.assertFalse(Usuarios.objects.exists())

    def test_segundo_navegador_no_puede_reutilizar_codigo_y_cierre_persiste(self):
        segundo=self.autorizar(Client());self.autorizar()
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,302)
        self.assertEqual(segundo.post('/configuracion-inicial/',dict(self.datos,correo='otra@example.com')).status_code,302)
        self.assertEqual(Usuarios.objects.count(),1)
        Usuarios.objects.update(activo=0)
        self.assertEqual(Client().get('/configuracion-inicial/').status_code,302)
        Auditoria.objects.all().delete()
        AccesoUsuario.objects.all().delete()
        Usuarios.objects.all().delete()
        self.assertEqual(Client().get('/configuracion-inicial/').status_code,302)
        self.assertEqual(Client().get('/ingresar/').status_code,200)
        with tempfile.TemporaryDirectory() as carpeta, self.assertRaises(CommandError):
            call_command('generar_codigo_instalacion',salida=str(Path(carpeta)/'codigo.txt'))

    def test_generacion_privada_rotacion_invalida_concesion_y_no_sobrescribe(self):
        self.autorizar()
        with tempfile.TemporaryDirectory() as carpeta:
            salida=Path(carpeta)/'codigo.txt'; log=io.StringIO()
            call_command('generar_codigo_instalacion',salida=str(salida),stdout=log)
            nuevo=salida.read_text(encoding='utf-8').splitlines()[0].split(': ',1)[1]
            self.assertNotIn(nuevo,log.getvalue())
            self.estado.refresh_from_db()
            self.assertNotEqual(self.estado.codigo_hash,nuevo)
            self.assertTrue(check_password(nuevo,self.estado.codigo_hash))
            self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,403)
            anterior=self.estado.codigo_hash
            with self.assertRaises(CommandError):
                call_command('generar_codigo_instalacion',salida=str(salida))
            self.estado.refresh_from_db();self.assertEqual(self.estado.codigo_hash,anterior)
            self.assertEqual(salida.read_text(encoding='utf-8').splitlines()[0].split(': ',1)[1],nuevo)

    def test_migracion_cierra_instancias_con_cuentas_inactivas(self):
        from django.apps import apps
        from django.db import connection
        from importlib import import_module
        Usuarios.objects.create(nombre='Antigua',correo='antigua@example.com',password_hash='no-utilizable',rol='ADMINISTRADOR',activo=0)
        self.estado.delete()
        migracion=import_module('asistencia.migrations.0007_configuracioninicial')
        from types import SimpleNamespace
        migracion.conservar_instalacion_existente(apps,SimpleNamespace(connection=connection))
        self.assertTrue(ConfiguracionInicial.objects.get(pk=1).completada_en)

    def test_fallo_durante_alta_revierte_cuenta_y_consumo_de_codigo(self):
        from unittest.mock import patch
        from django.db import IntegrityError
        self.autorizar()
        original=self.estado.codigo_hash
        with patch('asistencia.accounts.auditar',side_effect=IntegrityError('fallo simulado')):
            self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,409)
        self.assertFalse(Usuarios.objects.exists())
        self.estado.refresh_from_db()
        self.assertIsNone(self.estado.completada_en)
        self.assertEqual(self.estado.codigo_hash,original)
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,302)
        self.assertEqual(Usuarios.objects.count(),1)

    def test_generador_rechaza_codigo_dentro_del_proyecto_y_horas_invalidas(self):
        from django.conf import settings
        with self.assertRaises(CommandError):
            call_command('generar_codigo_instalacion',salida=str(Path(settings.BASE_DIR)/'codigo-no-publicar.txt'))
        with tempfile.TemporaryDirectory() as carpeta, self.assertRaises(CommandError):
            call_command('generar_codigo_instalacion',salida=str(Path(carpeta)/'codigo.txt'),horas=169)


    def test_primer_superusuario_con_varias_sedes_y_areas(self):
        sede2=SedeAcademica.objects.create(nombre='Segunda sede inicial')
        area2=AreaAcademica.objects.create(nombre='Segunda área inicial')
        self.autorizar()
        datos={**self.datos,'sedes':[self.sede.pk,sede2.pk],'areas':[self.area.pk,area2.pk]}
        self.assertEqual(self.client.post('/configuracion-inicial/',datos).status_code,302)
        perfil=AccesoUsuario.objects.get(usuario__correo=self.datos['correo'])
        self.assertEqual(set(perfil.sedes.values_list('pk',flat=True)),{self.sede.pk,sede2.pk})
        self.assertEqual(set(perfil.areas.values_list('pk',flat=True)),{self.area.pk,area2.pk})
        self.assertTrue(perfil.superusuario)
