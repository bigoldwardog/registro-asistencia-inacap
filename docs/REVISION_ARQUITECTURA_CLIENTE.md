# Revisión de arquitectura y modelado del cliente

Fecha: 12 de diciembre de 2026. Referencia del código: `eb3a3f4`, más el cambio local de alta inicial sin código.

## Documentos recibidos y alcance

- **Reglas de Arquitectura de Software (INACAP).docx**: describe una arquitectura Python 3.13, Django 5.2 LTS, MySQL 8.0, HTML de Django, CSS y JavaScript propios. También describe instalación en cPanel, migración desde Lagies/SQL Server, PowerDesigner y una propuesta de integraciones.
- **Manual_Modelado_Bases_de_Datos.docx**: manual general de normalización y convenciones, con un ejemplo de proveedores y pedidos. No contiene un diagrama ni un modelo de entidades específico del registro de asistencia.

Se revisaron ambos documentos como referencias técnicas del cliente. Las menciones a Lagies, stock, vales, multiempresa, BUK y aplicaciones móviles necesitan confirmar su aplicabilidad a este proyecto antes de incorporarlas al alcance.

Decisión expresa del usuario: conservar **Nombres**, **Apellido paterno** y **Apellido materno** separados. Los ejemplos simplificados del manual con un solo apellido no sustituyen este requisito. También se mantienen las copias de identidad histórica de las asistencias.

## Comparación inicial, antes de la adaptación

| Tema | Solicitud del documento | Situación comprobada | Tratamiento recomendado |
|---|---|---|---|
| Python | 3.13 | El entorno local usa 3.13.15; el despliegue está preparado para 3.13. | Conservar esta versión mayor. |
| Django | 5.2 LTS | `requirements.txt` fija 6.1.2. | Validar con el cliente si es una condición de entrega. Adaptar APIs y ejecutar toda la regresión en un entorno separado antes de cambiar la versión. |
| Base de datos | MySQL 8.0 | SQLite local y PostgreSQL en Neon. La preparación del esquema admite esos dos motores. | Confirmar el motor y las capacidades del hosting definitivo. Agregar soporte y migración a MySQL como trabajo específico; cambiar una variable no basta. |
| Pantallas | Plantillas Django, CSS propio y JavaScript puro | Coincide con el enfoque actual, sin React ni jQuery. | Mantener la interfaz. Separar servicios sin rehacer las pantallas. |
| Reglas de negocio | Servicios comunes para pantallas y API | Hay módulos de permisos, organización, documentos e identidad. Parte de la lógica transaccional sigue en `views.py`, `accounts.py` y `subsesiones.py`. | Extraer gradualmente servicios probados para alta, programación, inicio, asistencia, firmas y cierre. |
| API e integraciones | DRF, OpenAPI, `/api/v1/`, autenticación por integración y JWT para una app | API interna con vistas Django, sesión y CSRF. No hay capa de integraciones externas ni documentación OpenAPI. | Conservar la API interna funcional. Definir primero qué integraciones se entregarán; no convertir el QR en una API de integración. |
| Seguridad | Argon2, django-axes, django-otp y django-csp | Hashes de Django, validación de contraseña, CSRF, límites propios al login, cookies seguras y HTTPS en hosting. Las bibliotecas y funciones adicionales enumeradas no están implementadas. | Evaluar requisitos concretos y añadir protección con pruebas de recuperación, bloqueo y compatibilidad con QR. No declarar equivalencia por tener medidas alternativas. |
| Tablas y columnas | Tablas en singular, prefijos únicos de tres letras, PK `prefijo_id`, FK con el nombre de la PK de origen | El núcleo usa tablas como `usuarios`, `sesiones`, `asistencias`, con `id` y nombres sin prefijos. Las tablas y puentes administrados por Django también requieren inventario. | Diseñar un diccionario de nombres y un mapeo de migración. Los campos Python pueden conservar nombres claros mediante `db_column`; los tres campos personales siguen separados. |
| Tipos de fecha | DATETIME/TIMESTAMP, nunca texto | Programación y subsesiones usan DateTimeField. Parte del núcleo, auditoría y firmas antiguas usa TextField con fechas ISO. | Convertir con comprobación de valores, zonas horarias y recuentos; no sustituir tipos a ciegas. |
| Identificadores | BIGINT o equivalente de al menos diez dígitos y FK del mismo tipo | El esquema PostgreSQL del núcleo declara BIGINT; los modelos gestionados usan BigAutoField. Hay PK compartidas en relaciones uno a uno. | Verificar el inventario real, los puentes y las PK compartidas frente a la regla de una PK propia por tabla. No es necesario convertir indiscriminadamente todos los BIGINT a NUMERIC. |
| Restricciones | Relaciones `REL_001` correlativas y UK con `UK_` | Hay restricciones explícitas con otros nombres y otras generadas por Django o el esquema inicial. | Registrar todas las relaciones y claves únicas; luego renombrarlas mediante migraciones específicas por motor. |
| Borrado | NO ACTION/RESTRICT, baja lógica y borrado controlado | El núcleo PostgreSQL declara RESTRICT. Algunos modelos Django usan `models.CASCADE`; el ORM puede borrar relaciones aunque la FK física no tenga ON DELETE CASCADE. | Revisar ambos niveles. No afirmar que todo el sistema usa cascada física. Aplicar protección y bajas lógicas donde corresponda, conservando la limpieza explícita de datos de prueba fuera del uso normal. |
| Normalización | Al menos 3FN y excepciones documentadas | Las sedes y áreas múltiples usan tablas de relación separadas. Hay un campo de nombre completo de compatibilidad, referencias de sede/área principal y JSON de formularios e historial. Los materiales de EPP/pañol se describen como texto. | Documentar los snapshots históricos y la compatibilidad. Si se necesita consultar cada material y cantidad, crear detalles estructurados. No eliminar evidencia histórica para evitar repeticiones aparentes. |
| Compatibilidad MySQL | Motor de entrega propuesto | Hay SQL distinto para SQLite/PostgreSQL y restricciones únicas condicionales para el superusuario base y la subsesión abierta. | Sustituir o complementar las restricciones que MySQL no soporte con un diseño equivalente y transacciones verificadas. No omitir silenciosamente las garantías. |
| Hosting definitivo | Instalación y estáticos para cPanel | La demo está desplegada en Vercel con Neon. Hay scripts PowerShell, pero no un paquete definitivo de cPanel. | Preparar despliegue, estáticos, variables, respaldos y restauración según el hosting contratado; mantener la demo separada. |

## Secuencia de adaptación propuesta

1. Confirmar con el cliente qué reglas son obligatorias para asistencia y obtener el modelo específico si existe. Acordar Django, motor, hosting y alcance real de integraciones.
2. Construir el diccionario de tablas, columnas, PK, FK, restricciones y bajas lógicas. Registrar los tres campos de identidad como datos independientes.
3. Crear una copia aislada de los datos y probar conversiones de fechas y esquema. Comparar usuarios, actividades, asistentes, permisos y firmas antes y después.
4. Separar servicios y adaptar las dependencias y el motor sin alterar los flujos aprobados. Conservar reglas de permisos y estados transaccionales.
5. Repetir las pruebas funcionales, de concurrencia, de exportación y de restauración. Validar el entorno definitivo antes de sustituir la demo.

## Primer cambio local: alta directa

El alta inicial pasa directamente al formulario en una base nueva, sin código de instalación. Se conservan CSRF, validaciones, identidad separada, varias sedes y áreas, alta atómica y cierre permanente tras el primer superusuario. Se retiran la pantalla y el comando de generación de códigos y se conserva la marca de instalación.

Esta revisión no cambia Django ni el motor, no renombra el esquema y no aplica una migración integral a Neon. No modifica ni borra las cuentas existentes.


## Adaptación posterior del modelado

La tabla anterior conserva el inventario inicial. La implementación posterior cambia a Django 5.2 LTS, añade MySQL 8/PyMySQL y el esquema relacional normalizado. El estado vigente, las excepciones documentadas y la migración están en [MODELADO_MYSQL.md](MODELADO_MYSQL.md). No considerar las recomendaciones iniciales como una descripción del código ya adaptado. La adaptación se comprobó primero de forma aislada; la migración posterior de la demo está registrada en MIGRACION_NEON_2026-12-12.md.
