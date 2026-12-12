# Verificación del modelo y regresión — 12-12-2026

## Entorno y separación de datos

Python 3.13.15, Django 5.2.20, PyMySQL 1.2.4 y MySQL 8.0.46 real, InnoDB/utf8mb4. MySQL se ejecutó como proceso temporal en localhost:3307, sin servicio Windows ni exposición de red. Django creó bases de pruebas independientes. No se borraron ni migraron los datos de Neon.

La base local SQLite se respaldó antes de normalizarla. Se comprobó la preparación repetida y el alta inicial en una instalación antigua sin cuentas. Se mantuvieron Nombres, Apellido paterno y Apellido materno separados.

## Resultados

| Comprobación | Resultado |
|---|---|
| Batería completa MySQL | 90 pruebas, OK, 92.909 segundos. |
| Batería completa SQLite, tras corregir nomenclatura de FK | 90 pruebas, OK, 57.049 segundos; 4 casos concurrentes exclusivos de MySQL omitidos. |
| Auditoría reforzada y concurrencia MySQL tras migración 0002 | 10 pruebas, OK, 6.611 segundos. |
| Matriz de roles | Las 243 combinaciones de las cinco acciones, las nueve combinaciones de ámbitos y los casos inválidos completados dentro de la batería. |
| Concurrencia | 60 clientes de prueba registran y firman; 60 asistencias y 60 firmas persistidas. Doce reintentos simultáneos del mismo envío generan una sola asistencia y una sola firma. |
| Dos primeras cuentas simultáneas | Exactamente un superusuario base; sin cuentas parciales. |
| Dos administradores crean el mismo rol | Solo un rol, sus cinco ámbitos y un evento de auditoría. El otro envío obtiene un error controlado. |
| Copia SQLite a MySQL | 145 registros copiados; auditorías de modelo e integridad correctas. No había imágenes de firma en ese origen. |
| Copia PostgreSQL/Neon a MySQL | 165 registros copiados; 3 imágenes verificadas por SHA-256. Origen consultado con transacción consistente de solo lectura. |
| Auditoría física | 27 tablas de negocio, 41 FK REL, 28 UK; tipos, PK propias, nombres y ausencia de cascadas comprobados. |
| Instalación y restauración de flujo | Alta directa sin código, validaciones, CSRF, cierre permanente y preparación idempotente comprobados. |
| Frontend | `node tests_frontend.cjs`: OK, recuperación de envíos y conservación/descarte de borradores. |
| Configuración | `manage.py check`: sin incidencias; `makemigrations --check --dry-run`: sin cambios pendientes; comprobación de producción incluida en la batería. |

Los 243 escenarios de permisos son subcasos de una prueba: no se suman artificialmente al número de métodos de prueba. Los 60 clientes concurrentes pasan por las vistas Django y MySQL real; no constituyen una medición de capacidad de red ni de límites de Vercel.

## Fallos encontrados y corregidos

- Una restricción CHECK sobre una PK autoincremental y una clave única sobre TEXT impedían crear correctamente el esquema MySQL.
- Colocar una columna generada antes de la PK impedía recuperar el identificador después de INSERT en MySQL. Se corrigió el orden y se probaron perfiles, altas y subsesiones.
- La auditoría de devoluciones intentaba serializar fechas nativas sin un codificador de fechas. Se corrigió y se repitieron EPP, pañol y exportaciones.
- El cambio a modelos gestionados requería conservar explícitamente la unicidad asistencia/actividad/persona y las restricciones de estado del SQL anterior.
- Borrar lógicamente la última subsesión permitía reutilizar su orden y chocar con una UK. Ahora se asigna después del máximo histórico, incluyendo las dadas de baja.
- Una instalación antigua sin cuentas podía intentar importar dos veces. Una marca DATETIME de normalización evita ese segundo intento sin bloquear la creación inicial.
- Las reconstrucciones de SQLite usaban nombres temporales de tabla y perdían las etiquetas REL. Se corrigió el adaptador y se añadió una migración incremental. La auditoría verifica ahora las etiquetas dentro del DDL SQLite y la existencia física de todas las UK.
- Abrir o guardar Roles y permisos ejecutaba una reparación de todos los roles. Se retiró ese trabajo de la solicitud web; la preparación de catálogos pertenece a la instalación.
- Se reforzaron las validaciones de estructuras de formulario, decimales y errores controlados, y el cierre de conexiones de origen SQLite.

## Evidencia histórica y reversión

El importador compara los valores copiados y los recuentos, verifica los blobs de firmas y conserva IDs, hashes de contraseñas y tokens QR. Las pruebas provocan fechas ilegibles, JSON inválido y referencias inexistentes y comprueban la reversión de la importación. También comprueban que el archivo SQLite de origen conserva el mismo hash y que las relaciones protegidas no eliminan firmas.

Las pruebas funcionales recorren las diez plantillas, programación, sustitución del anfitrión al iniciar, firmas móviles, registro idempotente, permisos por propiedad/sede/área, revocación, observaciones con conflicto, subsesiones y exportaciones PDF/XLSX con y sin firmas.

## Límites y estado de publicación

Las convenciones se auditan en las tablas de negocio; las tablas internas de Django conservan el esquema del framework. Las excepciones de snapshots, compatibilidad y texto narrativo están documentadas en [MODELADO_MYSQL.md](MODELADO_MYSQL.md). No se recibió un PDM específico de asistencia.

La validación descrita se completó antes del commit/push solicitado posteriormente. No se desplegó este cambio: la demo Vercel/Neon conserva su versión y sus datos. Los despliegues automáticos de Git están temporalmente desactivados en vercel.json hasta coordinar la migración. La migración de producción requiere respaldo y mantenimiento coordinados antes de publicar la versión nueva. La revisión visual en el Microsoft Excel del cliente y la prueba de aceptación en su hosting MySQL concreto siguen siendo parte de la entrega.

La instancia MySQL temporal se detuvo al terminar y se retiraron sus binarios, credenciales sintéticas y copias de datos. Se conservaron los resultados; las bases originales no se eliminaron.
