# Revisión del sistema de biblioteca

Base revisada [df9c253](https://github.com/MaximoCaceres/tpi_laboratorio/tree/df9c253). Los cambios se limitan a la aplicación real y sus archivos de desarrollo. La demo conserva su versión original.

## Hallazgos y verificación

| Prioridad | Archivo o módulo | Causa y cambio | Verificación |
|---|---|---|---|
| Crítica | app/config/settings.py | Había credenciales predeterminadas. Se exigen variables de entorno y se ocultan parámetros SQL. | Revisión de archivos. Rotación externa pendiente |
| Crítica | schemas/usuario.py y routers/usuario.py | El rol podía asignarse desde registro o perfil. Ahora los schemas separan perfil y administración. | API, registro y permisos |
| Crítica | js/ui.js | Las tablas interpretaban HTML de usuarios. Ahora se construyen con nodos y texto. | Chromium mostró etiquetas como texto |
| Crítica | routers/prestamos.py | Se ignoraba al lector elegido. Se valida el rol antes de delegar el préstamo. | API y Chromium |
| Crítica | js/loans.js | Dos eventos procesaban la devolución. Un único botón espera confirmación y se bloquea durante el envío. | Cero PATCH al cancelar y uno al aceptar |
| Alta | services/prestamos_services.py y migración 001 | Dos transacciones podían reservar el mismo libro. Se bloquean filas y se impone un índice único sobre el ejemplar activo. Las devoluciones dejan NULL en esa columna. | MySQL InnoDB, dos solicitudes simultáneas de alta y dos de devolución |
| Alta | services/auth_service.py | Se lanzaban funciones de excepción sin ejecutarlas. Se corrigen login y duplicados. | API, 401 y 409 |
| Alta | app/main.py | Se serializaban errores de Pydantic con información no serializable. Se devuelven ubicación, tipo y mensaje. | API, 422 |
| Alta | middleware/error_handler.py | Se enviaba al cliente la excepción interna. Se registra el tipo de fallo y se devuelve un mensaje genérico. | Revisión de código |
| Alta | services/libro_service.py y usuario_services.py | La eliminación física rompía referencias. Las bajas lógicas conservan el historial y se bloquean con préstamos abiertos. | API, historial y registros inactivos |
| Alta | schemas/libros.py y config/database.py | La editorial ausente se confundía con un ISBN repetido. Se admite omitirla y se guarda texto vacío. Los errores de integridad se distinguen por código. | API, alta sin editorial |
| Alta | models/libros.py | Una respuesta anidada suponía disponibilidad. Se calcula con la misma expresión SQL en todas las consultas. | API, antes y después de devolver |
| Alta | js/main.js | Los clientes consultaban rutas administrativas. El panel inicializa secciones según el perfil. | Chromium, cambio de sesión |
| Alta | js/api.js y ui.js | Una petición fallida devolvía null y se anunciaba éxito. El cliente propaga errores y trata 204 por separado. | Revisión y prueba de flujos del panel |
| Media | schemas/libros.py | La edición y el alta normalizaban distinto. Se unifican ISBN-10 e ISBN-13 con dígito de control. | API, edición, duplicado, búsqueda y formato inválido |
| Media | schemas/prestamo.py | Faltaba la fecha prevista. Se calcula en UTC con plazo configurable. | API, plazo y fecha del panel |
| Media | models/libros.py | Se consultaba disponibilidad por cada libro. Se usa EXISTS y carga conjunta de la categoría. | Con cuatro libros se pasó de siete SELECT a dos, incluida autenticación |
| Media | routers/ y security/dependencies.py | La sesión síncrona bloqueaba rutas async. Los handlers con acceso SQL pasan a def. | Revisión y pruebas con solicitudes simultáneas |
| Media | js/ y routers/libros.py | Había varios caminos para búsquedas, respuestas y eventos. Se separan módulos y consultas compartidas. | Chromium y API |
| Baja | schemas/ y config/ | Se usaban opciones de Pydantic v1. Se actualizan validación, lectura de atributos y serialización. | Inicio de API, OpenAPI y pytest |

## Pruebas realizadas

- Python 3.12 en Linux, entorno nuevo e instalación desde requirements-dev.txt. pip check sin conflictos.
- SQLite temporal con siete pruebas aprobadas. La prueba exclusiva de MySQL se omite de forma explícita.
- MySQL Community Server 8.4 con ocho pruebas aprobadas. El segundo préstamo y la segunda devolución simultáneos recibieron 409.
- Chromium con FastAPI y MySQL para el flujo principal. Prueba repetible en tests/panel.py con SQLite. El CDN de iconos se sustituyó por CSS vacío durante la prueba automatizada.
- Migración sobre una base de ensayo creada con los modelos originales. Se detectaron préstamos activos duplicados. Tras resolver el dato de ensayo, se verificaron actualización, reversión y nueva actualización conservando el usuario, el libro, su ISBN anterior y dos movimientos.
- Starlette emite una advertencia de obsolescencia al usar el alias BlockingPortal de AnyIO en TestClient. Se mantiene visible para revisarla al actualizar dependencias.

## Antes de integrar

1. Rotar la contraseña de MySQL y la clave JWT que estaban en el historial. La limpieza de archivos no invalida credenciales anteriores.
2. Preparar un respaldo y probar Alembic sobre una copia local. No se accedió a la base real ni se ejecutó la instalación en Windows.
3. Revisar el cambio por commit. La mayor parte de las eliminaciones corresponde al entorno virtual de Windows, archivos compilados y cachés.
4. Revisar ISBN históricos y préstamos abiertos. Los datos anteriores nunca se corrigen automáticamente.

Como mejoras futuras quedan la paginación visual para catálogos grandes y la gestión individual de vencimientos y renovaciones.
