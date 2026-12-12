"""Adaptadores JSON de la API sobre valores relacionales y fechas nativas."""

import json
from datetime import datetime, date, time
from decimal import Decimal
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import models, transaction, router
from django.utils import timezone
from .domain import CHILE


def contenido(texto, tipo):
    try:
        valor = json.loads(texto) if isinstance(texto, str) else texto
    except (TypeError, ValueError):
        raise ValidationError("Los datos del formulario no son válidos.")
    if not isinstance(valor, tipo):
        raise ValidationError("La estructura del formulario no es válida.")
    return valor


def serializar_valor(valor):
    if valor.fecha is not None:
        return timezone.localtime(valor.fecha, CHILE).date().isoformat()
    if valor.numero is not None:
        return (
            format(valor.numero, "f").rstrip("0").rstrip(".")
            if "." in format(valor.numero, "f")
            else str(valor.numero)
        )
    return valor.texto or ""


def tipar(valor, tipo):
    if not isinstance(valor, str):
        raise ValidationError("El valor de un campo debe ser texto.")
    if not valor:
        return {"texto": "", "fecha": None, "numero": None}
    try:
        if tipo == "fecha":
            return {
                "texto": None,
                "fecha": timezone.make_aware(
                    datetime.combine(date.fromisoformat(valor), time.min), CHILE
                ),
                "numero": None,
            }
        if tipo == "numero":
            numero = Decimal(valor)
            if (
                not numero.is_finite()
                or abs(numero) >= Decimal("1e18")
                or numero.as_tuple().exponent < -6
            ):
                raise ValueError()
            return {"texto": None, "fecha": None, "numero": numero}
    except (ValueError, ArithmeticError):
        raise ValidationError("El valor no corresponde al tipo del campo.")
    return {"texto": valor, "fecha": None, "numero": None}


def modelo(nombre):
    return apps.get_model("asistencia", nombre)


class FormularioRelacional:
    _documentos_relacionales = ()

    def __init__(self, *args, **kwargs):
        pendientes = {
            k: kwargs.pop(k) for k in self._documentos_relacionales if k in kwargs
        }
        super().__init__(*args, **kwargs)
        self._documentos_pendientes = pendientes

    def refresh_from_db(self, *args, **kwargs):
        super().refresh_from_db(*args, **kwargs)
        self._documentos_pendientes = {}

    def _leer_documento(self, nombre):
        if nombre in self._documentos_pendientes:
            return self._documentos_pendientes[nombre]
        if not self.pk:
            return "[]" if nombre == "campos_definicion_json" else "{}"
        if nombre == "campos_definicion_json":
            campos = (
                modelo("CampoSesion")
                .objects.filter(sesion_id=self.pk)
                .order_by("orden", "id")
            )
            datos = [
                {
                    "nombre": c.clave,
                    "etiqueta": c.etiqueta,
                    "tipo": c.tipo,
                    "obligatorio": c.obligatorio,
                    "orden": c.orden,
                    "etapa": c.etapa,
                }
                for c in campos
            ]
        elif nombre == "campos_valores_json":
            datos = {
                v.campo.clave: serializar_valor(v)
                for v in modelo("ValorSesion")
                .objects.filter(campo__sesion_id=self.pk)
                .select_related("campo")
                .order_by("campo__orden", "id")
            }
        else:
            datos = {
                v.clave: serializar_valor(v)
                for v in modelo("ValorSubSesion")
                .objects.filter(subsesion_id=self.pk)
                .order_by("id")
            }
        return json.dumps(datos, ensure_ascii=False)

    def _asignar_documento(self, nombre, valor):
        contenido(valor, list if nombre == "campos_definicion_json" else dict)
        self._documentos_pendientes[nombre] = valor

    def save(self, *args, **kwargs):
        pendientes = self._documentos_pendientes.copy()
        # Validar antes de escribir la fila principal, incluida una creación nueva.
        for k, v in pendientes.items():
            datos = contenido(v, list if k == "campos_definicion_json" else dict)
            if k == "campos_definicion_json":
                claves = []
                for campo in datos:
                    if (
                        not isinstance(campo, dict)
                        or not isinstance(campo.get("nombre"), str)
                        or not 1 <= len(campo["nombre"]) <= 100
                    ):
                        raise ValidationError(
                            "La definición contiene un campo inválido."
                        )
                    if (
                        not isinstance(campo.get("etiqueta", campo["nombre"]), str)
                        or len(campo.get("etiqueta", campo["nombre"])) > 200
                    ):
                        raise ValidationError("La etiqueta de un campo no es válida.")
                    claves.append(campo["nombre"])
                if len(set(claves)) != len(claves):
                    raise ValidationError("Hay campos repetidos en el formulario.")
            elif any(
                not isinstance(clave, str)
                or not 1 <= len(clave) <= 100
                or not isinstance(valor, str)
                or len(valor) > 10000
                for clave, valor in datos.items()
            ):
                raise ValidationError("El formulario contiene un valor inválido.")
        campos = kwargs.get("update_fields")
        if campos is not None:
            pendientes = {k: v for k, v in pendientes.items() if k in campos}
            kwargs["update_fields"] = [
                k for k in campos if k not in self._documentos_relacionales
            ]
        alias = kwargs.get("using") or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=alias):
            if self.pk and pendientes:
                type(self)._base_manager.using(alias).select_for_update().filter(
                    pk=self.pk
                ).exists()
            super().save(*args, **kwargs)
            if "campos_definicion_json" in pendientes:
                definiciones = contenido(pendientes["campos_definicion_json"], list)
                for i, campo in enumerate(definiciones):
                    modelo("CampoSesion").objects.using(alias).update_or_create(
                        sesion_id=self.pk,
                        clave=campo["nombre"],
                        defaults={
                            "etiqueta": campo.get("etiqueta", campo["nombre"]),
                            "tipo": campo.get("tipo", "texto"),
                            "obligatorio": bool(campo.get("obligatorio", False)),
                            "orden": campo.get("orden", i),
                            "etapa": campo.get("etapa", "apertura"),
                        },
                    )
            if "campos_valores_json" in pendientes:
                valores = contenido(pendientes["campos_valores_json"], dict)
                for clave, valor in valores.items():
                    campo, _ = (
                        modelo("CampoSesion")
                        .objects.using(alias)
                        .get_or_create(
                            sesion_id=self.pk,
                            clave=clave,
                            defaults={
                                "etiqueta": clave.replace("_", " "),
                                "tipo": "texto",
                                "orden": 999,
                            },
                        )
                    )
                    modelo("ValorSesion").objects.using(alias).update_or_create(
                        campo=campo, defaults=tipar(valor, campo.tipo)
                    )
                modelo("ValorSesion").objects.using(alias).filter(
                    campo__sesion_id=self.pk
                ).exclude(campo__clave__in=valores).delete()
            if "campos_json" in pendientes:
                valores = contenido(pendientes["campos_json"], dict)
                tipos = (
                    dict(
                        self.plantilla.camposplantilla_set.values_list("nombre", "tipo")
                    )
                    if self.plantilla_id
                    else {}
                )
                for clave, valor in valores.items():
                    modelo("ValorSubSesion").objects.using(alias).update_or_create(
                        subsesion_id=self.pk,
                        clave=clave,
                        defaults=tipar(valor, tipos.get(clave, "texto")),
                    )
                modelo("ValorSubSesion").objects.using(alias).filter(
                    subsesion_id=self.pk
                ).exclude(clave__in=valores).delete()
        for clave in pendientes:
            self._documentos_pendientes.pop(clave, None)


def documento(nombre):
    return property(
        lambda self: self._leer_documento(nombre),
        lambda self, valor: self._asignar_documento(nombre, valor),
    )
