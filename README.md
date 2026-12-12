# Sistema de registro de asistencia

Aplicación web Django para anfitriones, asistentes y administración. Los asistentes se registran mediante un QR y firman desde su propio dispositivo. Los registros de cada actividad se pueden consultar y exportar. Las capturas de la interfaz están en la galería.

**Acceso directo al sistema:** https://registro-asistencia-inacap.vercel.app/ingresar/

La galería conserva las capturas de la primera versión y muestra la interfaz actual con Roboto, el logo de INACAP y las vistas de sesiones en curso y búsqueda. La demo interactiva usa datos ficticios.

# Sistema de registro de asistencia

Aplicación web Django para anfitriones, asistentes y administración. Los asistentes se registran mediante un QR y firman desde su propio dispositivo. Los registros de cada actividad se pueden consultar y exportar. Las capturas de la interfaz están en [la galería](docs/capturas/GALERIA.html).

La galería conserva las capturas de la primera versión y muestra la interfaz actual con Roboto, el logo de INACAP y las vistas de sesiones en curso y búsqueda. La [demo interactiva](docs/propuesta-asistencia/index.html) usa datos ficticios.

## Primer uso en este computador

1. Desde la carpeta del proyecto ejecuta `./INICIAR_LOCAL.ps1` en PowerShell.
2. Para una instancia vacía, genera el código privado con el comando indicado abajo. Abre `/ingresar/` o `/configuracion-inicial/` desde cualquier dispositivo que tenga acceso a la web, valida el código y crea tu superusuario. No existe una cuenta ni contraseña predeterminada.
3. El administrador puede abrir el panel del anfitrión y crear actividades.
4. Abre el panel mediante la IP de la red que muestra el iniciador y accede con tu cuenta. Genera el QR y descarga el afiche PDF desde esa dirección para que los celulares de la misma red puedan abrir el formulario.

Las cuentas antiguas con `HASH_SOLO_PARA_PRUEBAS` se desactivan al preparar el sistema; no tenían una contraseña funcional. Los datos de personas y sus registros históricos se conservan. Los perfiles históricos con RUT equivalente no se fusionan automáticamente; las nuevas altas usan el perfil canónico y la comprobación de duplicados contempla todas las representaciones anteriores.

## Instalación en otro computador

Requiere Python 3.13 compatible con las dependencias fijadas en `requirements.txt`.

```powershell
cd "RUTA\registro-asistencia-inacap"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py preparar_sistema
.\INICIAR_LOCAL.ps1
```

También puedes ejecutar `./INSTALAR.ps1`. Este crea el entorno si falta, instala dependencias y prepara el esquema. Si ya hay una base, crea primero un respaldo SQLite.

`preparar_sistema` se puede repetir: aplica las migraciones internas de Django, crea o adapta las tablas de asistencia y carga las diez plantillas. No carga estudiantes, reuniones ni usuarios de ejemplo. No uses `database/seed.sql` para instalar: ese archivo se conserva únicamente como referencia histórica de pruebas.

## Cuentas, roles y permisos

La primera cuenta creada en configuración inicial es el superusuario base. Esta cuenta y los roles con facultades de superusuario pueden entrar a **Roles y permisos**, crear cuentas con nombre, correo y contraseña inicial, editar roles y asignarlos. Las personas pueden cambiar su correo, teléfono opcional y contraseña desde **Mi cuenta**.

Cada rol configura cinco acciones independientes —consultar, crear, modificar observaciones, cerrar y exportar— con alcance Ninguna, Propias o Todas. El alcance de consulta debe incluir las sesiones que se pueden modificar, cerrar o exportar. Crear con alcance Todas permite seleccionar otro anfitrión. Las comprobaciones se realizan en el servidor en cada solicitud y los cambios se aplican también a las cuentas que ya iniciaron sesión.

Al actualizar una instalación anterior, ejecuta el iniciador habitual o `python manage.py preparar_sistema`. Este aplica las migraciones, convierte al administrador activo más antiguo con contraseña válida en superusuario base y conserva las capacidades operativas de las demás cuentas en roles editables.

## Flujo

- Nueva sesión: seleccionar plantilla, completar contexto y fecha prevista y programar. El inicio real requiere elegir al anfitrión presente y capturar su firma; solo entonces se habilita el registro de asistentes.
- Los asistentes entran por QR sin cuenta. El formulario corresponde a la plantilla. Pueden recordar sus datos opcionalmente y confirmarlos parcialmente ocultos en otra reunión.
- Los envíos pendientes se conservan antes de enviarse. Tras perder una respuesta y recargar, se consulta el mismo identificador para no duplicar la asistencia.
- Si la plantilla solicita RUT, el formulario valida el dígito verificador y aplica el formato con puntos y guion. El asistente aparece como pendiente de firma hasta que confirma su firma desde su dispositivo.
- En EPP, el asistente firma la recepción y luego puede volver a abrir el formulario en el mismo navegador para firmar la devolución mientras la sesión siga abierta. En Pañol, el alumno firma en su dispositivo y el docente agrega su firma por separado en el panel.
- El anfitrión usa **Gestionar sesión** para consultar el QR y descargar el afiche PDF, **Lista actual** para revisar participantes y exportar, y **Desarrollo** para completar los campos que correspondan a la plantilla.
- Cerrar solicita confirmación y registra el término. Ya no permite nuevos registros ni firmas. Las observaciones pueden completarse posteriormente; quedan registradas en el historial con usuario, fecha, valores anteriores y nuevos.
- Cambiar de sesión con un borrador o firma sin guardar permite conservarlo o descartarlo. Al cerrar la pestaña, el navegador también advierte que hay cambios pendientes. Si otro anfitrión actualizó las notas, se evita sobrescribirlas silenciosamente.

## Consultas y exportación

Administración permite buscar por nombre, RUT, cargo o actividad y filtrar por plantilla, anfitrión y fecha de Chile. El detalle muestra campos del participante, datos de la actividad y estado y fecha de firma. Las imágenes de firmas se incluyen únicamente en las exportaciones autorizadas; no existe una ruta para visualizarlas desde la lista.

**PDF** es la exportación principal para archivar e imprimir. **XLSX** ofrece una versión imprimible editable, con firmas incrustadas y ajuste a una página de ancho. CSV se retiró. Los documentos distinguen las diez plantillas y repiten las cabeceras de las listas cuando continúan en otra página. Registro de asistencia conserva como base el Excel original del cliente. Los diseños trasladados desde Word deben validarse con el cliente; no se declara equivalencia exacta ni firma de una autoridad institucional que el sistema no haya capturado. EPP y pañol tienen documentos imprimibles en PDF y Excel y admiten exportación conjunta con las otras plantillas. Desde Administración se puede exportar una sesión o las que coincidan con los filtros, respetando los permisos; el anfitrión puede exportar desde **Lista actual**.

Las imágenes se validan con Pillow antes de almacenarse. Los valores introducidos por personas se exportan como texto, sin ejecutar fórmulas.

## Accesos

- Asistente: acceso público únicamente al formulario y a la recuperación y firma de su propio registro mediante el identificador del envío.
- Cuentas operativas: acceso según las acciones, propiedad, sedes y áreas configuradas en su rol.
- Superusuario base o delegado: acceso completo y gestión de cuentas y roles.
- Salir elimina la sesión de acceso. Una cuenta desactivada pierde acceso al siguiente pedido.
- Cambiar la contraseña propia: Mi cuenta.
- Recuperación desde el servidor:

```powershell
.\.venv\Scripts\python.exe manage.py recuperar_usuario --correo usuario@ejemplo.cl
```

Solicita y confirma la nueva contraseña sin mostrarla en la consola.

## Pruebas

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test asistencia --noinput
node tests_frontend.cjs
```

Node solo es necesario para las pruebas de lógica de JavaScript, no para ejecutar la aplicación. Las pruebas Django crean una base aparte; no escriben en `asistencia.db`.

Casos cubiertos: diez plantillas, RUT y duplicados, fechas Chile, CSRF, acceso por rol y propietario, login/logout, configuración inicial, registro idempotente, notas con historial/conflictos, imágenes inválidas o vacías, firmas de EPP y docente, bloqueo tras el cierre, QR local y exportaciones con imágenes.

Pruebas físicas pendientes para la entrega: dos personas desde celulares distintos en una misma sesión abierta; firma de recepción y devolución de EPP desde el navegador del asistente; comprobar el Excel descargado en la versión de Microsoft Excel utilizada por el cliente. Se verificó la estructura del XLSX con openpyxl, pero eso no sustituye comprobar la presentación en el Excel del cliente.

## Configuración y respaldos

Los respaldos se guardan junto a `asistencia.db` con fecha y hora en su nombre. Para restaurar uno, detén el servidor y conserva primero una copia de la base actual antes de reemplazarla.

Variables opcionales: `DJANGO_DATABASE_PATH`, `DJANGO_ALLOWED_HOSTS` (separadas por comas), `DJANGO_SECRET_KEY` y `DJANGO_DEBUG` (`1` para desarrollo, `0` para desactivarlo). El iniciador configura las IP locales sin usar un comodín en ALLOWED_HOSTS. QR y exportación funcionan sin CDN. El servidor `runserver` es para desarrollo y demostraciones; un despliegue definitivo requiere su configuración de producción.


## Sedes y áreas académicas

Cada cuenta puede pertenecer a varias sedes y varias áreas académicas, desde el alta del primer superusuario o de una cuenta nueva. Son modificables desde Mi cuenta con confirmación de contraseña. Cada actividad conserva una clasificación concreta, elegida entre las sedes y áreas del creador. Cambiar el perfil después no reclasifica sesiones existentes.

Cada rol tiene un único control **Sedes y áreas permitidas**, compartido por todas las acciones: sedes del perfil, seleccionadas o todas; áreas del perfil, seleccionadas o todas. Las cinco acciones conservan su alcance de sesiones Ninguna, Propias o Todas. La propiedad y ambos ámbitos se comprueban en el servidor, también en exportaciones, firmas, consultas directas y modificaciones. Por ejemplo, un coordinador puede consultar todas las sesiones de varias áreas permitidas, mientras un docente consulta solo las propias dentro de esas áreas.

Las cuentas anteriores necesitan que el superusuario complete su sede y área en **Roles y permisos**. Cada sesión nueva guarda la sede y el área elegidas al programarla; ambas deben pertenecer al perfil del creador. Cambiar su perfil después no modifica esa clasificación.

El catálogo inicial se almacena en `database/catalogo_organizacion.json`, revisado el 12 de diciembre de 2026 desde el [directorio de sedes](https://portal.inacap.cl/sedes) y el [selector oficial de áreas](https://widgets.inacap.cl/widgetsportalcarreras/template.php). Incluye Campus Digital y Sede Central (Vitacura). Los roles pueden agrupar varias áreas oficiales, por ejemplo una coordinación EEARTIC. Se usan Energía; Automatización, Electrónica y Robótica; e Informática, Ciberseguridad y Telecomunicaciones. Las denominaciones anteriores Electricidad, Electrónica y Telecomunicaciones y Energías Renovables y Eficiencia Energética se consolidan en Energía conservando asociaciones de perfiles, permisos y actividades.


Las facultades de superusuario también pueden delegarse mediante roles: selecciona el rol **Superusuario** o marca **Facultades de superusuario** al configurar otro rol. Este permiso otorga administración de cuentas y roles y acceso completo, sin restricciones de propiedad, sede o área. Al quitarlo del rol, se revoca para todas sus cuentas en la siguiente petición. La cuenta inicial conserva sus facultades independientemente del rol y no admite reasignación.


Subsesiones: al programar una actividad, activa **Contempla subsesiones** y agrega sus nombres y anfitriones previstos opcionales (hasta 30). Comparten el QR y la lista de asistencia principal; no duplican asistentes ni sus firmas. Desde **Gestionar sesión** puedes añadir, corregir o eliminar las que aún no comienzan. Primero se inicia la actividad principal; luego cada subsesión, en orden, confirma al anfitrión presente, su RUT y su firma. Solo puede existir una subsesión en curso. Todas deben cerrarse (o eliminarse si no se realizarán) antes de cerrar la actividad principal. Heredan los permisos y la clasificación de la actividad: iniciar/configurar requiere crear; cerrar requiere cerrar. Ser anfitrión de una subsesión no concede acceso adicional. PDF y XLSX incorporan un anexo con horarios y firmas de anfitriones, separado de la nómina compartida. EPP y pañol admiten sus propios campos en la subsesión; EPP solicita la firma adicional de devolución. La migración 0008 crea las tablas necesarias; ejecutar preparar_sistema antes de arrancar una instalación actualizada.

Cada usuario puede modificar sus sedes y áreas desde Mi cuenta, confirmando su contraseña actual. Los permisos cuyo ámbito es Del perfil siguen la nueva afiliación; las selecciones explícitas de áreas/sedes del rol no cambian y las sesiones creadas conservan su clasificación original.


### Programación e inicio firmado

Las actividades nuevas se crean en estado **PROGRAMADA**, con fecha y hora previstas, creador registrado y anfitrión previsto opcional. El anfitrión efectivo y la hora real de inicio permanecen vacíos. El QR y su afiche PDF están disponibles desde ese momento y conservan su dirección al iniciar.

Desde **Gestionar sesión**, el creador o una cuenta con permiso de crear sobre esa actividad elige el anfitrión presente, registra su RUT y exige su firma. Solo un inicio válido cambia el estado a **ABIERTA**, guarda el instante real y habilita los registros del QR. La identidad y firma del anfitrión se conservan como instantánea y encabezan la lista y las exportaciones generales. No se agregan firmas repetidas al intentar iniciar de nuevo. La fecha prevista no fuerza un inicio automático ni impide iniciar antes o después de ella.

La cuenta del anfitrión debe estar activa y pertenecer a la sede y área de la actividad. El creador mantiene su acceso tras la sustitución, sujeto a los alcances de su rol; el anfitrión efectivo tiene acceso propio sujeto a sus permisos. La clasificación organizacional de la actividad no cambia. Administración dispone de **Programadas** además de las actividades en curso y la búsqueda.

Ejecuta `python manage.py preparar_sistema` al actualizar: aplica la tabla de programación y adapta el esquema SQLite sin eliminar sesiones, asistentes ni firmas. Las sesiones anteriores conservan su estado y fechas; no se inventa para ellas un creador histórico ni una firma de anfitrión.


## Integridad y demostración en Vercel

La instalación local conserva SQLite. El despliegue preparado para Vercel exige PostgreSQL externo, secretos de entorno y un dominio público estable para los QR. No se publica la base local ni se crean cuentas de ejemplo. La configuración inicial por navegador exige un código privado, también en hosting. El cliente crea sus propias credenciales desde cualquier dispositivo; después se cierra permanentemente el alta inicial.

Consulta la [guía de despliegue](docs/DESPLIEGUE_VERCEL.md) y el [registro de revisión](docs/AUDITORIA-2026-11-18.md). La configuración y las pruebas locales están preparadas. La base Neon ya fue inicializada y probada con PostgreSQL real; falta crear y desplegar el proyecto Vercel y comprobarlo desde teléfonos externos.

```powershell
.\.venv\Scripts\python.exe manage.py preparar_sistema
.\.venv\Scripts\python.exe manage.py auditar_integridad
```

Preparar es repetible: inicializa las tablas originales, aplica migraciones y restricciones de relaciones, crea la caché compartida y carga catálogos. Auditar es de solo lectura y comprueba referencias y estados incoherentes. Cambiar o restablecer una contraseña invalida las otras sesiones abiertas. Las respuestas privadas no se almacenan en caché del navegador.

Las variables de `.env.example` son una referencia: el proyecto no carga ese archivo automáticamente. En hosting se configuran en Vercel; para ejecutar comandos de preparación se establecen en el entorno local. Las firmas permanecen en la base de datos. En Vercel las exportaciones tienen un límite preventivo de 4 MB; si se supera, exporta una actividad por separado.


## Código de configuración inicial

Primero prepara el esquema (`python manage.py preparar_sistema`). El responsable del despliegue genera un código para esa base vacía y se lo entrega al cliente de forma privada:

```powershell
.\.venv\Scripts\python.exe manage.py generar_codigo_instalacion --salida "$env:USERPROFILE\codigo-configuracion-inicial.txt"
```

El archivo debe ser nuevo, estar fuera de la carpeta del proyecto y guardarse de forma privada. El comando no muestra el código en los logs y guarda únicamente su hash en la base. El código usa 128 bits aleatorios, vence en 72 horas y puede ajustarse con `--horas` de 1 a 168. Para reemplazar uno vencido, vuelve a ejecutar el comando con otro archivo de salida; el código anterior y sus autorizaciones dejan de servir. Elimínalo de forma segura cuando ya no se necesite.

El cliente abre `https://SU-DOMINIO/configuracion-inicial/`, introduce el código y tiene diez minutos para completar nombre, sede, área, correo y contraseña. No necesita acceso al computador del servidor. Diez intentos incorrectos bloquean la verificación diez minutos; el contador se comparte en la base. El código no se envía en la URL. Usa HTTPS en producción.

La creación de cuenta, su perfil de superusuario y la marca de instalación completada son una transacción. Un bloqueo sobre la fila única serializa el alta en PostgreSQL; el código se borra al completarla. Las instalaciones que ya tienen cuentas quedan cerradas al aplicar la migración 0007, incluso si están desactivadas. Desactivar o eliminar cuentas después, reiniciar, rotar el código de la aplicación o redesplegar no reabre el asistente. Una recuperación de acceso no utiliza este código; usa `recuperar_usuario`.

Se conserva `crear_superusuario_inicial` como alternativa privada de consola para el operador, pero no es necesaria para el cliente. También cierra el asistente de forma permanente. No ejecutes un generador de código sobre la demo existente: ya tiene superusuario. Este cambio no borra ni reemplaza sus datos.


La identidad personal se ingresa y guarda como **Nombres**, **Apellido paterno** y **Apellido materno (opcional)**: configuración inicial, cuentas creadas por administración, Mi cuenta y asistentes por QR. Se admiten nombres y apellidos compuestos. El RUT encabeza los formularios de asistentes que lo solicitan. Las listas y los formatos físicos de PDF/XLSX muestran el nombre completo compuesto con esos tres campos, conservando el diseño de las plantillas.

La migración **0009_identidad_estructurada** añade columnas independientes a usuarios y asistentes, además de la copia histórica de cada asistencia. Mantiene las columnas de nombre completo por compatibilidad y conserva intactas las firmas y los registros antiguos. No intenta adivinar apellidos: el texto histórico queda íntegro en Nombres y los apellidos vacíos; cada usuario puede corregir su separación desde Mi cuenta, confirmando su contraseña. Las asistencias históricas no se reescriben cuando cambia el perfil. Los datos recordados por el navegador se recuperan y piden completar los nuevos campos si proceden del formulario anterior.

Actualizar con `python manage.py preparar_sistema` antes de iniciar el servidor; en un despliegue existente PostgreSQL, aplicar `python manage.py migrate --noinput` antes de publicar el código. La alternativa privada de alta inicial por consola utiliza ahora `crear_superusuario_inicial --nombres "Juan Pablo" --apellido-paterno "Pérez" --apellido-materno "Soto" --correo usuario@example.com --sede-id 1 --area-id 1`; la contraseña continúa ingresándose de forma privada.

El botón **Exportar como registro de acta general** (solo PDF), disponible en las exportaciones de Administración y Lista actual, genera un formato adicional basado en Registro de ACTA General.docx. Se rellena al descargar con la clasificación, horarios, temas, participantes y firmas registrados; no crea otra sesión ni duplica asistencias. Incluye las subsesiones en Actividades solo si existen y conserva 50 renglones de participantes, ampliables si hay más personas. Los datos aún no registrados se indican sin inventar horarios ni firmas. Los otros cuatro botones generan el PDF o Excel habitual con o sin firmas. Se mantienen los permisos de exportación; EPP y pañol también son compatibles.

Al rechazar la creación o edición de un rol, el formulario conserva nombre, permisos y selecciones. El aviso rojo junto a Guardar rol identifica la acción y el ámbito que falta, abre su sección y marca el selector correspondiente. Un error revierte el guardado completo.


La migración **0010_perfiles_sedes_areas_multiples** incorpora relaciones múltiples y copia las asociaciones anteriores sin borrar datos ni reclasificar actividades. La sede y el área concretas de una actividad también deben estar entre las pertenencias del anfitrión que la inicia. El modo **Del perfil** utiliza todas las pertenencias actuales de cada usuario; una selección explícita del rol permanece igual al cambiar el perfil. Las combinaciones entre las sedes y áreas seleccionadas están permitidas, sujetas al alcance de cada acción.

Al guardar el control común del rol, la misma selección se aplica a consultar, crear, modificar observaciones, cerrar y exportar. Por compatibilidad se conservan los registros de ámbitos de las cinco acciones. Si un rol anterior tenía límites diferentes, estos siguen vigentes hasta revisarlo: la pantalla avisa y exige que el administrador guarde la selección común; no se amplían permisos durante la migración. Los mensajes de error y el borrador del formulario se conservan. En consola, `crear_superusuario_inicial` admite repetir `--sede-id` y `--area-id` para indicar varias pertenencias.


### Exportaciones y subsesiones con devolución de EPP

Los paneles anfitrión y administración ofrecen cinco botones independientes:

- Exportar como registro de acta general (solo PDF).
- Exportar Excel con firmas.
- Exportar Excel sin firmas.
- Exportar PDF con firmas.
- Exportar PDF sin firmas.

Las versiones sin firmas omiten las imágenes de firmas de participantes, anfitriones y subsesiones. Conservan los datos, las fechas registradas y los espacios para firma. Los permisos de exportación se aplican a todas las variantes.

Al crear o agregar una subsesión se puede elegir lista compartida, Entrega de elementos de protección personal o Solicitud de materiales y equipo a Pañol. EPP y pañol incorporan los campos de su plantilla y un anexo imprimible en PDF y Excel. Los documentos de estas plantillas también funcionan como actividades independientes y pueden exportarse junto con las demás.

Las subsesiones normales comparten la firma de asistencia y no solicitan otra. En una subsesión EPP, el participante conserva su firma de asistencia principal y añade únicamente la firma de devolución desde el mismo QR, después de que el anfitrión inicie la subsesión. El formulario consulta las confirmaciones cada 15 segundos y al recuperar visibilidad. La firma adicional se vincula a la subsesión y a la asistencia existente, sin crear otra inscripción. No puede reemplazarse, firmarse antes de la asistencia principal ni añadirse después del cierre. Reintentar el mismo envío es idempotente. En pañol, el responsable firma al iniciar la subsesión; no se solicita otra firma al participante.

La migración `0012` agrega la plantilla y los datos propios de cada subsesión y la tabla de firmas adicionales. Antes de publicar esta versión, aplicar `python manage.py preparar_sistema` en la base de destino. Esta actualización conserva las actividades y firmas anteriores. Las observaciones de una subsesión se guardan por separado con el permiso de modificar observaciones.
