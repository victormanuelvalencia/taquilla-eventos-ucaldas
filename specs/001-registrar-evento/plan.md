# Plan: 001 registrar-evento

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.puml`, `docs/vistas/03-desarrollo.puml` y `specs/001-registrar-evento/spec.md` (`docs/arquitectura.md` se encuentra aún en construcción en Semana 0).

## Decisiones que aplican

- **ADR-001 (`Propuesto`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica aislar completamente las entidades de dominio (`Organizador`, `Evento`, `Localidad`, `EstadoEvento`), los puertos (`RegistrarEventoPort`, `RepositorioEventos`) y el caso de uso (`RegistrarEvento`) dentro de `backend/src/core/`, sin importaciones hacia FastAPI, Pydantic, `psycopg` ni adaptadores externos. El adaptador HTTP del organizador y el adaptador de persistencia PostgreSQL se conectan exclusivamente mediante dichos puertos desde `backend/src/config/bootstrap.py`, garantizando la regla de dependencia verificada por `import-linter`.

- **ADR-002 (`Propuesto`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Implica persistir los organizadores, eventos y localidades en **PostgreSQL** mediante el adaptador de persistencia relacional y migraciones en `backend/db/migrations/`, aplicando restricciones defensivas directamente en el esquema (`CHECK (aforo > 0)`, `CHECK (precio_cop >= 0)`, validación de estado válido e índice único sin distinción de mayúsculas/minúsculas para nombres de localidad por evento). Los bloqueos de concurrencia de cupos (`pg_advisory_xact_lock`, `SELECT ... FOR UPDATE`) y el índice de pagos no intervienen en `CU-01`.

- **ADR-003 (`Propuesto`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-01` **no consume el puerto `Reloj`** (en concordancia con `docs/vistas/03-desarrollo.puml` y el escenario de `spec.md` que permite registrar borradores sin validar fecha futura). No obstante, aplica la convención de almacenamiento temporal definida en `ADR-003` y `01-logica.puml`: `Evento.fecha_hora_inicio` se modela en UTC (`datetime` consciente de zona horaria / `TIMESTAMPTZ` en PostgreSQL) y se convierte o formatea en `America/Bogota` únicamente en la capa de presentación/adaptadores.

- **ADR-007 (`Propuesto`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica construir:
  - El núcleo (`backend/src/core/`) en **Python 3.12+** usando únicamente librería estándar (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `uuid`, `enum.Enum`).
  - El adaptador de entrada web en **FastAPI + Uvicorn** con DTOs **Pydantic** (`backend/src/adapters/in_/http/`), sin lógica de negocio en controladores ni esquemas HTTP.
  - El adaptador de persistencia con **`psycopg` (v3)** y SQL explícito parametrizado (`backend/src/adapters/out/persistence/`), sin ORM.
  - La interfaz de administración en **Vue 3 (Composition API) + TypeScript + Vite**, con `vue-router` y `Pinia`, consumiendo el contrato OpenAPI de FastAPI (`frontend/src/api/` y `frontend/src/modules/organizador/`).
  - La verificación estática (`import-linter`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), entorno reproducible (`docker-compose.yml`), datos de demostración (`scripts/datos_demo.py`) y el objetivo heredado de respuesta local `< 2 s` por operación (`RT-06`, `RT-07`).

- **ADRs que no aplican a `CU-01`:** `ADR-004` (pasarelas, mensajería y SIA no intervienen), `ADR-005` (no hay pagos ni compensaciones) y `ADR-006` (no se emiten boletas ni códigos QR).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/vistas/03-desarrollo.puml` y `docs/vistas/01-logica.puml`:

### 1. Núcleo (`backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`backend/src/core/domain/`):**
  - `EstadoEvento` (`enum`): valores `borrador`, `publicado`, `cancelado`.
  - `Organizador` (`@dataclass`): `id: UUID`, `nombre: str`, `correo: str`.
  - `Localidad` (`@dataclass`): `id: UUID`, `evento_id: UUID`, `nombre: str`, `aforo: int`, `precio_cop: Decimal`, con `validar_invariantes()` (nombre obligatorio no vacío tras recorte de espacios, `aforo > 0`, `precio_cop >= 0` y sin parte decimal fraccionaria en COP).
  - `Evento` (`@dataclass`): `id: UUID`, `organizador_id: UUID`, `nombre: str`, `fecha_hora_inicio: datetime`, `lugar: str`, `estado: EstadoEvento`, `localidades: list[Localidad]`, con validaciones de campos obligatorios no vacíos (`nombre`, `lugar`, `fecha_hora_inicio`), validación de unicidad de nombres de localidad en el evento (sin distinguir mayúsculas/minúsculas ni espacios extremos) y métodos `editar_borrador(nombre, fecha_hora_inicio, lugar)`, `agregar_localidad(localidad)`, `actualizar_localidad(localidad)` y eliminación de localidad en estado `borrador` *(nota: `01-logica.puml` muestra `agregar_localidad` y `actualizar_localidad`; la eliminación de localidad es requerida por los escenarios 8, 20, 23 y 25 de `spec.md` y opera sobre la misma composición `Evento *-- Localidad`)*. Rechaza cualquier modificación cuando `estado != EstadoEvento.borrador` (`publicado` o `cancelado`).
  - Excepciones de dominio puras (p. ej., errores de validación de invariantes, estado no editable, pertenencia inválida o recurso no encontrado) definidas dentro de `core/domain/`.

- **Puertos de entrada (`backend/src/core/ports/in_/`):**
  - `RegistrarEventoPort` (`typing.Protocol`, `CU-01: crear, editar y consultar`): expone las operaciones de caso de uso para:
    - Listar organizadores registrados (para selección de perfil en el módulo organizador).
    - Crear evento en estado `borrador` (con 0, 1 o varias localidades iniciales, sin validar fecha futura).
    - Listar eventos propios de un organizador seleccionado y consultar el detalle de un evento propio con sus localidades.
    - Editar datos generales de un evento propio en estado `borrador`.
    - Agregar, actualizar y eliminar una localidad de un evento propio en estado `borrador`.
    - Tipos de entrada/salida en Python estándar (comandos/datos del núcleo, sin DTOs Pydantic).

- **Puertos de salida (`backend/src/core/ports/out/`):**
  - `RepositorioEventos` (`typing.Protocol`): único puerto de salida usado por `CU-01` según `docs/vistas/03-desarrollo.puml`, con operaciones para consultar organizadores registrados (`listar_organizadores`, `obtener_organizador`), guardar un evento nuevo con sus localidades, listar eventos por `organizador_id`, obtener un evento con sus localidades por `evento_id` y persistir actualizaciones del borrador y sus localidades.

- **Casos de uso (`backend/src/core/application/`):**
  - `RegistrarEvento`: implementa `RegistrarEventoPort`; orquesta `Organizador`, `Evento`, `Localidad` y `RepositorioEventos` para validar existencia del organizador seleccionado, verificar existencia del evento/localidad, garantizar propiedad (`evento.organizador_id == organizador_id`) en consulta de detalle y ediciones, delegar transiciones e invariantes a `Evento` y `Localidad`, y persistir mediante `RepositorioEventos`.

### 2. Adaptadores (`backend/src/adapters/` y `frontend/`)

- **Web (`backend/src/adapters/in_/http/` y `frontend/`):**
  - **Backend HTTP (`backend/src/adapters/in_/http/`):** `AdaptadorWebOrganizador` (router FastAPI + DTOs Pydantic de petición/respuesta). Expone endpoints REST/OpenAPI para listar organizadores registrados, registrar evento en borrador, listar eventos propios del organizador seleccionado, consultar detalle de un evento propio, actualizar datos generales del borrador y agregar/actualizar/eliminar localidades. Valida formato básico de entrada en Pydantic (incluyendo conversión de fecha/hora `America/Bogota` a UTC y rechazo de decimales en `precio_cop`), invoca exclusivamente `RegistrarEventoPort` y traduce las excepciones de dominio a respuestas HTTP con mensajes claros (`400`/`422`, `403`, `404`).
  - **Frontend Web (`frontend/`):**
    - `Cliente OpenAPI` (`frontend/src/api/`): cliente HTTP TypeScript tipado contra el esquema OpenAPI de FastAPI.
    - `Módulo Web Organizador` (`frontend/src/modules/organizador/`, con rutas en `vue-router` y estado en `Pinia`): pantalla de selección del perfil de organizador registrado, listado de eventos propios del organizador, vista de detalle con localidades y formularios para crear/editar eventos en borrador y agregar/editar/eliminar localidades mostrando los mensajes de error devueltos por el backend.
- **Persistencia relacional (`backend/src/adapters/out/persistence/`):**
  - `RepositorioEventosPostgres`: implementa `RepositorioEventos` con `psycopg` v3 y SQL explícito parametrizado sobre PostgreSQL. Mapea filas SQL hacia `Organizador`, `Evento` y `Localidad`, y ejecuta en transacción local la creación y actualización de un evento junto con sus localidades (`eventos` + `localidades`) traduciendo violaciones de unicidad/restricciones a errores controlados.
- **Pasarela de pago:** No aplica en `CU-01`.
- **Mensajería:** No aplica en `CU-01`.
- **SIA:** No aplica en `CU-01`.
- **Reloj:** No aplica en `CU-01`.

### 3. Composición / Configuración e Infraestructura de Soporte

- **`backend/src/config/bootstrap.py` (*Composition Root*):** lee variables de entorno (`.env`), configura el acceso a PostgreSQL, instancia `RepositorioEventosPostgres`, lo inyecta en `RegistrarEvento`, crea la aplicación FastAPI y monta `AdaptadorWebOrganizador`.
- **`backend/db/migrations/`:** migración inicial SQL para PostgreSQL con tablas `organizadores`, `eventos` y `localidades`, llaves primarias/foráneas, restricciones `CHECK` e índice único case-insensitive.
- **`scripts/datos_demo.py`:** script ejecutable de datos de demostración (`RT-07`) que carga organizadores registrados (p. ej., `"Oficina de Cultura UCaldas"` con correo `"cultura@ucaldas.edu.co"` y `"Bienestar Universitario"` para verificar aislamiento) y eventos iniciales con localidades.
- **Configuración base del proyecto (`ADR-007`):** archivos iniciales requeridos al ser el primer caso de uso (`docker-compose.yml` con PostgreSQL, `.env.example`, `backend/pyproject.toml` con dependencias aprobadas y configuración de `import-linter`/`ruff`/`mypy`, `frontend/package.json` con dependencias aprobadas y configuración de `vue-tsc`/`vite`, y actualización de `README.md` si aplica para arranque desde cero).

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/001-registrar-evento/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Registrar un evento nuevo en borrador con una o varias localidades | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `RegistrarEventoPort`, `RegistrarEvento`, `Evento`, `Localidad`, `EstadoEvento`, `Organizador`, `RepositorioEventos`, `RepositorioEventosPostgres` |
| 2. Registrar un evento en borrador con localidad gratuita de precio cero en COP | `Localidad` (`precio_cop >= 0`), `Evento`, `RegistrarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (precio_cop >= 0)`) |
| 3. Registrar un evento en borrador sin localidades iniciales | `Evento` (`localidades` vacía permitida en `borrador`), `RegistrarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` |
| 4. Consultar únicamente los eventos propios del organizador y el detalle de un evento con sus localidades | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `RegistrarEventoPort`, `RegistrarEvento`, `Organizador`, `Evento`, `Localidad`, `RepositorioEventos`, `RepositorioEventosPostgres` |
| 5. Editar datos generales de un evento propio en borrador | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `RegistrarEventoPort`, `RegistrarEvento`, `Evento.editar_borrador()`, `RepositorioEventos`, `RepositorioEventosPostgres` |
| 6. Agregar una nueva localidad a un evento propio en borrador | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `RegistrarEventoPort`, `RegistrarEvento`, `Evento.agregar_localidad()`, `Localidad`, `RepositorioEventos`, `RepositorioEventosPostgres` |
| 7. Editar una localidad existente de un evento propio en borrador | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `RegistrarEventoPort`, `RegistrarEvento`, `Evento.actualizar_localidad()`, `Localidad`, `RepositorioEventos`, `RepositorioEventosPostgres` |
| 8. Eliminar una localidad de un evento propio en estado borrador | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `RegistrarEventoPort`, `RegistrarEvento`, `Evento` (eliminación de localidad), `RepositorioEventos`, `RepositorioEventosPostgres` |
| 9. Permitir registrar un evento en borrador sin validar fecha futura | `Evento` y `RegistrarEvento` (no dependen de `Reloj` ni validan fecha futura), `AdaptadorWebOrganizador` |
| 10. Rechazar localidad con aforo igual a cero | `Localidad.validar_invariantes()`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (aforo > 0)`) |
| 11. Rechazar actualización de localidad con aforo negativo | `Localidad.validar_invariantes()`, `Evento.actualizar_localidad()`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (aforo > 0)`) |
| 12. Rechazar localidad con precio negativo en COP | `Localidad.validar_invariantes()`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (precio_cop >= 0)`) |
| 13. Rechazar localidad con precio decimal en COP | `Localidad.validar_invariantes()`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`NUMERIC(12, 0)` y `CHECK`) |
| 14. Rechazar registro inicial de evento con nombres de localidad repetidos | `Evento` (validación de unicidad case-insensitive), `RegistrarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (índice único) |
| 15. Rechazar agregar una localidad con nombre repetido sin distinguir mayúsculas ni minúsculas | `Evento.agregar_localidad()`, `RegistrarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (índice único) |
| 16. Rechazar renombrar una localidad con un nombre ya existente en el mismo evento | `Evento.actualizar_localidad()`, `RegistrarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (índice único) |
| 17. Rechazar registro de evento con campos obligatorios vacíos | `Evento` (validación de obligatorios), `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`NOT NULL` / `CHECK`) |
| 18. Rechazar localidad con nombre vacío en un borrador | `Localidad.validar_invariantes()`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`NOT NULL` / `CHECK`) |
| 19. Rechazar consulta o edición de un evento o localidad inexistente | `RegistrarEvento`, `RepositorioEventos`, `RepositorioEventosPostgres`, `AdaptadorWebOrganizador` |
| 20. Rechazar actualización o eliminación de una localidad inexistente en un borrador | `Evento`, `RegistrarEvento`, `AdaptadorWebOrganizador` |
| 21. Impedir consultar o editar eventos pertenecientes a otro organizador | `RegistrarEvento` (valida `evento.organizador_id == organizador_id`), `RepositorioEventos`, `RepositorioEventosPostgres`, `AdaptadorWebOrganizador` |
| 22. Impedir agregar o modificar localidades cuando el evento ya está publicado | `Evento.agregar_localidad()`, `Evento.actualizar_localidad()`, `RegistrarEvento`, `AdaptadorWebOrganizador` |
| 23. Impedir eliminar una localidad cuando el evento ya está publicado | `Evento` (eliminación restringida a `borrador`), `RegistrarEvento`, `AdaptadorWebOrganizador` |
| 24. Impedir editar los datos generales de un evento en estado publicado | `Evento.editar_borrador()`, `RegistrarEvento`, `AdaptadorWebOrganizador` |
| 25. Impedir editar un evento o sus localidades cuando está en estado cancelado | `Evento.editar_borrador()`, `Evento.agregar_localidad()`, `Evento.actualizar_localidad()` y eliminación de localidad, `RegistrarEvento`, `AdaptadorWebOrganizador` |

---

## Flujo

`CU-01` **no es un caso de uso primario** en `docs/drivers.md`, por lo que **no cuenta con diagrama de secuencia** en `docs/vistas/` (la carpeta `docs/vistas/secuencias/` tampoco existe aún en Semana 0).

Siguiendo la vista de desarrollo (`docs/vistas/03-desarrollo.puml`), el flujo de ejecución atraviesa las capas de afuera hacia adentro y retorna por puertos:

1. El **Organizador** interactúa con `Módulo Web Organizador` (`frontend/src/modules/organizador/`), selecciona su perfil de organizador registrado (obtenido vía `Cliente OpenAPI` → `AdaptadorWebOrganizador`) y envía una operación de registro, consulta o edición de evento/localidad.
2. `AdaptadorWebOrganizador` (`backend/src/adapters/in_/http/`) valida la forma del DTO Pydantic (convirtiendo fecha y hora desde `America/Bogota` a `datetime` UTC cuando aplica) e invoca `RegistrarEventoPort`.
3. `RegistrarEvento` (`backend/src/core/application/`) consulta el `Organizador` y, según la operación, consulta o persiste el `Evento` y sus `Localidad` a través de `RepositorioEventos` (`backend/src/core/ports/out/`).
4. El caso de uso valida existencia y propiedad (`evento.organizador_id == organizador_id`), ejecuta las reglas e invariantes sobre `Evento` y `Localidad` (`backend/src/core/domain/`, verificando estado `borrador`, campos obligatorios, `aforo > 0`, `precio_cop` entero `>= 0` y unicidad case-insensitive de nombres de localidad) y guarda el estado resultante vía `RepositorioEventos`.
5. `RepositorioEventosPostgres` (`backend/src/adapters/out/persistence/`) ejecuta las sentencias SQL parametrizadas con `psycopg` v3 sobre PostgreSQL.
6. `AdaptadorWebOrganizador` mapea el resultado (o cualquier excepción de dominio) a respuesta HTTP JSON y el `Módulo Web Organizador` actualiza la vista.

---

## Datos

### Entidades y enumeraciones del dominio (`docs/vistas/01-logica.puml`)

- `EstadoEvento` (`enum`): `borrador`, `publicado`, `cancelado`.
- `Organizador`: `id: UUID`, `nombre: str`, `correo: str`.
- `Evento`: `id: UUID`, `organizador_id: UUID`, `nombre: str`, `fecha_hora_inicio: datetime` (UTC), `lugar: str`, `estado: EstadoEvento`, `localidades: list[Localidad]`.
- `Localidad`: `id: UUID`, `evento_id: UUID`, `nombre: str`, `aforo: int`, `precio_cop: Decimal` (valor entero en COP `>= 0`).

### Tablas del modelo relacional (`PostgreSQL`, `backend/db/migrations/`)

- **`organizadores`**:
  - `id UUID PRIMARY KEY`
  - `nombre VARCHAR(150) NOT NULL CHECK (length(btrim(nombre)) > 0)`
  - `correo VARCHAR(255) NOT NULL UNIQUE`
- **`eventos`**:
  - `id UUID PRIMARY KEY`
  - `organizador_id UUID NOT NULL REFERENCES organizadores(id)`
  - `nombre VARCHAR(200) NOT NULL CHECK (length(btrim(nombre)) > 0)`
  - `fecha_hora_inicio TIMESTAMPTZ NOT NULL`
  - `lugar VARCHAR(200) NOT NULL CHECK (length(btrim(lugar)) > 0)`
  - `estado VARCHAR(20) NOT NULL CHECK (estado IN ('borrador', 'publicado', 'cancelado'))`
- **`localidades`**:
  - `id UUID PRIMARY KEY`
  - `evento_id UUID NOT NULL REFERENCES eventos(id) ON DELETE CASCADE`
  - `nombre VARCHAR(120) NOT NULL CHECK (length(btrim(nombre)) > 0)`
  - `aforo INTEGER NOT NULL CHECK (aforo > 0)`
  - `precio_cop NUMERIC(12, 0) NOT NULL CHECK (precio_cop >= 0 AND precio_cop = TRUNC(precio_cop))`
  - Índice único: `CREATE UNIQUE INDEX uq_localidades_evento_nombre_ci ON localidades (evento_id, LOWER(BTRIM(nombre)))`

---

## Fuera de alcance

- Publicación de eventos en cartelera (`CU-02`) y cancelación de eventos con anulación de reservas, reembolsos y notificaciones (`CU-10`).
- Cartelera pública y consulta de disponibilidad para compradores (`CU-03`).
- Creación de reservas temporales, consulta de descuentos en `ServicioSIA`, control de tope de 4 boletas, expiración de 10 minutos y cierre de ventas con `Reloj` (`CU-04`, `CU-05`, `CU-09`).
- Procesamiento de pagos, reintentos, confirmaciones tardías y emisión/envío de boletas y códigos QR (`CU-06`, `CU-07`, `CU-08`).
- Registro o administración de cuentas de `Organizador` desde la interfaz web o autenticación con contraseña (los organizadores registrados provienen del script de datos de demostración).
- Diseño visual avanzado o personalización gráfica compleja (`docs/vision.md`).
- Suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR para implementar `CU-01`: las decisiones de estilo hexagonal, persistencia en PostgreSQL, representación temporal y stack tecnológico (Python/FastAPI + `psycopg` v3 + Vue 3/TypeScript) están cubiertas en `ADR-001`, `ADR-002`, `ADR-003` y `ADR-007`, y todos los componentes corresponden a `docs/vistas/01-logica.puml` y `docs/vistas/03-desarrollo.puml`.

*(Nota de proceso de Semana 0: `ADR-001`, `ADR-002`, `ADR-003` y `ADR-007` figuran actualmente en estado `Propuesto` pendientes de consolidación a `Aceptado` al iniciar la Iteración 1 según `README.md` y `RI-05`, y `docs/arquitectura.md` aún está en construcción.)*
