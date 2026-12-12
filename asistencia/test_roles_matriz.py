"""Matriz de permisos, errores de formulario y concurrencia real en MySQL."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch
from django.contrib.auth.hashers import make_password
from django.db import connection, connections, IntegrityError
from django.test import Client, TestCase, TransactionTestCase, override_settings
from .access import firma_credencial
from .models import (
    Usuarios,
    AccesoUsuario,
    RolAcceso,
    AmbitoPermiso,
    SedeAcademica,
    AreaAcademica,
    Auditoria,
    ConfiguracionInicial,
)
from .permissions import PERMISOS, migrar_cuentas


def cliente(usuario):
    c = Client()
    s = c.session
    s["usuario_id"] = usuario.pk
    s["credencial_firma"] = firma_credencial(usuario)
    s.save()
    return c


def preparar_admin():
    u = Usuarios.objects.create(
        nombre="Prueba Administradora",
        nombres="Prueba",
        apellido_paterno="Administradora",
        correo="admin@example.invalid",
        password_hash=make_password("Prueba-segura-2026!"),
        rol="ADMINISTRADOR",
        activo=True,
    )
    migrar_cuentas()
    return u


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class MatrizRolesTests(TestCase):
    def setUp(self):
        self.u = preparar_admin()
        self.c = cliente(self.u)
        self.sede = SedeAcademica.objects.create(nombre="Sede matriz")
        self.area = AreaAcademica.objects.create(nombre="Área matriz")

    def payload(self, **cambios):
        return {
            "accion": "rol",
            "nombre": "Rol matriz",
            "consultar": "PROPIAS",
            "crear": "PROPIAS",
            "observaciones": "PROPIAS",
            "cerrar": "PROPIAS",
            "exportar": "PROPIAS",
            "sedes_modo": "SELECCION",
            "areas_modo": "SELECCION",
            "sedes": [self.sede.pk],
            "areas": [self.area.pk],
            **cambios,
        }

    def test_las_243_combinaciones_de_permisos_se_guardan_y_recargan(self):
        for numero, combinacion in enumerate(
            product(("NINGUNA", "PROPIAS", "TODAS"), repeat=5)
        ):
            with self.subTest(combinacion=combinacion):
                valores = dict(zip((p[0] for p in PERMISOS), combinacion))
                r = self.c.post(
                    "/roles-permisos/",
                    self.payload(nombre=f"Matriz {numero}", **valores),
                )
                self.assertEqual(r.status_code, 302)
                rol = RolAcceso.objects.get(nombre=f"Matriz {numero}")
                self.assertEqual(
                    tuple(getattr(rol, p[0]) for p in PERMISOS), combinacion
                )
                self.assertEqual(rol.ambitos.count(), 5)
                for regla in rol.ambitos.all():
                    self.assertEqual(
                        list(regla.sedes.values_list("pk", flat=True)), [self.sede.pk]
                    )
                    self.assertEqual(
                        list(regla.areas.values_list("pk", flat=True)), [self.area.pk]
                    )

    def test_nueve_combinaciones_de_ambito_y_edicion_sin_residuos(self):
        rol = None
        for sede, area in product(("PERFIL", "TODAS", "SELECCION"), repeat=2):
            with self.subTest(sede=sede, area=area):
                r = self.c.post(
                    "/roles-permisos/",
                    self.payload(
                        rol_id=rol.pk if rol else "", sedes_modo=sede, areas_modo=area
                    ),
                )
                self.assertEqual(r.status_code, 302)
                rol = RolAcceso.objects.get(nombre="Rol matriz")
                for regla in rol.ambitos.all():
                    self.assertEqual(regla.modo_sedes, sede)
                    self.assertEqual(regla.modo_areas, area)
                    self.assertEqual(regla.sedes.count(), int(sede == "SELECCION"))
                    self.assertEqual(regla.areas.count(), int(area == "SELECCION"))

    def test_entradas_invalidas_muestran_error_conservan_borrador_y_revierten_edicion(
        self,
    ):
        self.assertEqual(
            self.c.post("/roles-permisos/", self.payload()).status_code, 302
        )
        rol = RolAcceso.objects.get(nombre="Rol matriz")
        auditorias = Auditoria.objects.count()
        casos = [
            {"nombre": ""},
            {"nombre": "X" * 81},
            {"rol_id": "desconocido"},
            {"sedes": []},
            {"areas": []},
            {"sedes": ["NaN"]},
            {"areas": ["999999999"]},
            {"sedes_modo": "SIN_VALIDAR"},
            {"areas_modo": "SIN_VALIDAR"},
        ]
        casos += [{p[0]: "INVALIDO"} for p in PERMISOS]
        for caso in casos:
            with self.subTest(caso=caso):
                datos = self.payload(
                    rol_id=rol.pk, **{k: v for k, v in caso.items() if k != "rol_id"}
                )
                if "rol_id" in caso:
                    datos["rol_id"] = caso["rol_id"]
                r = self.c.post("/roles-permisos/", datos)
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.context["error"])
                self.assertTrue(r.context["rol_envio"])
                self.assertContains(r, 'role="alert"')
                rol.refresh_from_db()
                self.assertEqual(rol.nombre, "Rol matriz")
                self.assertEqual(rol.ambitos.count(), 5)
                self.assertEqual(Auditoria.objects.count(), auditorias)
                self.assertEqual(
                    RolAcceso.objects.filter(nombre="Rol matriz").count(), 1
                )

    def test_fallo_ultima_escritura_revierte_rol_y_ambitos(self):
        antes = RolAcceso.objects.count()
        with patch(
            "asistencia.accounts.auditar", side_effect=IntegrityError("fallo sintético")
        ):
            r = self.c.post("/roles-permisos/", self.payload())
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["error"])
        self.assertEqual(RolAcceso.objects.count(), antes)
        self.assertFalse(
            AmbitoPermiso.objects.filter(rol__nombre="Rol matriz").exists()
        )
        self.assertEqual(
            self.c.post("/roles-permisos/", self.payload()).status_code, 302
        )


@skipUnless(
    connection.vendor == "mysql",
    "Concurrencia verificada en MySQL real; SQLite serializa escrituras de otra forma.",
)
@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ConcurrenciaMysqlTests(TransactionTestCase):
    def ejecutar_paralelo(self, funciones):
        barrera = Barrier(len(funciones))

        def trabajador(funcion):
            connections.close_all()
            try:
                return funcion(barrera)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=len(funciones)) as pool:
            return list(pool.map(trabajador, funciones))

    def test_dos_administradores_no_duplican_el_mismo_rol(self):
        u = preparar_admin()
        clientes = [cliente(u), cliente(u)]

        def funcion(c):
            def enviar(b):
                b.wait(timeout=15)
                return c.post(
                    "/roles-permisos/",
                    {"accion": "rol", "nombre": "Rol simultáneo", "consultar": "TODAS"},
                ).status_code

            return enviar

        estados = self.ejecutar_paralelo([funcion(c) for c in clientes])
        self.assertEqual(sorted(estados), [200, 302])
        rol = RolAcceso.objects.get(nombre="Rol simultáneo")
        self.assertEqual(rol.ambitos.count(), 5)
        self.assertEqual(Auditoria.objects.filter(accion="GUARDAR_ROL").count(), 1)

    def test_dos_primeros_registros_solo_crean_un_superusuario(self):
        s = SedeAcademica.objects.create(nombre="Sede concurrencia")
        a = AreaAcademica.objects.create(nombre="Área concurrencia")
        ConfiguracionInicial.objects.create(pk=1)

        def funcion(i):
            def enviar(b):
                c = Client()
                b.wait(timeout=15)
                return c.post(
                    "/configuracion-inicial/",
                    {
                        "nombres": "Cuenta",
                        "apellido_paterno": f"Inicial {i}",
                        "correo": f"inicial{i}@example.invalid",
                        "password": "Prueba-segura-2026!",
                        "password2": "Prueba-segura-2026!",
                        "sedes": [s.pk],
                        "areas": [a.pk],
                    },
                ).status_code

            return enviar

        estados = self.ejecutar_paralelo([funcion(1), funcion(2)])
        self.assertTrue(all(e in (302, 409, 503) for e in estados), estados)
        self.assertEqual(Usuarios.objects.count(), 1)
        self.assertEqual(AccesoUsuario.objects.filter(superusuario=True).count(), 1)
        self.assertIsNotNone(ConfiguracionInicial.objects.get(pk=1).completada_en)

    def actividad(self):
        from .catalogo_plantillas import cargar_catalogo
        from .models import PlantillasSesion, Sesiones
        from .organizacion import guardar_perfil
        from .tests import firma_png

        u = preparar_admin()
        s = SedeAcademica.objects.create(nombre="Sede QR")
        a = AreaAcademica.objects.create(nombre="Área QR")
        guardar_perfil(AccesoUsuario.objects.get(usuario=u), [s], [a])
        c = cliente(u)
        cargar_catalogo()
        plantilla = PlantillasSesion.objects.get(nombre="Acta de reunión")
        campos = {
            campo.nombre: (
                "2026-12-12" if campo.tipo == "fecha" else "Prueba simultánea"
            )
            for campo in plantilla.camposplantilla_set.all()
        }
        r = c.post(
            "/api/sesiones/crear/",
            {
                "nombre": "Actividad de concurrencia",
                "plantilla_id": plantilla.pk,
                "anfitrion_id": u.pk,
                "fecha_programada": "2026-12-12T10:00",
                "campos": campos,
            },
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        sesion = Sesiones.objects.get(pk=r.json()["id"])
        png = firma_png()
        r = c.post(
            f"/api/sesiones/{sesion.pk}/iniciar/",
            {"anfitrion_id": u.pk, "rut": "11111111-1", "firma": png},
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        return sesion, png

    def test_sesenta_dispositivos_registran_y_firman_sin_perder_asistencias(self):
        import uuid
        from .models import Asistencias, Firmas

        sesion, png = self.actividad()

        def funcion(i):
            def enviar(b):
                c = Client()
                registro = str(uuid.uuid4())
                b.wait(timeout=30)
                r = c.post(
                    f"/api/sesiones/{sesion.token_qr}/asistencias/",
                    {
                        "registro_token": registro,
                        "nombres": f"Participante {i}",
                        "apellido_paterno": "Prueba",
                        "apellido_materno": "Simultánea",
                        "cargo": "Docente",
                        "rut": "",
                        "correo": f"qr{i}@example.invalid",
                        "telefono": "",
                    },
                    content_type="application/json",
                )
                if r.status_code != 201:
                    return (r.status_code, None)
                f = c.post(
                    f"/api/sesiones/{sesion.token_qr}/asistencias/firma/",
                    {"registro_token": registro, "tipo": "asistencia", "firma": png},
                    content_type="application/json",
                )
                return r.status_code, f.status_code

            return enviar

        resultados = self.ejecutar_paralelo([funcion(i) for i in range(60)])
        self.assertTrue(all(r == (201, 201) for r in resultados), resultados)
        self.assertEqual(
            Asistencias.objects.filter(sesion=sesion, estado="FIRMADO").count(), 60
        )
        self.assertEqual(Firmas.objects.filter(asistencia__sesion=sesion).count(), 60)

    def test_doce_reintentos_simultaneos_del_mismo_envio_no_duplican_registro_ni_firma(
        self,
    ):
        import uuid
        from .models import Asistencias, Firmas

        sesion, png = self.actividad()
        registro = str(uuid.uuid4())
        datos = {
            "registro_token": registro,
            "nombres": "Persona",
            "apellido_paterno": "Reintento",
            "apellido_materno": "",
            "cargo": "Docente",
            "rut": "",
            "correo": "qr@example.invalid",
            "telefono": "",
        }

        def enviar(b):
            c = Client()
            b.wait(timeout=30)
            r = c.post(
                f"/api/sesiones/{sesion.token_qr}/asistencias/",
                datos,
                content_type="application/json",
            )
            f = c.post(
                f"/api/sesiones/{sesion.token_qr}/asistencias/firma/",
                {"registro_token": registro, "tipo": "asistencia", "firma": png},
                content_type="application/json",
            )
            return r.status_code, f.status_code

        estados = self.ejecutar_paralelo([enviar] * 12)
        self.assertTrue(
            all(r in (200, 201) and f in (200, 201) for r, f in estados), estados
        )
        self.assertEqual(Asistencias.objects.filter(sesion=sesion).count(), 1)
        self.assertEqual(Firmas.objects.filter(asistencia__sesion=sesion).count(), 1)
