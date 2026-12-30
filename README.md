# Biblioteca Digital

Proyecto académico de la Tecnicatura Universitaria en Programación de la UTN Villa María. Gestiona el catálogo, los lectores y el ciclo de préstamo de ejemplares. El panel consume una API REST con autenticación JWT.

[Demo con datos ficticios](https://maximocaceres.github.io/tpi_laboratorio/demo-biblioteca.html) · [Informe de revisión](REVISION.md)

## Uso

Un cliente consulta el catálogo, solicita ejemplares y devuelve sus propios préstamos. Un bibliotecario administra libros, categorías y usuarios, registra préstamos a nombre de otros lectores y accede a las estadísticas.

El panel usa HTML, CSS y JavaScript modular. La API usa FastAPI, Pydantic v2, SQLAlchemy y PyMySQL. MySQL InnoDB mantiene las relaciones y la unicidad de los préstamos activos. Las contraseñas se guardan con bcrypt.

## Instalación en Windows

Usá Python 3.12 y MySQL 8.4 con InnoDB. Abrí la carpeta en VS Code y ejecutá en PowerShell desde la raíz del repositorio.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Pegá la clave generada en `SECRET_KEY` dentro de `.env`. Configurá `DATABASE_URL` con un usuario local de MySQL y una contraseña nueva. Codificá los caracteres reservados de la URL. Guardá el archivo solo en tu equipo. Si usabas las credenciales publicadas anteriormente, rotalas antes de iniciar el servicio. Los tokens anteriores requieren volver a iniciar sesión.

### Base nueva

En MySQL creá la base y asigná permisos sobre ella a la cuenta de la aplicación. La migración necesita permisos para crear y alterar tablas e índices.

```sql
CREATE DATABASE biblioteca_bd CHARACTER SET utf8mb4;
```

### Base existente

Hacé un respaldo y ensayá primero en una copia. La revisión 001 admite las cuatro tablas originales sin versionar. Si el esquema difiere del original, revisá la migración antes de aplicarla. Detené las escrituras durante la actualización. Consultá los ejemplares con varios préstamos abiertos.

```sql
SELECT libro_id, COUNT(*) AS abiertos
FROM prestamos WHERE fecha_devolucion IS NULL
GROUP BY libro_id HAVING COUNT(*) > 1;
```

Si devuelve filas, verificá los movimientos de cada ejemplar antes de corregirlos. La migración se detiene ante préstamos abiertos duplicados. Los ISBN anteriores se conservan. Para revisar los formatos históricos antes de editarlos podés consultar los valores sin espacios ni guiones.

```sql
SELECT id, isbn, UPPER(REPLACE(REPLACE(isbn, '-', ''), ' ', '')) AS normalizado
FROM libros ORDER BY normalizado;
```

### Migrar e iniciar

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Abrí el [panel local](http://127.0.0.1:8000/panel/) o [Swagger UI](http://127.0.0.1:8000/docs). FastAPI sirve la página, los estilos y los módulos. No abras el HTML con doble clic ni publiques el directorio raíz del proyecto. Los iconos de Font Awesome se descargan desde un CDN.

Para volver al esquema anterior en una copia, ejecutá `.\.venv\Scripts\python.exe -m alembic downgrade base`. Se conservan las tablas originales y se retiran las columnas y el índice de esta revisión. El proceso se bloquea si hay bajas lógicas. En ese caso recuperá el respaldo. MySQL puede confirmar operaciones DDL parcialmente, por lo que el respaldo es fundamental.

### Primera cuenta de bibliotecario

El registro público crea clientes. Si todavía no hay un bibliotecario, registrá tu cuenta y verificá su ID y correo en MySQL. Reemplazá ambos ejemplos antes de ejecutar la actualización.

```sql
SELECT id, email, rol FROM usuarios WHERE email = 'tu-correo@example.com';
UPDATE usuarios SET rol = 'BIBLIOTECARIO'
WHERE id = 123 AND email = 'tu-correo@example.com' AND activo = 1;
```

Volvé a iniciar sesión. En Swagger podés usar el valor de `access_token` de la respuesta de login en **Authorize**.

## API

| Ruta | Operación |
|---|---|
| POST /auth/register y /auth/login | Registro e inicio de sesión |
| GET y PUT /usuarios/me | Perfil personal |
| GET /libros/ y /categorias/ | Listados con skip y limit opcionales |
| POST /libros/buscar | Filtros por título, autor, categoría o ISBN |
| GET /libros/disponibles | Ejemplares sin préstamos activos |
| POST /prestamos/ | Alta con libro_id y usuario_id opcional para bibliotecarios |
| GET /prestamos/mis-prestamos/activos y /prestamos/mis-prestamos/historial | Movimientos propios |
| PATCH /prestamos/{id}/devolver | Registrar devolución |
| GET /dashboard/estadisticas | Indicadores para bibliotecarios |

## Estructura

- `app/config` carga el entorno y administra sesiones de base de datos.
- `app/models` y `app/schemas` definen persistencia, validación y respuestas.
- `app/routers`, `app/services` y `app/security` separan HTTP, reglas de negocio y permisos.
- `index.html`, `styles.css` y `js/` forman el panel real.
- `migrations/` versiona el esquema. `tests/` contiene pruebas de API y navegador.
- `docs/` contiene la demo independiente.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Por defecto se usa SQLite temporal y se omite la prueba de concurrencia de MySQL. Para incluirla, creá una base MySQL vacía de uso exclusivo para pruebas cuyo nombre termine en `_test`. Configurá la URL localmente con credenciales de prueba. La suite deja sus datos en esa base y exige otra base vacía en la siguiente ejecución.

```powershell
$env:TEST_DATABASE_URL = Read-Host "URL SQLAlchemy de la base de pruebas vacía"
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:TEST_DATABASE_URL
```

La prueba opcional del panel inicia un servidor temporal y usa SQLite aislado.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m tests.panel
```

## Decisiones y límites

- Cada libro representa un ejemplar. Los ISBN y correos permanecen reservados al desactivar registros. Las categorías vinculadas a libros históricos permanecen protegidas.
- La fecha prevista se calcula en UTC sumando `LOAN_DAYS` a la fecha de préstamo. El valor inicial es 14. Cambiarlo también afecta a consultas históricas. Para renovaciones individuales habría que persistir el vencimiento.
- La sesión se conserva en la pestaña. El servidor consulta el usuario activo y su rol en cada petición. El plazo predeterminado del JWT es de 30 minutos.
- El panel trae los listados completos para el volumen académico. La API permite paginar el catálogo y las categorías. Antes de un despliegue público revisá HTTPS, orígenes, acceso a la base y política de sesiones.
