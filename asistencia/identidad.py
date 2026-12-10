"""Identidad estructurada; nunca deducir apellidos a partir de texto histórico."""
from django.core.exceptions import ValidationError

CAMPOS = ('nombres', 'apellido_paterno', 'apellido_materno')
ETIQUETAS = ('Nombres', 'Apellido paterno', 'Apellido materno')


def nombre_completo(datos):
    return ' '.join(str(datos.get(c, '')).strip() for c in CAMPOS if str(datos.get(c, '')).strip())


def validar_identidad(datos):
    resultado = {}
    for clave, etiqueta in zip(CAMPOS, ETIQUETAS):
        valor = datos.get(clave, '')
        if not isinstance(valor, str) or len(valor) > 150 or any(ord(c) < 32 for c in valor):
            raise ValidationError(f'{etiqueta} admite hasta 150 caracteres, sin saltos de línea.')
        valor = ' '.join(valor.split())
        if not valor and clave != 'apellido_materno':
            raise ValidationError(f'Completa {etiqueta}.')
        resultado[clave] = valor
    return resultado


def identidad_de(persona):
    return {clave: getattr(persona, clave, '') for clave in CAMPOS}
