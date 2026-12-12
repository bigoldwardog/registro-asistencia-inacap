# Registro Digital de Asistencia y Firmas para Eventos

INFORME FINAL — CONTINUACIÓN DE E2

Proyecto Integrado
Ronald Salgado y Enzo Flores
Contraparte: Pablo Pesce
Fecha de corte: 12 de diciembre de 2026

Sistema web para programar sesiones y actividades, registrar asistencia y firmas desde teléfonos y recuperar documentos imprimibles.

[Sistema desplegado: acceso de usuarios](https://registro-asistencia-inacap.vercel.app/ingresar/)

[Repositorio oficial de la asignatura](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia)

[Repositorio de desarrollo y origen del despliegue](https://github.com/bigoldwardog/registro-asistencia-inacap)

URL pública: https://registro-asistencia-inacap.vercel.app/ingresar/

Repositorio oficial: https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia

Versión funcional revisada: d5c43d0. Este documento actualiza el informe entregado en la etapa E2; no presenta la demo académica como instalación definitiva de la institución.

# 1. Portada y resumen ejecutivo

El proyecto reemplaza la captura manual inicial de asistencia por un flujo web accesible mediante QR. La contraparte solicitó conservar documentos equivalentes a las listas físicas para archivo e impresión; por eso el resultado combina registro digital y exportaciones, sin prometer eliminar todo uso de papel.

La versión publicada permite programar una actividad y obtener su QR antes del inicio. Al comenzar, se identifica y firma el anfitrión que efectivamente está presente; luego los participantes registran sus datos y firman desde el teléfono. Se conservan por separado Nombres, Apellido paterno y Apellido materno. Las subsesiones comparten asistencia y permiten anfitriones distintos; EPP incorpora confirmación de devolución cuando la plantilla lo solicita.

La administración dispone de roles configurables por acción, propiedad, sedes y áreas académicas; cada perfil admite varias sedes y áreas. Se generan PDF y XLSX con o sin firmas, además del registro de acta general exclusivamente en PDF. El sistema fue demostrado en clase con teléfonos y datos móviles, según la experiencia comunicada por el equipo. Esa actividad fue una demostración funcional informal, no una aceptación contractual ni una medición de rendimiento.

La demo funciona en Vercel y PostgreSQL de Neon. MySQL 8 es el motor previsto para la infraestructura del cliente y fue ensayado de manera aislada. La migración normalizada de Neon conservó cuentas, actividad, asistencias, firmas y QR. Falta validar el hosting concreto de la contraparte, formalizar la custodia de cuentas y datos y completar la aprobación institucional del aviso de privacidad y la retención.

## Cómo leer este informe

Los apartados 2 y 6 distinguen lo implementado, lo probado y lo pendiente. El apartado 3 sustituye los diagramas antiguos por el diseño vigente. Los apartados 4 y 5 permiten continuar el proyecto sin depender de la memoria del equipo. El manual del apartado 7 sigue tareas de usuario. Las fuentes técnicas se identifican al final del apartado 8.

# 2. Cumplimiento de alcance: lo prometido y lo logrado

La línea base es el documento E2 suministrado. Aunque anuncia doce historias, desarrolla explícitamente HU01–HU05; no se reconstruyen historias inexistentes a partir de referencias parciales. Tampoco se adjuntó una matriz independiente de alcance aprobada. La comparación siguiente utiliza los RF y RNF efectivamente escritos en ese informe.

| E2 | Resultado final y evidencia | Estado |
|---|---|---|
| RF01 y RF06: QR y enlace por sesión | QR estable desde la programación, afiche PDF y acceso móvil sin instalar una aplicación. HU01 conservada. | Implementado y probado |
| RF02: formulario de asistente | RUT y datos según plantilla, identidad en tres campos, validaciones y recuperación de registro para revisión. HU02 ampliada. | Implementado y probado |
| RF03: firma táctil | La firma principal pasa de la tablet del anfitrión al dispositivo del asistente. Canvas no vacío y persistencia verificadas. | Cambio solicitado; probado |
| RF04: validar RUT | Validación de estructura y dígito verificador. No verifica identidad civil ni consulta un rutificador externo. | Implementado, alcance limitado |
| RF05: gestionar eventos | Programar, iniciar con anfitrión efectivo y firma, completar desarrollo y cerrar. Se conserva creador y hora real. HU04 ampliada. | Implementado y probado |
| RF07: lista en tiempo real | Lista con actualización periódica aproximada de tres segundos; no se utiliza WebSocket ni garantía de tiempo real estricto. | Implementado con precisión de alcance |
| RF08: buscar sesiones | Filtros por persona/actividad, tipo, anfitrión y fechas; acceso restringido por permisos. | Implementado y probado |
| RF09 y HU05: privacidad/consentimiento | Controles de acceso y protección de respuestas privadas; no se ha aprobado ni implementado el aviso institucional con casilla de consentimiento exigida en E2. | Pendiente parcial |
| RF10: exportar | Cinco botones: acta general PDF, PDF con/sin firmas, Excel con/sin firmas. CSV retirado por decisión de la contraparte. | Implementado y probado |

## 2.1. Cambios, exclusiones y metas no medidas

| Compromiso o cambio | Cierre al 12-12-2026 |
|---|---|
| RNF01, adaptación móvil | Demostración con teléfonos y pruebas funcionales; queda pendiente una matriz completa de dispositivos, navegadores y accesibilidad. |
| RNF02, registro inferior a 45 segundos | No existe un ensayo cronometrado controlado que permita declarar cumplida esta meta. |
| RNF03, protección de datos | Hay HTTPS, autenticación, permisos, CSRF y evidencia protegida. Esto no acredita cumplimiento jurídico integral; faltan revisión institucional, retención y protocolo de incidentes. |
| RNF04, HTTPS | Cumplido en el dominio público de demostración. HTTP local se utiliza únicamente para desarrollo. |
| RNF05, disponibilidad | Sitio desplegado y usado en clase; no hay SLA institucional ni ensayo prolongado que garantice disponibilidad continua. |
| RNF06, búsquedas inferiores a dos segundos | No medido con un volumen y una red representativos. No se declara cumplido como objetivo cuantitativo. |
| Ampliaciones acordadas | Subsesiones, programación, firma inicial del anfitrión, roles delegables, perfil multisede/multiárea y exportaciones imprimibles. |
| Fuera del alcance actual | Aplicación móvil nativa, funcionamiento sin conexión, API externa de identidad, firma electrónica certificada, inventario de stock de pañol y entrega en hosting institucional ya aceptada. |

Las diez plantillas disponibles cubren asistencia, participación, visita, seguro escolar en terreno, entrevista, acta simple, acta detallada, seguro para proyecto de título, EPP y solicitud de materiales/equipo a pañol. Las dos últimas son formularios y documentos: no constituyen un sistema completo de inventario. La firma dibujada es evidencia del registro y no se presenta como firma electrónica avanzada.

# 3. Actualización del diseño respecto de E2

## 3.1. Arquitectura y ciclo de una actividad

Se mantiene Django con HTML, CSS y JavaScript; no se añadió una SPA ni un backend Node. La diferencia relevante es el paso desde SQLite de desarrollo a una demo persistente en PostgreSQL, junto con compatibilidad real de MySQL 8 para la entrega. Los documentos se producen bajo demanda y las firmas permanecen en la base, no en el disco efímero de Vercel.

Figura 1. Despliegue y responsabilidades vigentes. Fuente: config/settings.py, vercel.json y módulos de exportación.

![Figura 1. Despliegue y responsabilidades vigentes. Fuente: config/settings.py, vercel.json y módulos de exportación.](arquitectura.png)

Programada → Abierta → Cerrada. El creador queda registrado al programar. El anfitrión previsto no reemplaza al anfitrión efectivo: el segundo se confirma y firma al iniciar. El QR ya puede imprimirse, pero antes del inicio no acepta asistentes. El cierre bloquea nuevas inscripciones; las observaciones se conservan y actualizan bajo sus permisos específicos.

Las subsesiones pertenecen a una actividad principal, se ordenan y comparten lista y QR. Cada inicio registra su anfitrión. Solo una plantilla que requiera otra evidencia, como devolución de EPP, solicita una segunda firma al participante. La baja de subsesiones pendientes es lógica y no destruye la evidencia anterior.

## 3.2. Roles, propiedad y organización

Los cuatro actores fijos del diseño temprano se sustituyen por roles configurables. Hay cinco acciones independientes: consultar, crear, modificar observaciones, cerrar y exportar. Cada acción admite Ninguna, Propias o Todas; el control común de sedes y áreas se aplica al conjunto. Todas no equivale a superar los límites organizacionales: esos límites también deben permitir la sede y el área de la actividad.

| Concepto | Regla final |
|---|---|
| Perfil | Una o varias sedes y áreas mediante tablas puente. Las preferencias principales no sustituyen a las pertenencias múltiples. |
| Sedes y áreas permitidas | Del perfil, seleccionadas o todas. La selección común simplifica la interfaz; se mantienen ámbitos por acción en el modelo para compatibilidad. |
| Propias | La propiedad de la actividad se evalúa en el servidor, no por ocultar botones en el navegador. |
| Facultades de superusuario | Acceso completo y administración de cuentas/roles. Se pueden asignar mediante un rol; prevalecen sobre los límites configurados. |
| Primera cuenta | Alta directa en base nueva, sin código de instalación ni contraseña predeterminada. La marca de finalización impide reabrirla al reiniciar. |
| Mi cuenta | Datos visibles con sesión autenticada; cambios confirmados con contraseña. Permite modificar pertenencias de sede y área según el flujo solicitado. |

EEARTIC no se incorpora como un área ficticia única. El perfil puede reunir Energía; Automatización, Electrónica y Robótica; e Informática, Ciberseguridad y Telecomunicaciones, conforme al catálogo vigente del sistema. La asociación de varias sedes y áreas autoriza sus combinaciones; no modela una lista de pares sede-área exclusivos.

## 3.3. Modelo físico y excepciones deliberadas

El modelo activo contiene 27 tablas de negocio, 41 relaciones REL y 28 claves UK auditadas. Usa nombres singulares, prefijos de tres letras, PK BIGINT propias, fechas nativas, relaciones explícitas y borrado protegido. Los valores de formularios se almacenan en filas relacionales tipadas. Los diagramas siguientes se generan desde database/modelo_normativo.json; muestran PK, FK y cardinalidad de cada relación, sin reproducir todos los atributos.

Se conservan snapshots de identidad/contacto de asistencia y evidencia firmada, ciertos JSON de recepción/auditoría y compatibilidad de nombre completo. Las tablas técnicas de Django y las tablas archivadas del modelo anterior conservan sus convenciones. Estas excepciones están documentadas: no se afirma que todas las tablas físicas del servidor cumplan una única nomenclatura.

## 3.4. ERD final: Acceso, perfiles y organización

Figura 2. Modelo activo, grupo 1. Referencias externas en gris; cardinalidad padre a hijo. Fuente: diccionario físico y MODELO_RELACIONES.md.

![Figura 2. Modelo activo, grupo 1. Referencias externas en gris; cardinalidad padre a hijo. Fuente: diccionario físico y MODELO_RELACIONES.md.](erd-1.png)

PK: clave primaria. FK: clave foránea; un campo PK/FK no se duplica como otra entidad. Las entidades grises se repiten únicamente como referencias a otros grupos. configuracion_inicial es independiente y conserva las marcas de normalización y finalización. Todas las relaciones de negocio usan RESTRICT/PROTECT. El diccionario del repositorio contiene el detalle completo de tipos, nulabilidad y UK.

## 3.4. ERD final: Actividades, plantillas y valores

Figura 3. Modelo activo, grupo 2. Referencias externas en gris; cardinalidad padre a hijo. Fuente: diccionario físico y MODELO_RELACIONES.md.

![Figura 3. Modelo activo, grupo 2. Referencias externas en gris; cardinalidad padre a hijo. Fuente: diccionario físico y MODELO_RELACIONES.md.](erd-2.png)

PK: clave primaria. FK: clave foránea; un campo PK/FK no se duplica como otra entidad. Las entidades grises se repiten únicamente como referencias a otros grupos. configuracion_inicial es independiente y conserva las marcas de normalización y finalización. Todas las relaciones de negocio usan RESTRICT/PROTECT. El diccionario del repositorio contiene el detalle completo de tipos, nulabilidad y UK.

## 3.4. ERD final: Asistencia, evidencia y auditoría

Figura 4. Modelo activo, grupo 3. Referencias externas en gris; cardinalidad padre a hijo. Fuente: diccionario físico y MODELO_RELACIONES.md.

![Figura 4. Modelo activo, grupo 3. Referencias externas en gris; cardinalidad padre a hijo. Fuente: diccionario físico y MODELO_RELACIONES.md.](erd-3.png)

PK: clave primaria. FK: clave foránea; un campo PK/FK no se duplica como otra entidad. Las entidades grises se repiten únicamente como referencias a otros grupos. configuracion_inicial es independiente y conserva las marcas de normalización y finalización. Todas las relaciones de negocio usan RESTRICT/PROTECT. El diccionario del repositorio contiene el detalle completo de tipos, nulabilidad y UK.

# 4. Despliegue e infraestructura real

| Pieza | Dónde corre y qué conserva |
|---|---|
| Interfaz | HTML de plantillas Django, CSS y JavaScript. Estáticos publicados por la integración Django de Vercel; fotos locales del acceso y logotipo institucional. |
| Backend | Django 5.2 LTS en el runtime Python 3.13 de Vercel. Autenticación, permisos, validación, QR y exportaciones en servidor. |
| Base de demostración | PostgreSQL 18.7 en Neon, rama production. Sesiones de autenticación y caché compartida persistentes; firmas binarias y registros de negocio. |
| Documentos | PDF con ReportLab y XLSX con openpyxl, generados en memoria a petición; no hay almacenamiento de objetos externo contratado. |
| Desarrollo y entrega | SQLite local; MySQL 8 ensayado para instalación del cliente. Neon no se convierte en MySQL: son motores distintos con adaptadores probados. |
| Versionado | Repositorio de desarrollo en GitHub y espejo oficial de la asignatura. El proyecto Vercel importa el repositorio personal; main publica automáticamente cuando está habilitado. |

El 12-12-2026 se respaldó Neon, se ensayó la restauración y se migró bajo mantenimiento. Se verificaron recuentos, valores, contraseñas y SHA-256 de tres imágenes. Las tablas anteriores quedaron archivadas contra escritura. El sitio reabrió con el esquema nuevo y los despliegues de Git se reactivaron. Los datos concretos de la demo pueden cambiar después de este corte.

## Cuentas y traspaso de responsabilidad

Vercel y Neon pertenecen por ahora al entorno de demostración gestionado por el estudiante. El repositorio oficial está en la organización de la asignatura; esto no transfiere automáticamente el hosting al cliente. La contraparte indicó disponer de infraestructura propia, pero su dominio, versión de MySQL, certificados y accesos aún deben verificarse con su administrador.

La entrega debe crear o usar cuentas controladas por la institución, conceder acceso al responsable designado, transferir repositorio/configuración y respaldos por canal privado, probar recuperación y retirar accesos temporales. No se entregan credenciales dentro del informe, del README ni de Git.

## 4.1. Mapa de variables y publicación

| Variable | Uso y tratamiento |
|---|---|
| DJANGO_ENV / DJANGO_DEBUG | production y 0 en hosting; no activar depuración pública. |
| DJANGO_SECRET_KEY | Secreto privado estable. Generar en la infraestructura; nunca copiar un valor de ejemplo. |
| DATABASE_URL | Conexión privada PostgreSQL o MySQL; TLS según proveedor y certificado. No usar SQLite en Vercel. |
| PUBLIC_SITE_URL | Dominio HTTPS estable utilizado al generar enlaces y QR. |
| DJANGO_ALLOWED_HOSTS | Dominios autorizados sin esquema, separados por comas. |
| DJANGO_CSRF_TRUSTED_ORIGINS | Orígenes HTTPS de formularios permitidos. |
| MYSQL_SSL_CA | Opcional: ruta de CA para MySQL remoto con TLS. |
| DJANGO_MAINTENANCE | Opcional y temporal: 1 devuelve HTTP 503; 0 es el valor normal. |
| INITIAL_ADMIN_PASSWORD | Solo alternativa de consola. No dejar como variable permanente del hosting. |
| VERCEL y variables VERCEL_* | Inyectadas por la plataforma. No reemplazan las variables privadas de la aplicación. |

La plantilla .env.example no contiene secretos y no se carga automáticamente. El operador debe configurar variables en su consola o panel del hosting. Las URLs privadas de conexión y los archivos .env.local están excluidos del control de versiones.

Para una publicación compatible: ejecutar pruebas, respaldar, preparar explícitamente las migraciones y comprobar integridad antes de promover main. Vercel ejecuta python manage.py check --deploy --fail-level ERROR y publica el código; no ejecuta migraciones de base durante solicitudes o builds concurrentes. Frente a un cambio incompatible, pausar despliegues automáticos y coordinar mantenimiento antes de cambiar tablas.

La vuelta atrás requiere considerar también la base. Después de recibir nuevas escrituras en el modelo normalizado, promover código antiguo no recupera ni sincroniza esos datos. Los respaldos deben restaurarse primero en un destino aislado y compararse antes de una recuperación real.

# 5. Guía para levantar y continuar el proyecto

## 5.1. Versiones y preparación local

| Herramienta | Versión comprobada / función |
|---|---|
| Python / Django | 3.13.15 local / 5.2.20 LTS. .python-version fija la familia 3.13 para hosting. |
| MySQL / PostgreSQL | MySQL 8.0.46 aislado; PostgreSQL 18.7 en Neon. SQLite del runtime para desarrollo. |
| Pillow / openpyxl | 13.0.0 / 3.1.5, imágenes y planillas. |
| qrcode / reportlab | 8.2 / 4.4.10, QR y PDF. |
| dj-database-url / psycopg[binary] | 3.1.0 / 3.2.13, configuración y PostgreSQL. |
| PyMySQL[rsa] | 1.2.4, adaptador MySQL. |
| Node | 24.24.0 en pruebas de frontend; no es el servidor de la aplicación. Git requerido para clonar. |

Pasos para Windows/PowerShell. Instalar Python 3.13 y Git, abrir una carpeta de trabajo y clonar el repositorio oficial. En desarrollo nuevo no configurar DATABASE_URL: el proyecto usa SQLite. No copiar los .env ni bases personales del equipo anterior.

```powershell
git clone https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia.git
cd GrupoE-Registro-de-asistencia
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py preparar_sistema
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py auditar_modelado
.\.venv\Scripts\python.exe manage.py auditar_integridad
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abrir http://127.0.0.1:8000/configuracion-inicial/ y crear la primera cuenta con sus sedes y áreas. Guardar su contraseña fuera del repositorio. El alta solo está disponible en una instalación sin finalizar; no depende del computador que ejecuta el servidor. runserver es exclusivamente de desarrollo.

## 5.2. Comprobación del arranque y continuación

Para este informe se repitió la preparación en una copia Git limpia, sin archivos .env ni base de datos del proyecto de trabajo. Se usó el intérprete con las dependencias ya instaladas: este ensayo comprueba checkout y migraciones desde cero, no una instalación completa en un computador físico nuevo. La validación final en el servidor MySQL de la contraparte sigue pendiente.

Resultado del ensayo: diez plantillas cargadas, sistema preparado sin personas ni sesiones de prueba, check sin incidencias y auditorías de modelado e integridad correctas. Los comandos exactos y las salidas se conservan en docs/informes/VERIFICACION_INFORME_FINAL.md.

```powershell
.\.venv\Scripts\python.exe manage.py test asistencia --noinput
node tests_frontend.cjs
```

Las pruebas usan bases independientes. En MySQL, la cuenta de pruebas requiere crear y eliminar test_<base>; nunca ejecutar esta batería apuntando a la base activa del cliente. Crear primero una instancia o base de ensayo separada y verificar el destino.

## 5.3. Mapa de carpetas y lógica clave

| Ruta | Responsabilidad |
|---|---|
| config/ | Configuración, URLs principales, WSGI y adaptadores SQLite/MySQL/PostgreSQL. |
| asistencia/models.py y migraciones_normalizadas/ | Modelo activo y migraciones. migrations/ mantiene historia de referencia; no es la instalación normativa nueva. |
| asistencia/accounts.py, permissions.py y access.py | Cuentas, roles, ámbitos y autorización en servidor. |
| asistencia/views.py, domain.py y subsesiones.py | Actividad, inscripción, inicio, cierre, evidencia y subsesiones. |
| exports.py, documentos.py y acta_general.py | Planillas, PDF y registro de acta general. |
| templates/ y static/ | Vistas Django, controles y estilos; no confundir docs/propuesta-asistencia con la aplicación real. |
| database/ | Diccionario físico y catálogos. schema.sql/seed.sql son históricos y no instalan esta versión. |
| asistencia/management/commands/ y docs/ | Preparación, auditoría, importación y recuperación; guías operativas y evidencia de pruebas. |

## 5.4. Instalación MySQL y transferencia de datos

Crear una base MySQL 8 con InnoDB y utf8mb4 y un usuario con permisos adecuados para migrar. Entregar las credenciales por canal privado. Antes de preparar el sistema, establecer DATABASE_URL mediante el gestor de secretos del hosting. Las contraseñas que contengan caracteres reservados deben codificarse en la URL; no pegarlas en el historial compartido de una consola.

```powershell
# Ejemplo de forma, NO es una credencial utilizable
$env:DATABASE_URL="mysql://USUARIO:CLAVE_CODIFICADA@HOST:3306/BASE"
.\.venv\Scripts\python.exe manage.py preparar_sistema
.\.venv\Scripts\python.exe manage.py auditar_modelado
.\.venv\Scripts\python.exe manage.py auditar_integridad
```

preparar_sistema aplica migraciones y catálogos y puede repetirse sin borrar evidencia. En una base antigua ejecuta la importación compatible según las marcas de instalación; para SQLite genera un respaldo previo. No usar migrate zero ni borrar cuentas para simular una instalación nueva. Utilizar una base vacía separada cuando se quiera ensayar el primer acceso.

importar_legado existe para esquemas anteriores. Las tablas archivadas en Neon ya no reciben registros nuevos; por eso no sirven como origen para trasladar los datos actuales a MySQL. La entrega deberá exportar el modelo normalizado vigente, preservar PK/FK y comparar filas, hashes de imágenes, usuarios y permisos en un ensayo antes del corte.

La infraestructura definitiva requiere un servidor de aplicaciones apropiado, proxy HTTPS, estáticos, DNS, zona horaria y respaldos. El administrador del cliente debe confirmar sistema operativo, método de despliegue y certificados antes de proporcionar una receta de producción específica; no se presupone que soporte el mismo runtime de Vercel.

## Recuperación y custodia

La recuperación de una cuenta se realiza mediante python manage.py recuperar_usuario --correo usuario@ejemplo.cl, solicitando la contraseña de forma privada. El responsable institucional debe custodiar acceso al servidor/base, respaldos, dominio, claves y cuenta administradora; una contraseña de demostración no debe convertirse en contraseña permanente de entrega.

# 6. Pruebas y estado actual

E2 define criterios funcionales y objetivos no funcionales, pero no aporta una batería ejecutada con resultados. El cierre separa la cobertura automatizada, las comprobaciones del dominio y la experiencia informal de clase. La evidencia técnica está registrada en PRUEBAS_MODELADO_2026-12-12.md y MIGRACION_NEON_2026-12-12.md.

| Prueba | Resultado verificado | Límite |
|---|---|---|
| MySQL 8.0.46 | 90 pruebas OK; 92,909 s. | Instancia local aislada, no hosting del cliente. |
| SQLite | 90 pruebas OK; 57,049 s; cuatro casos concurrentes de MySQL omitidos. | No demuestra capacidad de producción. |
| PostgreSQL real en Neon | 11 pruebas seleccionadas OK; 795,407 s. | No es la batería completa de MySQL repetida en PostgreSQL. |
| Permisos y roles | 243 combinaciones de cinco acciones y nueve combinaciones de ámbitos, con errores y reversión. | Son subcasos, no 243 métodos adicionales. |
| Concurrencia MySQL | 60 clientes de prueba registran/firman; doce reintentos de un envío dejan una sola asistencia/firma. | No representa una prueba de carga de internet/Vercel. |
| Integridad física | 27 tablas, 41 REL, 28 UK; restricciones y ausencia de cascadas auditadas. | Excluye convenciones internas del framework y archivo histórico. |
| Frontend y configuración | tests_frontend.cjs OK; check OK; sin migraciones pendientes. Dos pruebas adicionales de mantenimiento OK. | No sustituye una matriz completa de navegadores. |
| Migración y exportación pública | Conservación de hashes y QR; PDF/XLSX con/sin firmas y acta general descargados. | Revisión visual en el Excel del cliente pendiente. |

## 6.1. Criterios de E2, defectos y deuda

HU01: apertura móvil por QR y bloqueo al cerrar, cubiertos. HU02: campos requeridos, RUT y persistencia del envío, cubiertos. HU03: canvas, firma y fecha, cubiertos con el cambio aceptado de dispositivo. HU04: gestión de actividad, cubierta y ampliada con programación. HU05/RF09: acceso restringido parcialmente cubierto; aviso institucional y consentimiento permanecen pendientes. Las metas de 45 segundos y búsquedas menores a dos segundos no se consideran aprobadas sin medición.

| Defecto encontrado | Corrección y comprobación |
|---|---|
| Creación de rol sin explicación del fallo | Errores de validación visibles, borrador conservado y operación transaccional; casos inválidos, creación y creación simultánea probados. |
| DDL no portable a MySQL | Ajustes de CHECK sobre autoincremento, claves únicas sobre TEXT y orden de columnas generadas; creación del esquema y batería MySQL correctas. |
| Auditoría con fechas y restricciones de asistencia | Codificación correcta de fechas y preservación explícita de UK/estados; flujos y exportaciones repetidos. |
| Orden de subsesión reutilizado tras baja lógica | Nuevo orden posterior al máximo histórico; evita colisión con registros conservados. |
| Importación repetida y nombres REL en SQLite | Marca independiente de normalización y migración incremental para reconstrucción SQLite; auditoría física reforzada. |
| Trabajo de reparación de roles por solicitud | Se retiró la reparación masiva de cada visita web; preparación de catálogos queda en la instalación. |

No se declara ausencia absoluta de defectos. Pendientes conocidos: aceptación en hosting institucional, revisión de Excel real, pruebas de accesibilidad y dispositivos, objetivos de rendimiento, privacidad/retención y descarga de documentos grandes. Vercel tiene un límite preventivo de exportación de 4 MB en el código: actividades con muchas imágenes pueden requerir descargas externas en una ampliación. No se borran datos por superar ese límite.

# 7. Manual breve de uso por tareas

## 7.1. Entrar y reconocer el acceso correcto

El usuario de gestión entra en /ingresar/ con la cuenta creada por el superusuario. En una infraestructura nueva, el responsable crea la primera cuenta desde /configuracion-inicial/; después esa pantalla queda cerrada. Los asistentes no crean cuentas: usan el QR de una actividad.

Figura 5. Acceso real publicado en Vercel, capturado el 12-12-2026 sin datos personales. Vista adaptable a una ventana estrecha.

![Figura 5. Acceso real publicado en Vercel, capturado el 12-12-2026 sin datos personales. Vista adaptable a una ventana estrecha.](login-publicado.png)

Si se abre solo la raíz del dominio, el mensaje pide acceder mediante QR: no es un fallo del login. Para gestionar hay que usar el enlace de ingreso. El menú del nombre y avatar permite entrar en Mi cuenta o cerrar sesión. En Mi cuenta se revisan datos y se confirma la contraseña solo al guardar cambios.

## 7.2. Preparar una actividad y compartirla

1. Entrar al Panel anfitrión y elegir Nueva sesión. Completar nombre, plantilla, fecha programada y clasificación de sede/área según los permisos del perfil. Completar los campos específicos que solicite esa plantilla.

2. Si corresponde, marcar que incluye subsesiones y añadirlas con el botón +. Cada una tiene nombre y anfitrión previsto opcional. No volver a pasar una lista distinta para las charlas consecutivas que comparten asistentes.

3. Programar la actividad y generar el QR. Descargar el afiche PDF e imprimirlo. Conservar el dominio estable: los QR ya impresos dependen de ese enlace. La actividad aún no admite asistentes.

4. El día del evento, abrir Gestionar sesión y seleccionar la actividad. Iniciar actividad, confirmar al anfitrión efectivamente presente y registrar su firma. Esto fija el inicio real y la primera evidencia del documento; no se atribuye la firma a quien solo creó la programación.

## 7.3. Registrar y firmar desde el teléfono

El participante escanea el QR, comprueba el nombre de la actividad e ingresa RUT, Nombres, Apellido paterno y Apellido materno, además de los campos que corresponda completar. Puede revisar y corregir los datos recuperados. El sistema comprueba el RUT, pero no certifica identidad ni rellena nombres mediante una API externa.

Luego dibuja la firma en el recuadro, puede limpiarla y confirma el envío. Debe esperar la confirmación antes de cerrar la página. Si la actividad no ha iniciado o ya está cerrada, el sistema bloquea nuevos registros. El anfitrión consulta la Lista actual y el estado Firmado; las imágenes no se muestran en la lista.

Figura 6. Pantalla pública real al abrir el dominio sin QR. Captura del 12-12-2026; los QR activos se omiten para no divulgar enlaces de registro.

![Figura 6. Pantalla pública real al abrir el dominio sin QR. Captura del 12-12-2026; los QR activos se omiten para no divulgar enlaces de registro.](acceso-publico.png)

Las capturas de este informe corresponden al sitio publicado y no son mockups. Se documentan visualmente las vistas públicas; no se incluyen capturas internas con datos de asistentes ni firmas. El recorrido interno se describe por tareas y se respalda con las pruebas funcionales del apartado 6. La galería histórica del repositorio no sustituye una captura actual para aceptación del cliente.

## 7.4. Subsesiones, cierre y documentos

En una actividad con varias charlas, iniciar la subsesión que corresponde y registrar a su anfitrión. La lista principal se comparte. Si la plantilla es entrega de EPP, pedir la firma de devolución cuando corresponda; no solicitar una segunda firma indiscriminadamente para las demás plantillas.

Completar Desarrollo con temas, acuerdos y responsables y guardar. Cerrar la actividad cuando termine para impedir nuevas inscripciones. El permiso de modificar observaciones está separado del permiso de cerrar. Las fechas reales de inicio/cierre no se reemplazan al guardar observaciones.

Para recuperar documentación, entrar al Panel administración, buscar o abrir el detalle y elegir uno de los botones de exportación. Se requiere permiso de exportación para esa actividad; poder consultar no concede automáticamente exportar.

| Botón | Resultado y uso |
|---|---|
| Exportar como registro de acta general | PDF adicional basado en el acta general; no sustituye los otros formatos ni utiliza casilla de selección. |
| Exportar Excel con firmas | XLSX con evidencias para consulta/archivo en planilla. |
| Exportar Excel sin firmas | XLSX que omite imágenes de firmas; mantiene datos que la plantilla requiera. |
| Exportar PDF con firmas | Documento imprimible con evidencias y anfitrión primero. |
| Exportar PDF sin firmas | Documento imprimible que omite imágenes; no anonimiza automáticamente nombres, RUT o contactos. |

## 7.5. Crear cuentas y configurar acceso

Con facultades de superusuario, entrar a Roles y permisos → Configuración. Crear un rol, asignar alcance por acción y seleccionar una vez el ámbito de sedes y áreas. Guardar y resolver cualquier mensaje junto al campo; no repetir el envío sin revisar el error. Facultades de superusuario concede acceso completo: marcar solo cuando se quiera delegar esa administración.

En Crear cuenta, registrar identidad separada, correo, contraseña inicial, una o más sedes y áreas y el rol. En Usuarios registrados, revisar el resumen y asignar el rol correspondiente. Verificar el resultado iniciando sesión con una cuenta de prueba de ese rol en un entorno separado; no usar cuentas reales ajenas para esa revisión.

# 8. Mantención y hoja de ruta

| Prioridad y momento propuesto | Trabajo y criterio de cierre |
|---|---|
| P0, antes de entregar a producción | Confirmar hosting MySQL, TLS y dominio de la institución. Ensayar instalación y traslado del modelo vigente; restaurar respaldo, comprobar firmas/roles/QR y documentar aceptación. |
| P0, antes de captar datos institucionales | Acordar finalidad, aviso de privacidad, conservación/eliminación, responsables y respuesta a incidentes. Implementar lo aprobado y verificar RF09/HU05; no asumir que el informe equivale a autorización. |
| P1, siguiente validación con contraparte | Revisar PDF/XLSX en su Excel e impresora, plantillas y firma de devolución EPP; tomar capturas internas actuales sin datos personales y completar manual de aceptación. |
| P1, siguiente ciclo de pruebas | Medir tiempos de registro/búsqueda con volumen representativo, verificar móviles/navegadores y accesibilidad. Acordar objetivos antes de prometer SLA. |
| P2, tras estabilizar operación | Evaluar almacenamiento externo para exportaciones grandes, monitorización y automatización de respaldos/restauraciones con responsables institucionales. |

## Rutina operativa propuesta

Diariamente durante actividades: comprobar disponibilidad, acceso, cierre y errores; verificar que el respaldo termina correctamente. Semanalmente: revisar restauración reciente en destino aislado, permisos concedidos y registros de fallos. Mensualmente: actualizar dependencias en una rama de prueba, ejecutar regresión y revisar capacidad, cuotas, certificados y accesos de terceros. La frecuencia definitiva y el responsable deben aprobarse al transferir el servicio.

Próxima revisión propuesta de cuotas y respaldo: 19-12-2026. Revisión mensual propuesta de dependencias, acceso y dominio: 12-01-2027. Son fechas de planificación, no vencimientos contractuales comprobados. Vercel Hobby y Neon Free no se consideran recursos ilimitados ni garantizados para siempre; confirmar límites y política de recuperación en los paneles y documentación del proveedor. No se ha validado la fecha de renovación del hosting o dominio comprado por la contraparte.

## 8.1. Fuentes, trazabilidad y criterios de entrega

Base documental: E1_Salgado_Flores INFORME 2.docx, 24 páginas, entregado por el equipo; estructura de informe final comunicada por la contraparte en WhatsApp; reglas de arquitectura y manual de modelado recibidos y revisados en docs/REVISION_ARQUITECTURA_CLIENTE.md. Este cierre no inventa resultados de pruebas de E2 que no se conservaron.

[Diccionario físico del modelo activo](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia/blob/main/database/modelo_normativo.json)

[Relaciones del modelo, con cardinalidad](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia/blob/main/docs/MODELO_RELACIONES.md)

[Pruebas del modelo y defectos corregidos, 12-12-2026](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia/blob/main/docs/PRUEBAS_MODELADO_2026-12-12.md)

[Migración de Neon y comprobaciones del despliegue](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia/blob/main/docs/MIGRACION_NEON_2026-12-12.md)

[Guía de instalación MySQL y excepciones del modelo](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia/blob/main/docs/MODELADO_MYSQL.md)

[Guía operativa de Vercel](https://github.com/inacap-proyecto-integrado-2026-2/GrupoE-Registro-de-asistencia/blob/main/docs/DESPLIEGUE_VERCEL.md)

[Vercel: condiciones y límites del plan Hobby](https://vercel.com/docs/plans/hobby)

[Neon: documentación de respaldo y recuperación](https://neon.com/docs/manage/backups)

El código y su diccionario constituyen la referencia del diseño final; las guías identifican los ensayos y las limitaciones. Los diagramas anteriores de E2 quedan reemplazados por los tres grupos del ERD vigente. Las capturas públicas omiten datos sensibles; las credenciales, respaldos completos y firmas no forman parte de la entrega pública del repositorio.

La entrega institucional se considerará cerrada cuando el responsable designado pueda instalar, recuperar y operar el sistema en su infraestructura, con control de cuentas y respaldo probado, y la contraparte valide los documentos y los aspectos de privacidad pendientes. El funcionamiento de la demo académica ya está verificado; la aceptación definitiva sigue siendo un hito distinto.
