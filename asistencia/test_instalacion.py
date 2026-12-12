"""Alta directa y única del primer superusuario, sin código de instalación."""
import io
from types import SimpleNamespace
from unittest.mock import patch
from django.test import TestCase, Client, override_settings
from django.core.management import call_command
from django.db import IntegrityError, connection
from django.contrib.auth.hashers import check_password
from .models import ConfiguracionInicial, Usuarios, AccesoUsuario, SedeAcademica, AreaAcademica, Auditoria


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class InstalacionTests(TestCase):
    def setUp(self):
        self.estado, _ = ConfiguracionInicial.objects.get_or_create(pk=1)
        self.estado.completada_en = None
        self.estado.save()
        self.sede = SedeAcademica.objects.create(nombre='Sede de prueba inicial')
        self.area = AreaAcademica.objects.create(nombre='Área de prueba inicial')
        self.datos = {'nombres':'Cliente Compuesto', 'apellido_paterno':'Paterno Compuesto', 'apellido_materno':'Materno',
            'correo':'cliente@example.com','password':'Clave-inicial-segura-2026!',
            'password2':'Clave-inicial-segura-2026!','sedes':[self.sede.pk],'areas':[self.area.pk]}

    def test_primera_visita_muestra_formulario_directo_remoto(self):
        with override_settings(HOSTED=True):
            for ruta in ('/','/ingresar/','/administrador/','/anfitrion/'):
                r=self.client.get(ruta,REMOTE_ADDR='203.0.113.5')
                self.assertEqual(r.status_code,302);self.assertEqual(r.url,'/configuracion-inicial/')
            r=self.client.get('/configuracion-inicial/',REMOTE_ADDR='203.0.113.5')
        self.assertContains(r,'Crear cuenta de superusuario')
        for nombre in ('Nombres','Apellido paterno','Apellido materno'):
            self.assertContains(r,nombre)
        self.assertNotContains(r,'Código de configuración inicial')
        self.assertIn('no-store',r['Cache-Control'])

    def test_alta_directa_crea_superusuario_y_conserva_identidad(self):
        with override_settings(HOSTED=True):
            r=self.client.post('/configuracion-inicial/',self.datos,REMOTE_ADDR='203.0.113.5')
        self.assertEqual(r.status_code,302,r.content);self.assertEqual(r.url,'/administrador/')
        usuario=Usuarios.objects.get(correo=self.datos['correo'])
        self.assertEqual((usuario.nombres,usuario.apellido_paterno,usuario.apellido_materno),('Cliente Compuesto','Paterno Compuesto','Materno'))
        self.assertTrue(check_password(self.datos['password'],usuario.password_hash))
        perfil=AccesoUsuario.objects.get(usuario=usuario)
        self.assertTrue(perfil.superusuario)
        self.assertEqual((perfil.sede_id,perfil.area_id),(self.sede.pk,self.area.pk))
        self.estado.refresh_from_db();self.assertTrue(self.estado.completada_en)
        self.assertEqual(self.client.session['usuario_id'],usuario.pk)
        self.assertTrue(Auditoria.objects.filter(accion='CREAR_ADMINISTRADOR_INICIAL',usuario=usuario).exists())

    def test_validacion_incompleta_no_cierra_instalacion(self):
        for cambios in ({'password2':'distinta'},{'password':'123','password2':'123'},
                        {'apellido_paterno':''},{'correo':'invalido'},{'sedes':[]},{'areas':[]}):
            r=self.client.post('/configuracion-inicial/',{**self.datos,**cambios})
            self.assertEqual(r.status_code,400,r.content)
            self.assertFalse(Usuarios.objects.exists())
            self.estado.refresh_from_db();self.assertIsNone(self.estado.completada_en)
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,302)

    def test_apellido_materno_opcional_sigue_separado(self):
        datos={**self.datos,'apellido_materno':''}
        self.assertEqual(self.client.post('/configuracion-inicial/',datos).status_code,302)
        u=Usuarios.objects.get();self.assertEqual(u.apellido_materno,'');self.assertEqual(u.apellido_paterno,datos['apellido_paterno'])

    def test_varias_sedes_y_areas_desde_primera_cuenta(self):
        sede2=SedeAcademica.objects.create(nombre='Segunda sede inicial')
        area2=AreaAcademica.objects.create(nombre='Segunda área inicial')
        datos={**self.datos,'sedes':[self.sede.pk,sede2.pk],'areas':[self.area.pk,area2.pk]}
        self.assertEqual(self.client.post('/configuracion-inicial/',datos).status_code,302)
        perfil=AccesoUsuario.objects.get(usuario__correo=self.datos['correo'])
        self.assertEqual(set(perfil.sedes.values_list('pk',flat=True)),{self.sede.pk,sede2.pk})
        self.assertEqual(set(perfil.areas.values_list('pk',flat=True)),{self.area.pk,area2.pk})

    def test_csrf_obligatorio_sin_codigo_y_password_no_reflejada(self):
        c=Client(enforce_csrf_checks=True);r=c.get('/configuracion-inicial/')
        self.assertEqual(c.post('/configuracion-inicial/',self.datos).status_code,403)
        token=c.cookies['csrftoken'].value
        r=c.post('/configuracion-inicial/',dict(self.datos,password2='distinta'),HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code,400);self.assertNotContains(r,self.datos['password'],status_code=400)
        r=c.post('/configuracion-inicial/',self.datos,HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code,302,r.content)

    def test_segundo_navegador_no_crea_otra_cuenta(self):
        otro=Client();self.assertEqual(otro.get('/configuracion-inicial/').status_code,200)
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,302)
        r=otro.post('/configuracion-inicial/',{**self.datos,'correo':'otra@example.com'})
        self.assertEqual(r.status_code,302);self.assertEqual(r.url,'/ingresar/')
        self.assertEqual(Usuarios.objects.count(),1)

    def test_cierre_persiste_sin_cuentas_o_con_cuentas_desactivadas(self):
        self.client.post('/configuracion-inicial/',self.datos)
        Usuarios.objects.update(activo=0)
        self.assertEqual(Client().get('/configuracion-inicial/').url,'/ingresar/')
        from .models import PerfilSede, PerfilArea
        Auditoria.objects.all().delete();PerfilSede.objects.all().delete();PerfilArea.objects.all().delete()
        AccesoUsuario.objects.all().delete();Usuarios.objects.all().delete()
        self.assertEqual(Client().get('/configuracion-inicial/').url,'/ingresar/')
        self.assertEqual(Client().get('/ingresar/').status_code,200)
        self.assertEqual(Client().get('/').status_code,200)

    def test_fallo_de_auditoria_revierte_alta_completa(self):
        with patch('asistencia.accounts.auditar',side_effect=IntegrityError('fallo simulado')):
            self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,409)
        self.assertFalse(Usuarios.objects.exists());self.assertFalse(AccesoUsuario.objects.exists())
        self.estado.refresh_from_db();self.assertIsNone(self.estado.completada_en)
        self.assertEqual(self.client.post('/configuracion-inicial/',self.datos).status_code,302)

    def test_estado_cerrado_se_comprueba_dentro_de_la_transaccion(self):
        from .instalacion import estado_bloqueado
        def cerrarla():
            estado=estado_bloqueado()
            from django.utils import timezone
            estado.completada_en=timezone.now();estado.save()
            return estado
        with patch('asistencia.instalacion.estado_bloqueado',side_effect=cerrarla):
            r=self.client.post('/configuracion-inicial/',self.datos)
        self.assertEqual(r.status_code,302);self.assertEqual(r.url,'/ingresar/')
        self.assertFalse(Usuarios.objects.exists())

    def test_recarga_de_catalogos_no_reabre_instalacion(self):
        self.client.post('/configuracion-inicial/',self.datos)
        for _ in range(2): call_command('cargar_plantillas',stdout=io.StringIO())
        self.assertEqual(Client().get('/configuracion-inicial/').url,'/ingresar/')
        self.assertEqual(Usuarios.objects.count(),1)

    def test_migracion_historica_conserva_cierre_de_instancias_existentes(self):
        from django.apps import apps
        from importlib import import_module
        Usuarios.objects.create(nombre='Antigua',correo='antigua@example.com',password_hash='no-utilizable',rol='ADMINISTRADOR',activo=0)
        self.estado.delete()
        migracion=import_module('asistencia.migrations.0007_configuracioninicial')
        migracion.conservar_instalacion_existente(apps,SimpleNamespace(connection=connection))
        self.assertTrue(ConfiguracionInicial.objects.get(pk=1).completada_en)
