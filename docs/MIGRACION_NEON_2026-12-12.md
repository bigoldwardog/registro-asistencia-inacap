# Migración de Neon y publicación en Vercel — 12-12-2026

## Resultado

La demo pública quedó usando Django 5.2 LTS y el modelo normalizado sobre PostgreSQL 18.7 en Neon. MySQL 8 sigue siendo el motor previsto para la entrega al cliente; Neon conserva PostgreSQL.

Se conservaron las dos cuentas, sus hashes de contraseña y los tres campos de identidad, la actividad, las dos asistencias y las tres imágenes de firma, incluida la del anfitrión. Los identificadores y el token QR original se mantuvieron. Las sedes, áreas y permisos fueron importados sin restablecer las cuentas.

## Respaldo y ensayo

Se crearon respaldos completos con pg_dump 18.7 en formato personalizado, guardados fuera del repositorio y con permisos restringidos en la carpeta privada `Respaldos privados asistencia/neon-modelado-20261212`.

- `antes-modelado-ensayo.dump`: respaldo inicial de 35 tablas; restaurado en una base temporal y comparado por recuentos y huellas de todas las filas.
- `produccion-antes-esquema.dump`: respaldo de la base antes de crear las tablas nuevas.
- `produccion-copia-final.dump`: respaldo de 62 tablas durante el mantenimiento, antes de copiar los registros al modelo nuevo.
- `neon-modelado-final.dump`: respaldo completo posterior a la migración.

Las cadenas de conexión y las variables de Vercel se conservaron solo en la carpeta privada; no se incluyen en Git ni en este informe. La base temporal de ensayo se retiró al terminar.

## Verificación PostgreSQL

El ensayo pasó las auditorías de 27 tablas de negocio, 41 relaciones REL y 28 UK. También se ejecutaron **11 pruebas funcionales sobre PostgreSQL real**, completadas correctamente en 795.407 segundos desde el equipo local. Incluyen importación y reversión ante errores, identidad y firmas históricas, restricciones físicas, primera cuenta, errores y creación de roles, programación con sustitución del anfitrión y exportaciones con y sin firmas.

Esta verificación complementa las 90 pruebas MySQL y las 90 SQLite documentadas en PRUEBAS_MODELADO_2026-12-12.md. La latencia del enlace con Neon hace que las pruebas remotas tarden más que las locales. Dos pruebas adicionales verifican que el mantenimiento devuelve 503 antes de acceder a datos y que su valor predeterminado no altera el flujo normal.

## Cambio coordinado

1. Se preparó el despliegue nuevo de producción sin asignarle el dominio.
2. Se crearon las tablas nuevas sin borrar ni modificar las originales.
3. Se activó un despliegue de mantenimiento: HTTP 503, Retry-After y sin consultas a cuentas o sesiones.
4. Se bloquearon las escrituras en las tablas del modelo anterior y se tomó el respaldo final.
5. Se importaron 165 registros, verificando valores, recuentos y SHA-256 de las imágenes.
6. Se completaron catálogos y las auditorías física y de integridad.
7. Se promovió el despliegue normal y se comprobó el sitio público.
8. Se reactivaron los despliegues automáticos de Git después de validar el esquema.

Las tablas anteriores permanecen como archivo y ya no son las tablas activas. La función PostgreSQL `rechazar_escrituras_legado_modelado` y los triggers `trg_legado_modelado_archivado` impiden que una versión antigua escriba sobre ellas. No se congelaron las tablas técnicas compartidas de sesiones y caché. Las convenciones del modelo se auditan sobre las tablas activas de negocio; no se declara que las tablas archivadas o internas del framework tengan la misma nomenclatura.

## Comprobaciones en el dominio público

- Inicio y login: HTTP 200; configuración inicial cerrada y redirigida a login.
- Acceso autenticado a Administración, Panel anfitrión, Roles y permisos y Mi cuenta: HTTP 200.
- QR original y consulta pública de la actividad: HTTP 200.
- PDF con firmas: 30 271 bytes; PDF sin firmas: 12 009 bytes.
- Excel con firmas: 38 189 bytes; Excel sin firmas: 16 222 bytes.
- Registro de acta general PDF: 36 578 bytes.

Se comprobaron las cabeceras de los documentos descargados y se verificaron nuevamente los hashes de contraseñas y de las tres imágenes originales. Las sesiones temporales utilizadas para probar el acceso fueron eliminadas; no se crearon usuarios ni actividades ficticios en la base activa.

## Operación y recuperación

Las credenciales de las cuentas existentes y el enlace público no cambian. El mantenimiento se controló por despliegue; no quedó activado como variable permanente del proyecto.

Antes de aceptar nuevas escrituras, era posible volver a la versión anterior retirando los triggers de archivo y promoviendo el despliegue previo. **Después de crear registros en el modelo nuevo, volver solo al código anterior no conserva esos registros:** requiere un plan de sincronización o restauración. No borrar las tablas activas ni usar migrate zero para intentar revertir.

`importar_legado` sirve para versiones anteriores; las tablas archivadas no reciben los datos nuevos. Para una futura entrega de los datos actuales a MySQL debe exportarse el modelo normalizado vigente, no el archivo legado.
