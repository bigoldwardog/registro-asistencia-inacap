"""Regresión del contrato físico y de la importación del esquema anterior."""

import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import connection, IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone
from .models import (
    Usuarios,
    Asistentes,
    PlantillasSesion,
    Sesiones,
    Asistencias,
    Firmas,
    CampoSesion,
    ValorSesion,
    ConfiguracionInicial,
)
from .legado import importar, leer_sqlite, inventario


class MigracionNormativaTests(TestCase):
    def datos(self):
        fecha = "2026-11-13T14:49:43+00:00"
        return {
            "usuarios": [
                {
                    "id": 7,
                    "nombre": "María José de la Cruz Núñez",
                    "nombres": "",
                    "apellido_paterno": "",
                    "apellido_materno": "",
                    "correo": "historica@example.invalid",
                    "telefono": "",
                    "password_hash": "hash-historico-no-recalculado",
                    "rol": "ADMINISTRADOR",
                    "activo": 1,
                    "fecha_creacion": fecha,
                }
            ],
            "asistentes": [
                {
                    "id": 9,
                    "nombre": "Ana Compuesta Paterno Materno",
                    "nombres": "Ana Compuesta",
                    "apellido_paterno": "Paterno",
                    "apellido_materno": "Materno",
                    "rut": "12345678-5",
                    "telefono": "123",
                    "correo": "a@example.invalid",
                    "fecha_creacion": fecha,
                    "fecha_actualizacion": fecha,
                }
            ],
            "plantillas_sesion": [
                {
                    "id": 2,
                    "nombre": "Formato histórico",
                    "descripcion": "original",
                    "activa": 1,
                    "fecha_creacion": fecha,
                }
            ],
            "sesiones": [
                {
                    "id": 11,
                    "plantilla_id": 2,
                    "anfitrion_id": 7,
                    "nombre": "Actividad histórica",
                    "estado": "ABIERTA",
                    "token_qr": "qr-historico-estable",
                    "fecha_inicio": fecha,
                    "fecha_cierre": None,
                    "fecha_creacion": fecha,
                    "campos_definicion_json": json.dumps(
                        [
                            {
                                "nombre": "fecha",
                                "etiqueta": "Fecha",
                                "tipo": "fecha",
                                "orden": 1,
                            }
                        ]
                    ),
                    "campos_valores_json": '{"fecha":"2026-11-20"}',
                }
            ],
            "asistencias": [
                {
                    "id": 21,
                    "sesion_id": 11,
                    "asistente_id": 9,
                    "nombre_registrado": "Ana Compuesta Paterno Materno",
                    "nombres_registrados": "Ana Compuesta",
                    "apellido_paterno_registrado": "Paterno",
                    "apellido_materno_registrado": "Materno",
                    "rut_registrado": "12345678-5",
                    "correo_registrado": "a@example.invalid",
                    "telefono_registrado": "123",
                    "cargo_registrado": "Docente",
                    "campos_participante_json": '{"recepcion":"original"}',
                    "estado": "FIRMADO",
                    "registro_token": "token-estable",
                    "fecha_registro": fecha,
                    "fecha_firma": fecha,
                }
            ],
            "firmas": [
                {
                    "id": 30,
                    "asistencia_id": 21,
                    "imagen": b"firma-binaria-original\x00\xff",
                    "formato": "image/png",
                    "fecha_creacion": fecha,
                }
            ],
        }

    def test_importacion_conserva_identidades_ids_qr_password_y_firma(self):
        datos = self.datos()
        resumen, firmas = importar(datos)
        self.assertEqual(firmas, 1)
        u = Usuarios.objects.get(pk=7)
        self.assertEqual(u.nombres, "María José de la Cruz Núñez")
        self.assertEqual(u.apellido_paterno, "")
        self.assertEqual(u.password_hash, "hash-historico-no-recalculado")
        a = Asistencias.objects.get(pk=21)
        self.assertEqual(a.apellido_paterno_registrado, "Paterno")
        self.assertEqual(a.campos_participante_json, '{"recepcion":"original"}')
        self.assertEqual(a.sesion.token_qr, "qr-historico-estable")
        self.assertEqual(
            hashlib.sha256(bytes(a.firmas.imagen)).digest(),
            hashlib.sha256(datos["firmas"][0]["imagen"]).digest(),
        )
        self.assertEqual(
            json.loads(a.sesion.campos_valores_json), {"fecha": "2026-11-20"}
        )
        self.assertIsNotNone(ValorSesion.objects.get().fecha)
        self.assertIsNotNone(ConfiguracionInicial.objects.get(pk=1).completada_en)
        with self.assertRaises(ValidationError):
            importar(datos)
        self.assertEqual(Usuarios.objects.count(), 1)
        nuevo = Usuarios.objects.create(
            nombre="Siguiente",
            correo="siguiente@example.invalid",
            password_hash="x",
            rol="ANFITRION",
            activo=True,
        )
        self.assertGreater(nuevo.pk, 7)

    def test_fuente_sqlite_se_abre_solo_lectura(self):
        datos = self.datos()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "origen.db"
            with sqlite3.connect(ruta) as c:
                for entrada in inventario():
                    if entrada["table"] not in datos:
                        continue
                    columnas = [f["column"] for f in entrada["fields"]]
                    c.execute(
                        'CREATE TABLE "'
                        + entrada["table"]
                        + '" ('
                        + ",".join('"' + n + '"' for n in columnas)
                        + ")"
                    )
                    for fila in datos[entrada["table"]]:
                        claves = list(fila)
                        c.execute(
                            'INSERT INTO "'
                            + entrada["table"]
                            + '" ('
                            + ",".join('"' + n + '"' for n in claves)
                            + ") VALUES ("
                            + ",".join("?" for _ in claves)
                            + ")",
                            list(fila.values()),
                        )
            c.close()
            antes = hashlib.sha256(ruta.read_bytes()).digest()
            importar(leer_sqlite(ruta))
            self.assertEqual(hashlib.sha256(ruta.read_bytes()).digest(), antes)

    def test_legado_invalido_revierte_hasta_los_registros_previos(self):
        for error in ("fecha", "json", "fk"):
            with self.subTest(error=error):
                datos = self.datos()
                if error == "fecha":
                    datos["firmas"][0]["fecha_creacion"] = "fecha ilegible"
                elif error == "json":
                    datos["sesiones"][0]["campos_valores_json"] = "documento ilegible"
                else:
                    datos["asistencias"][0]["asistente_id"] = 999
                with self.assertRaises((ValidationError, IntegrityError)):
                    with transaction.atomic():
                        importar(datos)
                        connection.check_constraints()
                self.assertEqual(Usuarios.objects.count(), 0)
                self.assertEqual(Firmas.objects.count(), 0)
                self.assertEqual(CampoSesion.objects.count(), 0)

    def test_borrado_protegido_preserva_evidencia(self):
        importar(self.datos())
        for objeto in (
            Usuarios.objects.get(),
            Asistentes.objects.get(),
            Sesiones.objects.get(),
            Asistencias.objects.get(),
        ):
            with self.assertRaises(ProtectedError):
                objeto.delete()
        self.assertEqual(Firmas.objects.count(), 1)

    def test_campos_atomicos_fechas_y_actualizacion_parcial(self):
        importar(self.datos())
        s = Sesiones.objects.get()
        s.nombre = "Edición"
        s.campos_valores_json = '{"fecha":"2026-12-01"}'
        s.save(update_fields=["campos_valores_json"])
        s.refresh_from_db()
        self.assertEqual(s.nombre, "Actividad histórica")
        self.assertEqual(json.loads(s.campos_valores_json), {"fecha": "2026-12-01"})
        s.campos_valores_json = '{"fecha":"incorrecta"}'
        with self.assertRaises(ValidationError):
            s.save()
        s.refresh_from_db()
        self.assertEqual(json.loads(s.campos_valores_json), {"fecha": "2026-12-01"})

    def test_auditoria_del_esquema_fisico_y_claves_unicas(self):
        import io
        from django.core.management import call_command

        salida = io.StringIO()
        call_command("auditar_modelado", stdout=salida)
        self.assertIn("Modelado conforme", salida.getvalue())
        importar(self.datos())
        a = Asistencias.objects.get()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Asistencias.objects.create(
                    sesion=a.sesion,
                    asistente=a.asistente,
                    nombre_registrado="Duplicado",
                    rut_registrado="",
                    correo_registrado="",
                    telefono_registrado="",
                    estado="PENDIENTE_FIRMA",
                )
        valor = ValorSesion.objects.get()
        valor.texto = "dos valores"
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                valor.save()
