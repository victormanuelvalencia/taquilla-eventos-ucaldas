# Plan: 002 publicar-evento

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/diagramas/01-logica.puml`, `docs/diagramas/03-desarrollo.puml`, `specs/001-registrar-evento/plan.md` y `specs/002-publicar-evento/spec.md`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica aislar completamente la lógica de publicación dentro de `src/backend/src/core/` (`Evento.publicar()`, `PublicarEventoPort`, `RepositorioEventos` y `PublicarEvento`) sin importaciones hacia FastAPI, Pydantic, `psycopg` ni adaptadores externos. El adaptador HTTP de administración (`AdaptadorWebOrganizador`) y el adaptador de persistencia (`RepositorioEventosPostgres`) se ensamblan mediante `src/backend/src/config/bootstrap.py`, cumpliendo la regla de dependencia verificada con `import-linter`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Implica persistir la transición de estado de `eventos` (`borrador` → `publicado`) en **PostgreSQL** mediante `RepositorioEventosPostgres` y el esquema creado en `src/backend/db/migrations/001_esquema_inicial.sql` (reutilizando las restricciones `CHECK (estado IN ('borrador', 'publicado', 'cancelado'))`, `CHECK (aforo > 0)`, `CHECK (precio_cop >= 0 AND precio_cop = TRUNC(precio_cop))` y el índice único `uq_localidades_evento_nombre_ci`). La lectura del evento y actualización del estado se ejecutan dentro de una transacción ACID local con `SELECT ... FROM eventos WHERE id = %s FOR UPDATE` para serializar publicaciones concurrentes o ediciones simultáneas de borrador. No intervienen `GestorTransacciones` ni bloqueos sobre cupos de reservas.

- **ADR-007 (`Aceptado`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`src/backend/src/core/`) en **Python 3.12+** usando únicamente librería estándar (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `uuid`, `enum.Enum`).
  - El adaptador HTTP de entrada en **FastAPI + Uvicorn** con DTOs **Pydantic** (`src/backend/src/adapters/in_/http/`), sin lógica de negocio en controladores ni esquemas.
  - El adaptador de persistencia con **`psycopg` (v3)** y SQL explícito parametrizado (`src/backend/src/adapters/out/persistence/`), sin ORM.
  - La extensión del **Módulo Web Organizador** en **Vue 3 (Composition API) + TypeScript + Vite**, con `vue-router` y `Pinia`, consumiendo el contrato OpenAPI de FastAPI (`src/frontend/src/api/` y `src/frontend/src/modules/organizador/`).
  - La verificación estática (`import-linter`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), actualización de datos de demostración (`src/scripts/datos_demo.py`) y el objetivo de respuesta local `< 2 s` por operación (`RT-06`, `RT-07`).

- **ADRs que no aplican a `CU-02`:**
  - **ADR-003 (Puerto `Reloj`):** Conforme a `docs/diagramas/03-desarrollo.puml`, `docs/diagramas/01-logica.puml` (`Evento.publicar()` sin parámetro `ahora`) y la definición aprobada en `spec.md`, **`CU-02` no consulta el puerto `Reloj`**; permite pasar un evento de `borrador` a `publicado` aunque su `fecha_hora_inicio` ya haya pasado (manteniendo `fecha_hora_inicio` en UTC/`TIMESTAMPTZ` conforme a la convención del modelo). El ocultamiento en cartelera y el cierre de reservas/pagos por hora de inicio se aplican en `CU-03`, `CU-04`, `CU-06` y `CU-09`.
  - **ADR-004 (`PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`):** No intervienen pasarelas de pago, mensajería ni consulta SIA al publicar un evento.
  - **ADR-005 (Máquina de estados de `Pago`):** No hay pagos ni compensaciones en `CU-02`.
  - **ADR-006 (Boletas y `CodigoQR`):** No se generan boletas ni códigos QR en `CU-02`.

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/diagramas/03-desarrollo.puml` y `docs/diagramas/01-logica.puml` (extendiendo los archivos base introducidos por `CU-01`):

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`src/backend/src/core/domain/`):**
  - `Evento` (`src/backend/src/core/domain/evento.py`): implementa el método `publicar() -> None` definido en `01-logica.puml`. Verifica que `estado == EstadoEvento.borrador` (rechazando si ya es `publicado` o `cancelado`), valida campos obligatorios del evento no vacíos (`nombre`, `lugar`, `fecha_hora_inicio`), exige `len(localidades) >= 1`, ejecuta `validar_invariantes()` en cada `Localidad` (`nombre` obligatorio, `aforo > 0`, `precio_cop` entero `>= 0` en COP), verifica unicidad case-insensitive tras recorte de espacios de nombres de localidades y transiciona `estado = EstadoEvento.publicado`. Mantiene la inmutabilidad posterior bloqueando `editar_borrador()`, `agregar_localidad()`, `actualizar_localidad()` y la eliminación de localidades cuando `estado != EstadoEvento.borrador`.
  - `Localidad`, `Organizador`, `EstadoEvento` y excepciones de dominio (`src/backend/src/core/domain/excepciones.py`, `localidad.py`, `organizador.py`): reutiliza entidades y excepciones puras de `CU-01`, incorporando o precisando las excepciones de dominio necesarias para publicación inválida (sin localidades o estado no publicable).

- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `PublicarEventoPort` (`src/backend/src/core/ports/in_/publicar_evento_port.py`, `typing.Protocol`, `CU-02`): expone la operación para publicar un evento en cartelera recibiendo los identificadores del organizador seleccionado y del evento (en tipos Python estándar, sin Pydantic) y retornando el evento actualizado con sus localidades.

- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  - `RepositorioEventos` (`src/backend/src/core/ports/out/repositorio_eventos.py`, `typing.Protocol`): único puerto de salida usado por `CU-02` según `docs/diagramas/03-desarrollo.puml`. Reutiliza la consulta de organizador y evento (`obtener_organizador`, `obtener_evento`) y asegura la operación para persistir la transición de estado del evento (`actualizar_evento` / `guardar_evento`).

- **Casos de uso (`src/backend/src/core/application/`):**
  - `PublicarEvento` (`src/backend/src/core/application/publicar_evento.py`): implementa `PublicarEventoPort`; orquesta `RepositorioEventos` y `Evento` para verificar existencia del `Organizador` seleccionado y del `Evento` (escenario 14), validar estrictamente la propiedad `evento.organizador_id == organizador_id` (escenario 15), invocar `evento.publicar()` sin consultar `Reloj` (escenarios 1–13) y persistir el cambio a estado `"publicado"` mediante `RepositorioEventos`.

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Web (`src/backend/src/adapters/in_/http/` y `src/frontend/`):**
  - **Backend HTTP (`src/backend/src/adapters/in_/http/`):** `AdaptadorWebOrganizador` (`adaptador_web_organizador.py`, `esquemas_organizador.py`, `errores_http.py`). Añade el endpoint REST/OpenAPI de publicación (p. ej. `POST /api/organizador/eventos/{evento_id}/publicar`) recibiendo la identificación del organizador seleccionado, delegando exclusivamente en `PublicarEventoPort`, retornando el DTO del evento publicado y traduciendo las excepciones de dominio a códigos HTTP claros (`403` pertenencia inválida, `404` evento u organizador no encontrado, `409` evento ya publicado/cancelado o inmutable, `400`/`422` evento sin localidades o invariantes inválidas).
  - **Frontend Web (`src/frontend/`):**
    - `Cliente OpenAPI` (`src/frontend/src/api/organizador.ts`): añade la operación tipada para publicar un evento en cartelera y normaliza los errores devueltos por el backend.
    - `Módulo Web Organizador` (`src/frontend/src/modules/organizador/store.ts`, `OrganizadorEventosView.vue`, `EventoDetalleView.vue`): añade la acción de publicar en cartelera sobre eventos propios en estado `borrador`, actualiza de inmediato el estado en pantalla a `publicado`, bloquea los controles de edición/eliminación de localidades y nueva publicación tras publicar (o si está `cancelado`), y muestra los mensajes de error devueltos por el backend sin duplicar reglas en cliente.

- **Persistencia relacional (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioEventosPostgres` (`repositorio_eventos_postgres.py`): implementa la persistencia de la transición a `'publicado'` con `psycopg` v3 y SQL explícito parametrizado. Ejecuta lectura y actualización de estado en una transacción ACID local usando `SELECT ... FROM eventos WHERE id = %s FOR UPDATE` para evitar condiciones de carrera frente a ediciones simultáneas de borrador o dobles publicaciones concurrentes, traduciendo errores de integridad a excepciones controladas.

- **Pasarela de pago / Mensajería / SIA / Reloj:** No aplican en `CU-02` (conforme a `docs/diagramas/03-desarrollo.puml` y la definición funcional aprobada).

### 3. Composición / Configuración e Infraestructura de Soporte

- **`src/backend/src/config/bootstrap.py` (*Composition Root*):** instancia `PublicarEvento` inyectando `RepositorioEventosPostgres` y conecta `PublicarEventoPort` al router `AdaptadorWebOrganizador`.
- **`src/scripts/datos_demo.py`:** asegura datos semilla idempotentes para demostrar todos los escenarios de `CU-02` (borrador publicable con localidades, borrador con localidad gratuita de `0 COP`, borrador sin localidades, borrador con fecha/hora pasada y eventos ya en `publicado` y `cancelado` entre dos organizadores).
- **Migraciones (`src/backend/db/migrations/`):** reutiliza `001_esquema_inicial.sql` creado en `CU-01` sin requerir nuevas tablas ni columnas.

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/002-publicar-evento/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Publicar en cartelera un evento en borrador con una o varias localidades | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `PublicarEventoPort`, `PublicarEvento`, `Evento.publicar()`, `Localidad.validar_invariantes()`, `EstadoEvento`, `RepositorioEventos`, `RepositorioEventosPostgres` |
| 2. Publicar en cartelera un evento en borrador con localidad gratuita de precio cero en COP | `Módulo Web Organizador`, `Cliente OpenAPI`, `AdaptadorWebOrganizador`, `PublicarEvento`, `Evento.publicar()`, `Localidad.validar_invariantes()` (`precio_cop >= 0`), `RepositorioEventosPostgres` |
| 3. Impedir agregar, modificar o eliminar localidades después de publicar el evento | `Módulo Web Organizador` (bloqueo de UI), `AdaptadorWebOrganizador`, `RegistrarEvento` / `Evento` (`editar_borrador`, `agregar_localidad`, `actualizar_localidad` y eliminación bloqueadas en `publicado`), `PublicarEvento`, `RepositorioEventosPostgres` |
| 4. Permitir publicar un evento en borrador aunque su fecha y hora de inicio ya hayan pasado | `Módulo Web Organizador`, `AdaptadorWebOrganizador`, `PublicarEvento`, `Evento.publicar()` (no depende de `Reloj` ni valida fecha futura), `RepositorioEventosPostgres` |
| 5. Rechazar publicación de un evento en borrador sin localidades asociadas | `Módulo Web Organizador`, `AdaptadorWebOrganizador`, `PublicarEvento`, `Evento.publicar()` (`len(localidades) >= 1`), `RepositorioEventosPostgres` |
| 6. Rechazar publicación si alguna localidad tiene aforo igual a cero | `Evento.publicar()`, `Localidad.validar_invariantes()` (`aforo > 0`), `PublicarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (aforo > 0)`) |
| 7. Rechazar publicación si alguna localidad tiene aforo negativo | `Evento.publicar()`, `Localidad.validar_invariantes()` (`aforo > 0`), `PublicarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (aforo > 0)`) |
| 8. Rechazar publicación si alguna localidad tiene precio negativo en COP | `Evento.publicar()`, `Localidad.validar_invariantes()` (`precio_cop >= 0`), `PublicarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`CHECK (precio_cop >= 0)`) |
| 9. Rechazar publicación si alguna localidad tiene precio decimal en COP | `Evento.publicar()`, `Localidad.validar_invariantes()` (`precio_cop` sin decimales), `PublicarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`NUMERIC(12, 0)` y `CHECK`) |
| 10. Rechazar publicación si el evento o alguna localidad tiene campos obligatorios vacíos | `Evento.publicar()`, `Localidad.validar_invariantes()`, `PublicarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`NOT NULL` / `CHECK`) |
| 11. Rechazar publicación si el evento tiene nombres de localidad repetidos | `Evento.publicar()` (unicidad case-insensitive tras recorte de espacios), `PublicarEvento`, `AdaptadorWebOrganizador`, `RepositorioEventosPostgres` (`uq_localidades_evento_nombre_ci`) |
| 12. Rechazar publicación de un evento que ya se encuentra publicado | `Módulo Web Organizador`, `AdaptadorWebOrganizador`, `PublicarEvento`, `Evento.publicar()` (solo permite desde `borrador`), `RepositorioEventosPostgres` |
| 13. Rechazar publicación de un evento en estado cancelado | `Módulo Web Organizador`, `AdaptadorWebOrganizador`, `PublicarEvento`, `Evento.publicar()` (solo permite desde `borrador`), `RepositorioEventosPostgres` |
| 14. Rechazar publicación de un evento inexistente | `PublicarEvento`, `RepositorioEventos`, `RepositorioEventosPostgres`, `AdaptadorWebOrganizador`, `Cliente OpenAPI` |
| 15. Impedir publicar un evento perteneciente a otro organizador | `PublicarEvento` (valida `evento.organizador_id == organizador_id`), `RepositorioEventos`, `RepositorioEventosPostgres`, `AdaptadorWebOrganizador`, `Cliente OpenAPI` |

---

## Flujo

`CU-02` **no es un caso de uso primario** en `docs/drivers.md`, por lo que **no cuenta con diagrama de secuencia** en `docs/vistas/`.

Siguiendo la vista de desarrollo (`docs/diagramas/03-desarrollo.puml`), el flujo atraviesa los puertos desde el adaptador web hasta el dominio y la persistencia:

1. El **Organizador** selecciona en el `Módulo Web Organizador` (`src/frontend/src/modules/organizador/`) uno de sus eventos en estado `borrador` y ejecuta la acción de publicar en cartelera.
2. El `Cliente OpenAPI` envía la solicitud al endpoint correspondiente en `AdaptadorWebOrganizador` (`src/backend/src/adapters/in_/http/`), indicando el identificador del organizador seleccionado y el `evento_id`.
3. `AdaptadorWebOrganizador` valida la forma de la petición HTTP e invoca `PublicarEventoPort`.
4. `PublicarEvento` (`src/backend/src/core/application/`) consulta el `Organizador` y el `Evento` con sus localidades a través de `RepositorioEventos`, valida existencia y pertenencia (`evento.organizador_id == organizador_id`) y llama a `evento.publicar()` sin consultar el puerto `Reloj`.
5. `Evento.publicar()` (`src/backend/src/core/domain/`) comprueba estado `borrador`, campos obligatorios no vacíos, al menos una `Localidad`, `aforo > 0`, `precio_cop` entero `>= 0` y unicidad de nombres de localidad, cambiando el estado del evento a `publicado`.
6. `PublicarEvento` persiste el evento actualizado a través de `RepositorioEventos`; `RepositorioEventosPostgres` (`src/backend/src/adapters/out/persistence/`) ejecuta la actualización dentro de una transacción ACID local con `SELECT ... FOR UPDATE` sobre `eventos`.
7. `AdaptadorWebOrganizador` retorna el evento actualizado (o mapea cualquier excepción de dominio a respuesta HTTP controlada) y el `Módulo Web Organizador` refleja el nuevo estado `publicado` bloqueando ediciones posteriores sobre el evento y sus localidades.

---

## Datos

### Entidades y enumeraciones del dominio (`docs/diagramas/01-logica.puml`)

- `EstadoEvento` (`enum`): transición ejecutada por `CU-02`: `borrador` → `publicado` (rechaza transiciones desde `publicado` o `cancelado`).
- `Organizador`: `id: UUID`, `nombre: str`, `correo: str` (validación de existencia y propiedad sobre el evento).
- `Evento`: `id: UUID`, `organizador_id: UUID`, `nombre: str`, `fecha_hora_inicio: datetime` (UTC), `lugar: str`, `estado: EstadoEvento`, `localidades: list[Localidad]`.
- `Localidad`: `id: UUID`, `evento_id: UUID`, `nombre: str`, `aforo: int` (`> 0`), `precio_cop: Decimal` (entero en COP `>= 0`).

### Tablas del modelo relacional (`PostgreSQL`, `src/backend/db/migrations/001_esquema_inicial.sql`)

Reutiliza sin cambios estructurales las tablas definidas en `CU-01`:

- **`organizadores`** (`id`, `nombre`, `correo`).
- **`eventos`** (`id`, `organizador_id`, `nombre`, `fecha_hora_inicio`, `lugar`, `estado` con `CHECK (estado IN ('borrador', 'publicado', 'cancelado'))`).
- **`localidades`** (`id`, `evento_id`, `nombre`, `aforo` con `CHECK (aforo > 0)`, `precio_cop` con `NUMERIC(12, 0)` y `CHECK (precio_cop >= 0 AND precio_cop = TRUNC(precio_cop))`, e índice `uq_localidades_evento_nombre_ci`).

---

## Fuera de alcance

- Creación, edición o eliminación de borradores y sus localidades (`CU-01`).
- Consulta de cartelera pública y cálculo de cupos disponibles por localidad para compradores (`CU-03`).
- Cancelación de eventos publicados con anulación de reservas, reembolsos automáticos y notificaciones (`CU-10`).
- Creación de reservas temporales, descuentos SIA, procesamiento de pagos, confirmaciones tardías, emisión/entrega de boletas QR y control/cierre temporal mediante `Reloj` (`CU-04` a `CU-09`).
- Validación de fecha futura contra la hora actual al publicar (aclarado explícitamente en `spec.md`: `CU-02` no consulta `Reloj`).
- Suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante para implementar `CU-02`: la aclaración funcional sobre fecha pasada y no uso de `Reloj` quedó resuelta en `specs/002-publicar-evento/spec.md`, las decisiones de arquitectura hexagonal, persistencia relacional y stack tecnológico están cubiertas en `ADR-001`, `ADR-002` y `ADR-007`, y todos los componentes coinciden con `docs/diagramas/01-logica.puml` y `docs/diagramas/03-desarrollo.puml`.

*(Nota de actualización v1.0: ADRs aceptados el `01/12/2026`; el diagrama `docs/diagramas/secuencias/cu06-procesar-pago.puml` existe y `bootstrap.py` inyecta `EmitirYEntregarBoletas` (`CU-08`) en `ProcesarPago`; no se usó adaptador puente.)*
