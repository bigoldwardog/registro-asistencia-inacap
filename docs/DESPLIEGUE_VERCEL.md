# Demostración en Vercel

Preparación del 18 de noviembre de 2026. Destino: demostración académica pública y temporal, separada del hosting definitivo del cliente. La base Neon production ya está inicializada y auditada; el recorrido de firmas y exportaciones se probó en una rama aislada. Vercel aún no está desplegado.

## Recursos necesarios

1. Crear un proyecto Vercel importando el repositorio personal del proyecto. Usar el preset Django; `vercel.json` declara el framework y la comprobación de configuración.
2. Base PostgreSQL de demostración ya creada en Neon (proyecto still-leaf-50094774, rama production). Obtener la conexión desde el panel del proveedor, con TLS. No copiar contraseñas ni cadenas de conexión al chat o al repositorio.
3. Confirmar el dominio estable asignado por Vercel. Ese dominio será la base de los QR impresos.

Solo hacen falta los enlaces de los paneles de ambos proyectos para coordinar la configuración; las credenciales se introducen directamente en el entorno correspondiente.

## Variables

Configurar antes del primer despliegue:

| Variable | Valor |
|---|---|
| DJANGO_ENV | production |
| DJANGO_DEBUG | 0 |
| DJANGO_SECRET_KEY | Clave aleatoria privada, estable entre despliegues |
| DATABASE_URL | Conexión PostgreSQL del proveedor con TLS |
| PUBLIC_SITE_URL | https://dominio-estable.vercel.app |
| DJANGO_ALLOWED_HOSTS | dominio-estable.vercel.app |
| DJANGO_CSRF_TRUSTED_ORIGINS | https://dominio-estable.vercel.app |

Generar la clave de Django localmente con el módulo `secrets` de Python y guardarla directamente en Vercel. No publicarla. Los archivos `.env` no se cargan automáticamente y están excluidos de Git. Usar base y variables separadas para previews; no aplicar esquemas distintos a la misma base desde ramas de prueba.

## Inicialización privada

Desde el entorno virtual local, establecer las mismas variables de producción y ejecutar, con una conexión que permita migraciones:

```powershell
.\.venv\Scripts\python.exe manage.py preparar_sistema
.\.venv\Scripts\python.exe manage.py auditar_integridad
```

El comando crea las tablas originales y de Django, catálogos y caché compartida. Se puede repetir sin borrar cuentas ni firmas. No usar `seed.sql`. Las migraciones se ejecutan como paso explícito, nunca al importar la aplicación ni durante solicitudes o builds concurrentes. Guardar un respaldo antes de actualizar una base con datos.

Genera un código de configuración inicial para la instancia vacía, con las mismas variables de la base de destino en tu entorno privado:

```powershell
.\.venv\Scripts\python.exe manage.py generar_codigo_instalacion --salida "$env:USERPROFILE\codigo-configuracion-inicial.txt"
```

Entrega el código al cliente de forma privada. Él abre `https://SU-DOMINIO/configuracion-inicial/` desde su dispositivo, valida el código y elige sus datos, sede, área y contraseña. El código vence en 72 horas y se consume al crear el primer superusuario. Las actualizaciones no reabren el asistente; las instalaciones que ya tienen cuentas quedan cerradas por la migración 0007. No generar códigos ni borrar usuarios de la demo existente.

La alternativa `crear_superusuario_inicial` permanece disponible para el operador que prefiera consola. No dejar `INITIAL_ADMIN_PASSWORD` en Vercel. La recuperación de una cuenta existente se hace con `recuperar_usuario`.

## Despliegue y comprobación

Python está fijado a 3.13. El adaptador nativo Django detecta la aplicación y gestiona los archivos estáticos; no hace falta una carpeta API ni usar runserver. Las firmas y sesiones se guardan en PostgreSQL, no en el disco efímero de una función. La caché de autenticación utiliza la tabla compartida.

Tras desplegar, verificar con dos teléfonos y redes diferentes:

- Iniciar sesión y comprobar restricciones de roles, sedes y áreas.
- Programar actividad, descargar afiche y escanear QR: antes del inicio no admite asistentes.
- Iniciar con anfitrión efectivo y firma; registrar y firmar un asistente desde otro teléfono.
- Comprobar persistencia tras redespliegue, QR estable y exportaciones PDF/XLSX con firma del anfitrión primero.
- Cerrar actividad y comprobar rechazo de nuevos registros. Cambiar contraseña y comprobar revocación de otras sesiones.

Vercel limita las respuestas de sus funciones: se aplica un límite preventivo de 4 MB a exportaciones. Si se supera, exportar por actividad; no se eliminan datos. Los documentos grandes necesitarán almacenamiento y descarga externos en una ampliación futura.

La configuración aislada también se prueba con una URL ficticia. Adicionalmente se completó una verificación con Neon real: programación, sustitución de anfitrión, firma inicial, firma de asistente, PDF, XLSX, cierre y restricciones, login y caché compartida. Se inició Django localmente contra Neon y se comprobaron respuestas HTTP. Esto no sustituye el recorrido desde teléfonos en el dominio público definitivo, aún pendiente.

Fuentes: [Django en Vercel](https://vercel.com/docs/frameworks/full-stack/django), [runtime Python](https://vercel.com/docs/functions/runtimes/python), [SQLite en Vercel](https://vercel.com/kb/guide/is-sqlite-supported-in-vercel).

## Conexión local de Neon

La herramienta oficial Neon 9.6.0 quedó autenticada y vinculada a production. `.env.local` conserva las conexiones agrupada y directa y la clave privada Django, excluidas de Git. Se usa psycopg 3, conexiones sin persistencia entre solicitudes, comprobación de salud y cursores del servidor deshabilitados para el pooler. La conexión directa se utilizó para inicializar; la agrupada fue comprobada con login y caché. No se agregó autenticación ni servicios de IA a la aplicación.

La demo fue activada posteriormente y probada en clase, según lo confirmado por el usuario. Los recuentos vacíos de noviembre corresponden a la verificación anterior a su activación; no describen su contenido actual. No ejecutar de nuevo una inicialización si solo se necesita arrancar la web; las futuras actualizaciones del esquema se preparan explícitamente.
