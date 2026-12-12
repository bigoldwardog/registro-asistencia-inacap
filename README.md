# Sistema de registro de asistencia

Aplicación Django para programar actividades, iniciarlas con la firma del anfitrión, registrar asistentes mediante QR y exportar documentos PDF/XLSX. Conserva Nombres, Apellido paterno y Apellido materno por separado.

Demo publicada: https://registro-asistencia-inacap.vercel.app/ingresar/ . La demo usa PostgreSQL en Neon con el modelo normalizado. La entrega para el cliente admite MySQL 8.

## Informe final y estado de entrega

El [informe final de Salgado y Flores](docs/informes/INFORME_FINAL_Salgado_Flores.docx), actualizado al **12 de diciembre de 2026**, continúa E2 con los ocho apartados solicitados: resumen, alcance prometido/logrado, diseño y ERD final, despliegue, traspaso técnico, pruebas, manual por tareas y mantención. También está disponible en [Markdown](docs/informes/INFORME_FINAL_Salgado_Flores.md), con diagramas SVG ampliables y [evidencia de su revisión](docs/informes/VERIFICACION_INFORME_FINAL.md).

La demo académica está operativa; la entrega en el hosting MySQL del cliente y la transferencia de cuentas y respaldos siguen pendientes de aceptación. El informe distingue las pruebas verificadas de las metas aún no medidas. El aviso institucional de privacidad, consentimiento y política de retención de E2 requieren definición y validación; no se declara cumplimiento jurídico integral. Las capturas nuevas son vistas públicas reales; las capturas internas actuales quedan para la aceptación sin divulgar asistentes, firmas ni QR activos.

## Instalación y primer acceso

Python 3.13 y Django 5.2 LTS. MySQL 8 es el motor de entrega; SQLite se mantiene para desarrollo y PostgreSQL para compatibilidad con la demo.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py preparar_sistema
.\INICIAR_LOCAL.ps1
```

En una base nueva, abre `/configuracion-inicial/` desde cualquier equipo con acceso a la web. Crea directamente el primer superusuario, sin código de instalación ni cuenta predeterminada. Indica nombres, apellidos, correo, contraseña y una o varias sedes y áreas. El alta es transaccional y se cierra permanentemente tras crear la primera cuenta; reiniciar el servidor no la reabre.

Para MySQL, configura `DATABASE_URL` de forma privada antes de preparar el sistema. Consulta [instalación y migración MySQL](docs/MODELADO_MYSQL.md). Los archivos `.env` no se cargan automáticamente: el hosting o la consola deben proporcionar las variables. Nunca publiques sus valores.

`preparar_sistema` aplica migraciones, importa el esquema anterior si corresponde y carga catálogos. No crea personas ni actividades de prueba. En SQLite respalda antes de normalizar una base anterior; conserva sus tablas originales. `importar_legado` sirve para esquemas anteriores y un destino vacío, antes de cargar catálogos. Para trasladar los datos actuales de Neon a MySQL debe exportarse el modelo normalizado vigente: sus tablas archivadas no reciben registros nuevos y no son un origen actualizado. No ejecutes los SQL históricos `schema.sql` o `seed.sql` para instalar esta versión.

## Funciones

- Administración: actividades en curso, programadas, búsqueda, detalle y exportaciones sujetas a permisos.
- Panel anfitrión: programar, iniciar, consultar lista, completar desarrollo y cerrar. El QR existe desde la programación; el registro comienza después de la firma del anfitrión presente.
- Roles: consultar, crear, modificar observaciones, cerrar y exportar, cada uno con alcance Ninguna, Propias o Todas. Un control común restringe sedes y áreas. Solo cuentas con facultades de superusuario administran cuentas y roles; estas facultades también se delegan mediante roles.
- Cada perfil admite varias sedes y áreas. Mi cuenta permite modificarlas con confirmación de contraseña al guardar. Las actividades conservan su clasificación original.
- El asistente entra por QR sin cuenta, registra sus tres campos de identidad y firma desde su dispositivo. Se validan RUT, imágenes, duplicados e identificadores de envío. No hay consulta externa de RUT.
- Subsesiones consecutivas comparten QR y asistencia. Cada anfitrión firma al iniciar su subsesión. EPP añade la firma de devolución del participante; las otras plantillas no solicitan esta firma adicional.
- Cinco botones de exportación: acta general PDF, Excel con firmas, Excel sin firmas, PDF con firmas y PDF sin firmas. Las firmas no se visualizan en las listas; CSV está retirado.
- Borrado protegido, auditoría de cambios y bajas lógicas de subsesiones pendientes. Las relaciones no borran evidencia en cascada.

Se mantienen las diez plantillas, los documentos imprimibles de EPP/pañol y el registro de acta general adicional. El XLSX se valida estructuralmente con openpyxl; la revisión en la versión de Microsoft Excel del cliente sigue siendo una comprobación de entrega.

## Modelo de datos y verificación

El [diccionario físico](database/modelo_normativo.json) registra tablas de negocio en singular, prefijos propios de tres letras, PK BIGINT independientes, FK con nombre de destino y relaciones `REL_NNN` estables. Los formularios editables se almacenan en filas relacionales con valores tipados; las fechas usan DateTimeField. Las excepciones de evidencia histórica y las tablas técnicas del framework están explicadas en [el informe del modelo](docs/MODELADO_MYSQL.md).

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py auditar_modelado
.\.venv\Scripts\python.exe manage.py auditar_integridad
.\.venv\Scripts\python.exe manage.py test asistencia --noinput
node tests_frontend.cjs
```

Las pruebas crean una base independiente. En MySQL la cuenta de pruebas necesita acceso para crear y eliminar `test_<nombre_base>`; usa una instancia de pruebas, no la base del cliente. La matriz de roles incluye las 243 combinaciones de las cinco acciones, ámbitos, errores, reversión y pruebas concurrentes específicas de MySQL.

## Operación y documentación

El servidor `runserver` se usa para desarrollo. El hosting definitivo necesita HTTPS, secreto privado, dominio estable para los QR, estáticos y respaldos. [Guía Vercel](docs/DESPLIEGUE_VERCEL.md), [revisión de requisitos del cliente](docs/REVISION_ARQUITECTURA_CLIENTE.md), [galería](docs/capturas/GALERIA.html), [demo visual con datos ficticios](docs/propuesta-asistencia/index.html).

Los catálogos de organización están en `database/catalogo_organizacion.json`. Las áreas oficiales se agrupan mediante perfiles y roles; EEARTIC no se inventa como un área única. Cada combinación de sede y área seleccionada está permitida, sujeta al alcance de la acción.

Para recuperar una cuenta desde el servidor: `python manage.py recuperar_usuario --correo usuario@ejemplo.cl`; la contraseña se solicita de forma privada. Conserva respaldos fuera del repositorio y prueba su restauración antes de actualizar una instalación con datos.

Resultados y fallos corregidos: [informe de pruebas del modelo](docs/PRUEBAS_MODELADO_2026-12-12.md).

La [migración de Neon y publicación en Vercel](docs/MIGRACION_NEON_2026-12-12.md) se completaron conservando las cuentas, actividades, firmas y QR existentes.
