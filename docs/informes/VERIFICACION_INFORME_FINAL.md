# Verificación del informe final

Fecha de corte: 12 de diciembre de 2026. Código funcional revisado: `d5c43d0`.

## Fuentes y alcance

Se actualizó el documento E2 entregado por el equipo, manteniendo proyecto, contraparte, integrantes, tipografía Aptos y banner institucional. Se sustituyeron las propuestas y los diagramas anteriores por el estado documentado del código. La estructura corresponde a los ocho apartados indicados por el profesor.

El Word es el entregable principal; la versión Markdown permite revisar cambios en Git. Los SVG y DOT permiten ampliar y mantener los diagramas. Cada FK del diccionario aparece una vez como relación en los tres grupos: 27 entidades propias, 41 REL; las entidades grises son referencias repetidas, no tablas adicionales.

## Ensayo de instalación sin datos del entorno de trabajo

Se clonó localmente el repositorio, sin hardlinks, en una carpeta temporal nueva. No se copiaron `.env`, bases SQLite ni datos privados. Se utilizó el intérprete del entorno ya instalado; no equivale a instalar todas las herramientas en otro computador. La receta de instalación del informe sí indica crear el entorno y ejecutar `pip install -r requirements.txt`.

Comandos ejecutados sobre esa copia, con el intérprete Python 3.13 del proyecto:

```text
python manage.py preparar_sistema
10 plantillas cargadas correctamente.
Sistema preparado. No se cargaron sesiones ni personas de prueba.

python manage.py check
System check identified no issues (0 silenced).

python manage.py auditar_modelado
Modelado conforme: 27 tablas de negocio, 41 relaciones registradas;
PK, FK, UK, prefijos y fechas verificados (sqlite).

python manage.py auditar_integridad
Integridad y estados correctos. No se modificaron datos.
```

Comprobación adicional con el cliente de vistas de Django, sobre la base temporal vacía:

```text
GET / 302 /configuracion-inicial/
GET /configuracion-inicial/ 200
Formulario de primera cuenta: True
```

Este ensayo no creó usuarios en Neon ni modificó el despliegue. Las 90 pruebas MySQL, 90 SQLite y 11 PostgreSQL seleccionadas corresponden a las verificaciones previas documentadas el mismo día; no se presentan como una nueva ejecución completa para este cambio documental.

## Capturas y revisión visual

`login-publicado.png` y `acceso-publico.png` son capturas reales del dominio Vercel tomadas el 12-12-2026 mediante navegador. Se conserva una vista de ventana estrecha para mostrar adaptación. No se obtuvo una sesión de las vistas internas mediante la herramienta de navegador; se declara esa limitación en el manual y se deja su captura como parte de la aceptación. No se reutilizan mockups como si fueran producción ni se publican asistentes, RUT, firmas o QR activos.

El Word se exportó con Microsoft Word y se rasterizó para revisar todas las páginas: encabezados, pie, tablas, imágenes y cortes. La página de actividades del ERD usa orientación horizontal para mejorar legibilidad. El PDF de revisión no forma parte del entregable solicitado.

## Pendientes que se declaran

- Aceptación del hosting MySQL de la institución y transferencia de cuentas, dominio y respaldo.
- Aviso de privacidad, consentimiento cuando corresponda, retención y procedimiento institucional de incidentes; RF09/HU05 no se declaran cumplidos íntegramente.
- Tiempos de 45 segundos y búsqueda inferior a dos segundos sin medición controlada.
- Matriz de dispositivos/accesibilidad y revisión de plantillas en Excel e impresora del cliente.
- Capturas internas actuales para completar la evidencia visual del manual durante aceptación.

No se modificaron funciones, datos activos ni credenciales para redactar el informe.
