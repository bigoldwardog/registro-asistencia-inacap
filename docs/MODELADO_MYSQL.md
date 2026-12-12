# Modelo de datos e instalación MySQL

Revisión: 12-12-2026. Referencias: Manual_Modelado_Bases_de_Datos.docx y Reglas de Arquitectura de Software (INACAP).docx entregados por el cliente.

## Alcance comprobable

Los adjuntos son reglas generales; no incluyen un PDM ni un diagrama específico del sistema de asistencia. Se aplica el manual al modelo de negocio existente, conservando los flujos aprobados y los tres campos de identidad. Las menciones del otro documento a Lagies, BUK, ERP, JWT, 2FA e integraciones no se presentan como funciones implementadas por este cambio de modelo.

El proyecto usa Python 3.13, Django 5.2 LTS, PyMySQL y MySQL 8.0. Se conserva SQLite para desarrollo y el adaptador PostgreSQL para la demo existente. La instancia MySQL usada en las pruebas es 8.0.46, con InnoDB, utf8mb4 y modo estricto. Se necesita MySQL 8.0.16 o posterior para que CHECK se aplique; la entrega debe verificarse en la versión exacta del hosting del cliente. MariaDB no se declara validado por estas pruebas.

## Convenciones físicas

- 27 tablas de negocio singulares, en minúsculas y ASCII, con prefijos únicos de tres letras.
- Cada tabla tiene su PK propia `<prefijo>_id`, BIGINT. Los perfiles, contextos y programaciones ya no comparten la PK con usuario o actividad.
- Las FK conservan el nombre de la PK referida. Referencias repetidas a usuario añaden el sufijo de la función, por ejemplo `usu_id_creador`.
- 41 relaciones registradas `REL_001` a `REL_041` en el diccionario. No renumerar relaciones existentes; asignar el siguiente número a las nuevas. Las UK usan `UK_<PREFIJO>_<DESCRIPCION>`.
- Fechas de actividad, registro, firmas, auditoría e instalación usan DATETIME. Los campos de formulario de tipo fecha también usan DATETIME, representados a medianoche de Chile y devueltos como fecha local.
- Relaciones protegidas con `PROTECT` en ORM y sin CASCADE ni SET NULL físicos. Las firmas y su evidencia no desaparecen por eliminar una entidad referida.
- Puentes de sedes/áreas de perfiles y permisos son modelos explícitos con BIGINT y UK propias. No se almacenan identificadores separados por comas.
- El primer superusuario base y la única subsesión abierta por actividad se garantizan con columnas generadas y claves únicas portables, además de transacciones. No se usan índices únicos condicionales ignorados por MySQL.

[Diccionario de tablas, columnas, relaciones y UK](../database/modelo_normativo.json). [Diagrama de relaciones](MODELO_RELACIONES.md). El [DDL MySQL generado](../database/modelo_mysql.sql) se entrega como referencia; la instalación se realiza mediante migraciones Django.

Los adaptadores de `config/db/` personalizan únicamente la nomenclatura de restricciones del modelo de negocio. Las migraciones antiguas permanecen como referencia; la nueva línea activa está en `asistencia/migraciones_normalizadas`. No se modifica una migración histórica ya publicada para fingir que una base existente tiene el esquema nuevo.

## Normalización y conservación de evidencia

Los campos editables de las actividades se descomponen en `campo_sesion` y `valor_sesion`. Los de las subsesiones usan `valor_subsesion`. Cada valor es texto, decimal o fecha nativa; una restricción impide almacenar dos tipos a la vez. La API conserva su contrato JSON, construido al consultar estas filas; el JSON de valores editables ya no es una columna física de sesión o subsesión.

Se documentan estas desnormalizaciones deliberadas, permitidas por el manual cuando existe una justificación:

1. Las asistencias conservan la identidad y contacto presentados al registrarse, independientes del perfil reutilizable. Cambiar la cuenta no reescribe la nómina ya firmada.
2. `nombre` y `nombre_registrado` son copias de presentación y compatibilidad. Las altas y ediciones los construyen desde Nombres, Apellido paterno y Apellido materno. `auditar_integridad` comprueba su concordancia. Un nombre histórico sin partes se conserva entero en Nombres; no se adivinan apellidos.
3. Los documentos JSON de anfitrión firmado, recepción original e historial de auditoría son instantáneas de evidencia. No se usan como sustitutos de relaciones de permisos ni del perfil vigente. Las fechas operativas de esos eventos también tienen sus propias columnas DATETIME.
4. La sede y área principales del perfil se conservan como selección preferente de compatibilidad, junto a pertenencias múltiples. `guardar_perfil` actualiza ambas en la misma transacción; no reclasifica actividades históricas.
5. Los ámbitos antiguos por acción se conservan porque podían ser diferentes. El control común actual actualiza las cinco reglas de forma atómica. No se amplían permisos de un rol histórico al importarlo.
6. La descripción de materiales/EPP sigue siendo un campo narrativo de la plantilla firmada, no un catálogo de inventario ni una lista de FK. No se interpreta texto libre para inventar artículos, existencias o cantidades. Una futura gestión individual de stock requiere entidades de materiales y movimientos y un formulario específico.

Las tablas técnicas de Django —autenticación administrativa, content types, sesiones, historial de migraciones y caché— conservan su esquema oficial. No se renombra `django_migrations` ni se parchean los modelos internos del framework. **La auditoría de nomenclatura cubre las 27 tablas de negocio, no esas tablas técnicas.** Si el cliente exige prefijar también las tablas internas de terceros, esta excepción requiere su aceptación o una especificación adicional; no se declara una conformidad global inexistente.

## Instalación nueva en MySQL

1. El operador crea una base vacía utf8mb4/InnoDB y un usuario con acceso solo a ella. La instalación requiere permisos de DDL; la cuenta de ejecución puede restringirse después según la operación acordada.
2. En el entorno del hosting configura, de forma privada:

```text
DATABASE_URL=mysql://USUARIO:CONTRASENA_CODIFICADA@HOST:3306/BASE
DJANGO_ENV=production
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=<secreto aleatorio estable>
PUBLIC_SITE_URL=https://DOMINIO
DJANGO_ALLOWED_HOSTS=DOMINIO
DJANGO_CSRF_TRUSTED_ORIGINS=https://DOMINIO
MYSQL_SSL_CA=<ruta al certificado CA si la conexión remota lo requiere>
```

No copiar una URL real al README ni al historial de consola. La contraseña de una URL debe estar codificada correctamente. Los archivos `.env` no se cargan por sí solos.

3. Instala `requirements.txt` en Python 3.13 y ejecuta:

```powershell
python manage.py preparar_sistema
python manage.py auditar_modelado
python manage.py auditar_integridad
python manage.py collectstatic --noinput
```

4. Configura la aplicación WSGI del hosting apuntando a `config.wsgi:application`, su directorio estático y HTTPS. No uses runserver como servicio definitivo.
5. En una base nueva, el cliente abre `/configuracion-inicial/` desde cualquier equipo, crea el superusuario y elige una o varias sedes y áreas. No hay código de producto ni contraseña predeterminada. La marca de instalación impide volver a abrir el alta al reiniciar o desactivar cuentas.

## Migrar desde SQLite o PostgreSQL

Realiza el cambio con la aplicación en mantenimiento: un respaldo consistente no incluye nuevas inscripciones que lleguen después de tomarlo. Conserva también el código anterior y sus dependencias para restaurar el conjunto.

**Recomendado: destino separado y vacío.** No ejecutar `preparar_sistema` antes de importar en ese destino, porque cargaría catálogos.

```powershell
# DATABASE_URL debe apuntar al destino MySQL vacío.
python manage.py migrate --noinput
python manage.py importar_legado --sqlite RUTA_AL_RESPALDO.db
# Alternativa: URL PostgreSQL de origen en una variable privada distinta.
python manage.py importar_legado --postgres-env LEGACY_DATABASE_URL
python manage.py preparar_sistema
python manage.py auditar_modelado
python manage.py auditar_integridad
```

El origen SQLite se abre en modo solo lectura. El origen PostgreSQL usa una transacción consistente REPEATABLE READ READ ONLY. No se borra ni modifica el origen. El importador conserva PK, relaciones, QR, hashes de contraseñas y blobs de firma. Compara los valores importados, los recuentos y SHA-256 de imágenes; ante un dato ilegible, duplicado o FK inválida revierte las escrituras del destino. No inventa horarios, anfitriones ni firmas históricas. Se rechaza un destino ya poblado.

`preparar_sistema` también puede reconocer tablas antiguas en la misma base y copiarlas a las nuevas antes de sembrar catálogos. En SQLite genera un respaldo mediante la API de SQLite antes de cambiar el esquema. Las tablas antiguas se mantienen: no son las tablas activas de esta versión y no deben editarse para intentar cambiar datos actuales. No repetir una importación sobre un destino ya usado.

La migración mantiene los nombres conocidos por la API y la clasificación de actividades. Después de comprobar la copia, prueba login, permisos, QR, firmas, PDF y XLSX antes de cambiar la URL de conexión de producción. Para revertir, detén escrituras y vuelve al respaldo y al código anterior; no ejecutes `migrate ... zero`, porque eso eliminaría tablas del destino.

## Demo Vercel/Neon

La demo quedó migrada al modelo normalizado en PostgreSQL y publicada en Vercel el 12-12-2026. Neon no se sustituyó por MySQL. Se conservaron los datos y las tablas anteriores, protegidas contra escrituras de versiones antiguas. Los respaldos, el ensayo de restauración y las comprobaciones públicas se describen en MIGRACION_NEON_2026-12-12.md. Las futuras migraciones requieren el mismo procedimiento coordinado; no publicar código incompatible con el esquema activo.

## Pruebas reproducibles

```powershell
python manage.py test asistencia --noinput
node tests_frontend.cjs
```

Sin DATABASE_URL se usa SQLite de pruebas. Con una DATABASE_URL de MySQL aislado, Django crea `test_<base>` y ejecuta también los casos concurrentes específicos de MySQL. Nunca apuntar la batería a una cuenta compartida con el cliente. Las pruebas usan identidades y firmas sintéticas; el ensayo con copias históricas se describe en el informe de resultados.


Para mantener el diccionario al modificar modelos: ejecutar `python manage.py registrar_modelado`, revisar el diff y después generar la migración. `python manage.py registrar_modelado --comprobar` detecta diferencias sin escribir. Los números retirados quedan reservados en el registro.

La marca `normalizada_en` distingue una importación ya completada de una instalación anterior sin cuentas; no cierra el primer registro. La migración normalizada 0002 conserva los nombres REL al reconstruir tablas SQLite y es una operación vacía en MySQL/PostgreSQL.

`importar_legado` está destinado al modelo anterior. Las tablas archivadas de Neon no incluyen los registros nuevos creados después de la migración; no usarlas para trasladar datos actuales a otro hosting.
