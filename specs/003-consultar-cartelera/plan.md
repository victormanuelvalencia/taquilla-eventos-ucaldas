# Plan: 003 consultar-cartelera

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/diagramas/01-logica.puml`, `docs/diagramas/03-desarrollo.puml`, `specs/001-registrar-evento/plan.md`, `specs/002-publicar-evento/plan.md` y `specs/003-consultar-cartelera/spec.md`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica aislar la lógica de visibilidad en cartelera, cálculo de cupo disponible y proyección pública dentro de `src/backend/src/core/` (`Evento.esta_en_cartelera()`, `Localidad.calcular_cupo_disponible()`, `ConsultarCarteleraPort`, `ConsultarCartelera` y puertos de salida), sin importaciones hacia FastAPI, Pydantic, `psycopg` ni adaptadores externos. El adaptador HTTP del comprador (`AdaptadorWebComprador`), el adaptador condicional de reloj de demostración (`AdaptadorDemoReloj`) y los adaptadores de salida (`RepositorioEventosPostgres`, `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `RelojSistema`/`RelojControlable`) se conectan exclusivamente mediante puertos desde `src/backend/src/config/bootstrap.py`, bajo verificación de `import-linter`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Implica consultar eventos publicados, localidades, reservas vigentes y boletas emitidas en **PostgreSQL** mediante `psycopg` v3 y SQL explícito parametrizado. Aplica directamente la regla de cálculo de disponibilidad de `ADR-002`: el cupo disponible descuenta únicamente `boletas` emitidas y `reservas` con `estado = 'vigente' AND expira_en > ahora` (usando el instante provisto por `Reloj`), ignorando reservas vencidas (aun con pago `pendiente`) y anuladas. Como `CU-03` es de **solo lectura**, no utiliza `GestorTransacciones` ni bloqueos pesimistas (`pg_advisory_xact_lock`, `SELECT ... FOR UPDATE`), aunque introduce la migración SQL de `compradores`, `reservas`, `pagos` y `boletas` (incluyendo `boletas.pago_id` anulable para localidades gratuitas de `0 COP`) con las restricciones e índices definidos en `ADR-002`, `ADR-005` y `ADR-006` para habilitar la consulta real de disponibilidad y los datos de demostración.

- **ADR-003 (`Aceptado`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-03` es una operación sensible al tiempo: define e inyecta el puerto de salida `Reloj` (`ahora() -> datetime` en UTC) con sus dos implementaciones (`RelojSistema` y `RelojControlable`, seleccionadas mediante `RELOJ_MODO` en `bootstrap.py`). Permite evaluar de forma determinista y sin `datetime.now()` en el núcleo: (a) el cierre de visibilidad en cartelera cuando `ahora >= fecha_hora_inicio`, y (b) la expiración *lazy* de reservas cuando `expira_en <= ahora`. Mantiene el almacenamiento y comparación temporal en UTC (`TIMESTAMPTZ`), realizando únicamente en `AdaptadorWebComprador` y `Módulo Web Comprador` la conversión desde/hacia `America/Bogota` (incluyendo el rango horario del filtro por fecha). Cuando `RELOJ_MODO=controlable`, habilita `AdaptadorDemoReloj` (`/api/demo/reloj`) para verificar `EAC-03` en `< 2 minutos` sin esperas reales.

- **ADR-007 (`Aceptado`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`src/backend/src/core/`) en **Python 3.12+** con librería estándar (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `uuid`).
  - Los adaptadores HTTP de entrada en **FastAPI + Uvicorn** con DTOs **Pydantic** (`AdaptadorWebComprador` y `AdaptadorDemoReloj`), manteniendo la respuesta local `< 2 s` por operación (`EAC-06`).
  - Los adaptadores de persistencia con **`psycopg` (v3)** y SQL parametrizado, apoyados en índices de consulta sobre `eventos` y `reservas`.
  - El **Módulo Web Comprador** en **Vue 3 (Composition API) + TypeScript + Vite**, con `vue-router` y `Pinia`, consumiendo el contrato OpenAPI (`src/frontend/src/api/` y `src/frontend/src/modules/comprador/`), permitiendo consultar cartelera, filtrar y ver disponibilidad sin registro ni contraseña (`EAC-06`).
  - Verificación estática (`import-linter`, `ruff` prohibiendo `datetime.now()`/`time.time()` en `core/`, `mypy`, `vue-tsc`, `npm run build`), actualización de `src/scripts/datos_demo.py` y validación escenario por escenario en `validacion.md` (`RT-07`, `SUP-05`).

- **ADRs que no aplican directamente a `CU-03`:**
  - **ADR-004 (`PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`):** Conforme a `docs/diagramas/03-desarrollo.puml`, `CU-03` no consulta pasarelas de pago, servicio de mensajería ni SIA.
  - **ADR-005 (Máquina de estados de `Pago` y compensación):** `CU-03` no inicia ni procesa pagos; los intentos de pago `pendiente` o `rechazado` únicamente mantienen cupo apartado mientras la `Reserva` asociada siga `vigente` con `expira_en > ahora`.
  - **ADR-006 (Boletas y `CodigoQR`):** `CU-03` no genera boletas ni imágenes QR; únicamente contabiliza boletas emitidas para calcular el cupo disponible y refuerza el flujo sin cuentas ni contraseñas (`EAC-06`).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/diagramas/03-desarrollo.puml` y `docs/diagramas/01-logica.puml` (extiendo la base de `CU-01` y `CU-02`):

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`src/backend/src/core/domain/`):**
  - `Evento` (`src/backend/src/core/domain/evento.py`): implementa `esta_en_cartelera(ahora: datetime) -> bool` (`estado == EstadoEvento.publicado and ahora < self.fecha_hora_inicio`) y `esta_abierto_para_ventas(ahora: datetime) -> bool` definidas en `01-logica.puml`.
  - `Localidad` (`src/backend/src/core/domain/localidad.py`): implementa `calcular_cupo_disponible(reservados_vigentes: int, boletas_emitidas: int) -> int` (`max(0, self.aforo - reservados_vigentes - boletas_emitidas)`) y `tiene_cupo(cantidad: int, cupos_ocupados: int) -> bool` definidas en `01-logica.puml`.
  - `Excepciones` (`src/backend/src/core/domain/excepciones.py`): incorpora `EventoNoDisponibleEnCarteleraError` para rechazar de forma uniforme la consulta directa de eventos inexistentes, en `borrador`, `cancelado` o con `ahora >= fecha_hora_inicio`.

- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `ConsultarCarteleraPort` (`src/backend/src/core/ports/in_/consultar_cartelera_port.py`, `typing.Protocol`, `CU-03`): define los contratos de entrada y objetos de proyección pública (`EventoCartelera`, `LocalidadDisponibilidad` como `@dataclass` puros) con únicamente `id`, `nombre`, `fecha_hora_inicio`, `lugar` del evento y `id`, `nombre`, `precio_cop`, `cupo_disponible` de cada localidad (omitiendo intencionalmente `organizador_id` y `aforo` total):
    - `listar_cartelera(texto_busqueda: str | None = None, fecha_inicio_utc: datetime | None = None, fecha_fin_utc: datetime | None = None) -> list[EventoCartelera]`
    - `consultar_evento(evento_id: UUID) -> EventoCartelera`

- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  *(Exactamente los cuatro puertos indicados para `CU-03` en `docs/diagramas/03-desarrollo.puml`)*:
  - `RepositorioEventos` (`repositorio_eventos.py`): agrega `listar_eventos_en_cartelera(ahora: datetime, texto_busqueda: str | None = None, fecha_inicio_utc: datetime | None = None, fecha_fin_utc: datetime | None = None) -> list[Evento]` (eventos `publicado` con `fecha_hora_inicio > ahora`, ordenados cronológicamente de menor a mayor) y reutiliza `obtener_evento(evento_id: UUID) -> Evento | None`.
  - `RepositorioReservas` (`repositorio_reservas.py`, `typing.Protocol`): define `contar_cupos_vigentes_por_localidad(evento_ids: list[UUID], ahora: datetime) -> dict[UUID, int]` (suma `cantidad` de reservas con `estado = 'vigente'` y `expira_en > ahora`).
  - `RepositorioBoletas` (`repositorio_boletas.py`, `typing.Protocol`): define `contar_boletas_emitidas_por_localidad(evento_ids: list[UUID]) -> dict[UUID, int]` (cuenta boletas emitidas por localidad).
  - `Reloj` (`reloj.py`, `typing.Protocol`): define `ahora() -> datetime` (instante actual en UTC consciente de zona horaria).

- **Casos de uso (`src/backend/src/core/application/`):**
  - `ConsultarCartelera` (`src/backend/src/core/application/consultar_cartelera.py`): implementa `ConsultarCarteleraPort` orquestando `RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas` y `Reloj`:
    - En `listar_cartelera`: obtiene `ahora = reloj.ahora()`, consulta eventos publicados no iniciados ordenados cronológicamente (`fecha_hora_inicio` ascendente) y filtrados por texto/rango temporal, consulta en lote los cupos reservados vigentes (`expira_en > ahora`) y boletas emitidas, invoca `localidad.calcular_cupo_disponible(...)` (manteniendo visible cualquier evento publicado no iniciado incluso con `0` cupos en todas sus localidades) y proyecta solo los campos públicos permitidos.
    - En `consultar_evento`: obtiene `ahora = reloj.ahora()`, consulta el `Evento`, valida `evento is not None and evento.esta_en_cartelera(ahora)`; si no cumple (inexistente, `borrador`, `cancelado` o ya iniciado), lanza `EventoNoDisponibleEnCarteleraError` uniforme sin filtrar estado interno ni localidades. Si es válido, calcula el `cupo_disponible` de cada localidad y retorna `EventoCartelera`.

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Web (`src/backend/src/adapters/in_/http/` y `src/frontend/`):**
  - **Backend HTTP (`src/backend/src/adapters/in_/http/`):**
    - `AdaptadorWebComprador` (`adaptador_web_comprador.py`, `esquemas_comprador.py`, `errores_http.py`): router FastAPI público (sin autenticación ni datos personales del comprador) con `GET /api/comprador/cartelera` (parámetros opcionales `busqueda` y `fecha` en formato `YYYY-MM-DD`, convirtiendo la fecha calendario `America/Bogota` al rango `[inicio_utc, fin_utc)`) y `GET /api/comprador/cartelera/{evento_id}`. Formatea `fecha` y `hora_inicio` en `America/Bogota`, expone únicamente los campos autorizados en los esquemas Pydantic de respuesta (sin `organizador` ni `aforo`) y traduce `EventoNoDisponibleEnCarteleraError` a un HTTP `404` uniforme.
    - `AdaptadorDemoReloj` (`adaptador_demo_reloj.py`, `esquemas_demo_reloj.py`) + protocolo `ControlTiempoDemo` (`control_tiempo_demo.py`): montados únicamente cuando `RELOJ_MODO=controlable` (`ADR-003`, `03-desarrollo.puml`). Exponen `/api/demo/reloj` para consultar, fijar, avanzar minutos o restablecer la hora simulada en `validacion.md`.
  - **Frontend Web (`src/frontend/`):**
    - `Cliente OpenAPI` (`src/frontend/src/api/comprador.ts`, `src/frontend/src/api/demoReloj.ts`): clientes HTTP tipados para cartelera pública, detalle de evento y reloj demo opcional.
    - `Módulo Web Comprador` (`src/frontend/src/modules/comprador/`, con `vue-router` y `Pinia`):
      - `CarteleraView.vue`: vista pública sin contraseña con campo de búsqueda por texto, filtro por fecha, listado cronológico mostrando únicamente nombre, fecha, hora de inicio, lugar y localidades con precio en COP (incluyendo `0 COP`) y cupos disponibles (`0` indicado como agotado), además de estado vacío controlado.
      - `EventoPublicoDetalleView.vue`: vista de detalle de disponibilidad por localidad con el mismo conjunto acotado de campos y manejo uniforme del error `404` cuando un evento no está disponible en cartelera.
      - `DemoRelojBar.vue`: control visible solo si el backend habilita `/api/demo/reloj` (`RELOJ_MODO=controlable`), permitiendo adelantar minutos y recargar inmediatamente la cartelera para demostrar `EAC-03`.
- **Persistencia relacional (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioEventosPostgres` (`repositorio_eventos_postgres.py`): implementa `listar_eventos_en_cartelera` con `psycopg` v3 y SQL explícito parametrizado (`WHERE estado = 'publicado' AND fecha_hora_inicio > %s`, filtro `ILIKE` case-insensitive sobre `nombre`, filtro opcional por rango UTC de `fecha_hora_inicio` y `ORDER BY fecha_hora_inicio ASC, nombre ASC`).
  - `RepositorioReservasPostgres` (`repositorio_reservas_postgres.py`): implementa `RepositorioReservas` contando `COALESCE(SUM(cantidad), 0)` agrupado por `localidad_id` donde `estado = 'vigente' AND expira_en > %s` (parámetro `ahora` proveniente de `Reloj`, nunca `NOW()` de PostgreSQL).
  - `RepositorioBoletasPostgres` (`repositorio_boletas_postgres.py`): implementa `RepositorioBoletas` contando `COUNT(*)` de `boletas` agrupado por `localidad_id`.
- **Reloj (`src/backend/src/adapters/out/clock/`):**
  - `RelojSistema` (`reloj_sistema.py`): implementa `Reloj` retornando `datetime.now(timezone.utc)`.
  - `RelojControlable` (`reloj_controlable.py`): implementa `Reloj` y `ControlTiempoDemo` manteniendo la hora simulada UTC protegida con `threading.Lock` y métodos `fijar(fecha_hora)`, `avanzar_minutos(minutos)` y `restablecer()`.
- **Pasarela de pago / Mensajería / SIA:** No aplican en `CU-03`.

### 3. Composición / Configuración e Infraestructura de Soporte

- **`src/backend/src/config/bootstrap.py` (*Composition Root*):** lee `RELOJ_MODO` (`sistema` | `controlable`) e instancia `RelojSistema` o `RelojControlable`, instancia `RepositorioEventosPostgres`, `RepositorioReservasPostgres` y `RepositorioBoletasPostgres`, los inyecta en `ConsultarCartelera`, monta `AdaptadorWebComprador` y, solo si `RELOJ_MODO == "controlable"`, registra `AdaptadorDemoReloj`.
- **`src/backend/db/migrations/002_reservas_pagos_boletas.sql`:** define las tablas `compradores`, `reservas`, `pagos` y `boletas` junto con índices de consulta para cartelera y reservas vigentes, respetando las restricciones de `ADR-002`, `ADR-005` y `ADR-006`.
- **`src/scripts/datos_demo.py`:** amplía los datos semilla idempotentes para cubrir múltiples organizadores y fechas, localidades pagadas y gratuitas (`0 COP`), localidad agotada, evento totalmente agotado, eventos en `borrador`/`cancelado`/pasados y registros de `reservas` (`vigente`, `vigente` con pago `pendiente` y `rechazado`, vencida con pago `pendiente`, `anulada`, `vencida`) y `boletas` emitidas.
- **`.env.example` y `README.md`:** documentan `RELOJ_MODO=sistema|controlable` y el acceso web al módulo de comprador.

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/003-consultar-cartelera/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Consultar la cartelera pública con eventos publicados no iniciados de distintos organizadores en orden cronológico | `Módulo Web Comprador` (`CarteleraView`), `Cliente OpenAPI`, `AdaptadorWebComprador`, `ConsultarCarteleraPort`, `ConsultarCartelera`, `Evento.esta_en_cartelera()`, `Localidad.calcular_cupo_disponible()`, `Reloj`, `RepositorioEventosPostgres`, `RepositorioReservasPostgres`, `RepositorioBoletasPostgres` |
| 2. Ordenar la cartelera pública cronológicamente mostrando primero los eventos más próximos | `RepositorioEventosPostgres` (`ORDER BY fecha_hora_inicio ASC`), `ConsultarCartelera`, `AdaptadorWebComprador`, `CarteleraView` |
| 3. Filtrar la cartelera pública por texto de búsqueda sin distinguir mayúsculas ni minúsculas | `CarteleraView`, `Cliente OpenAPI`, `AdaptadorWebComprador`, `ConsultarCartelera`, `RepositorioEventosPostgres` (`ILIKE`) |
| 4. Filtrar la cartelera pública por fecha conservando el orden cronológico | `CarteleraView`, `AdaptadorWebComprador` (conversión de fecha `America/Bogota` a rango UTC), `ConsultarCartelera`, `RepositorioEventosPostgres` |
| 5. Filtrar la cartelera pública por búsqueda y fecha sin coincidencias | `CarteleraView`, `AdaptadorWebComprador`, `ConsultarCartelera`, `RepositorioEventosPostgres` |
| 6. Consultar el detalle y la disponibilidad actualizada de un evento publicado no iniciado | `EventoPublicoDetalleView`, `Cliente OpenAPI`, `AdaptadorWebComprador`, `ConsultarCarteleraPort`, `ConsultarCartelera`, `Evento.esta_en_cartelera()`, `Localidad.calcular_cupo_disponible()`, `RepositorioEventosPostgres`, `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `Reloj` |
| 7. Calcular cupo disponible descontando boletas emitidas y reservas vigentes incluso con pago pendiente o rechazado | `Localidad.calcular_cupo_disponible()`, `ConsultarCartelera`, `RepositorioReservasPostgres` (`estado = 'vigente' AND expira_en > ahora`), `RepositorioBoletasPostgres`, `Reloj` |
| 8. No descontar del cupo disponible las reservas cuyo plazo de 10 minutos expiró ni las reservas anuladas | `Localidad.calcular_cupo_disponible()`, `ConsultarCartelera`, `RepositorioReservasPostgres` (`estado = 'vigente' AND expira_en > ahora`), `Reloj` (`RelojSistema` / `RelojControlable`) |
| 9. Mostrar localidad agotada con cero cupos disponibles mientras otra localidad del evento conserva cupos | `Localidad.calcular_cupo_disponible()`, `ConsultarCartelera`, `AdaptadorWebComprador`, `CarteleraView`, `EventoPublicoDetalleView` |
| 10. Mostrar evento publicado no iniciado cuando todas sus localidades tienen cero cupos disponibles | `Evento.esta_en_cartelera()` (no filtra por cupo > 0), `Localidad.calcular_cupo_disponible()`, `ConsultarCartelera`, `RepositorioEventosPostgres`, `CarteleraView` |
| 11. Excluir de la cartelera pública los eventos en estado borrador | `Evento.esta_en_cartelera()`, `ConsultarCartelera`, `RepositorioEventosPostgres` (`estado = 'publicado'`) |
| 12. Excluir de la cartelera pública los eventos en estado cancelado | `Evento.esta_en_cartelera()`, `ConsultarCartelera`, `RepositorioEventosPostgres` (`estado = 'publicado'`) |
| 13. Ocultar evento publicado de la cartelera pública desde la hora exacta de inicio y después de iniciar | `Evento.esta_en_cartelera()` (`ahora < fecha_hora_inicio`), `Reloj`, `ConsultarCartelera`, `RepositorioEventosPostgres` (`fecha_hora_inicio > ahora`) |
| 14. Mostrar cartelera pública vacía cuando no hay eventos publicados no iniciados | `ConsultarCartelera`, `RepositorioEventosPostgres`, `AdaptadorWebComprador`, `CarteleraView` |
| 15. Rechazar la consulta directa de detalle de un evento inexistente con mensaje uniforme | `ConsultarCartelera`, `EventoNoDisponibleEnCarteleraError`, `AdaptadorWebComprador` (`404` uniforme), `EventoPublicoDetalleView` |
| 16. Impedir la consulta directa de disponibilidad de un evento en estado borrador con mensaje uniforme | `Evento.esta_en_cartelera()`, `ConsultarCartelera`, `EventoNoDisponibleEnCarteleraError`, `AdaptadorWebComprador` (`404` uniforme), `EventoPublicoDetalleView` |
| 17. Impedir la consulta directa de disponibilidad de un evento en estado cancelado con mensaje uniforme | `Evento.esta_en_cartelera()`, `ConsultarCartelera`, `EventoNoDisponibleEnCarteleraError`, `AdaptadorWebComprador` (`404` uniforme), `EventoPublicoDetalleView` |
| 18. Impedir la consulta directa de disponibilidad de un evento que ya alcanzó su hora de inicio con mensaje uniforme | `Evento.esta_en_cartelera()`, `Reloj`, `ConsultarCartelera`, `EventoNoDisponibleEnCarteleraError`, `AdaptadorWebComprador` (`404` uniforme), `EventoPublicoDetalleView` |
| 19. EAC-06 - Consultar la cartelera y la disponibilidad sin cuenta ni contraseña en menos de 2 segundos | `CarteleraView`, `EventoPublicoDetalleView`, `AdaptadorWebComprador` (rutas públicas sin autenticación), `ConsultarCartelera`, `RepositorioEventosPostgres`/`RepositorioReservasPostgres`/`RepositorioBoletasPostgres` (consultas agregadas con índices en BD) |
| 20. EAC-03 - Verificar de forma determinista el vencimiento de reservas y el ocultamiento por hora de inicio sin esperas reales | `Reloj`, `RelojControlable`, `ControlTiempoDemo`, `AdaptadorDemoReloj` (`/api/demo/reloj`), `DemoRelojBar`, `bootstrap.py` (`RELOJ_MODO=controlable`), `ConsultarCartelera`, `CarteleraView` |

---

## Flujo

`CU-03` **no es un caso de uso primario** en `docs/drivers.md`, por lo que **no tiene diagrama de secuencia** en `docs/vistas/`.

Siguiendo `docs/diagramas/03-desarrollo.puml`, el flujo atraviesa los puertos desde el módulo web de comprador hasta la persistencia y el puerto `Reloj`:

1. El **Comprador** accede directamente al `Módulo Web Comprador` (`src/frontend/src/modules/comprador/`) sin iniciar sesión ni ingresar datos personales, consulta la cartelera pública (opcionalmente con texto de búsqueda y fecha) o selecciona un evento para ver su detalle.
2. El `Cliente OpenAPI` envía la petición HTTP a `AdaptadorWebComprador` (`src/backend/src/adapters/in_/http/`). Si llega un filtro de fecha calendario (`America/Bogota`), el adaptador lo traduce al intervalo UTC `[inicio_utc, fin_utc)` e invoca `ConsultarCarteleraPort`.
3. `ConsultarCartelera` (`src/backend/src/core/application/`) consulta la hora actual UTC a través del puerto `Reloj` (`reloj.ahora()`):
   - En listado de cartelera: solicita a `RepositorioEventos` los eventos en estado `publicado` con `fecha_hora_inicio > ahora` que cumplan los filtros en orden cronológico ascendente, obtiene en lote los cupos en reservas vigentes (`expira_en > ahora`) vía `RepositorioReservas` y las boletas emitidas vía `RepositorioBoletas`, y calcula con `Localidad.calcular_cupo_disponible(...)` los cupos disponibles por localidad.
   - En consulta de detalle por `evento_id`: obtiene el `Evento` vía `RepositorioEventos` y verifica `evento is not None and evento.esta_en_cartelera(ahora)`. Si no es visible (inexistente, `borrador`, `cancelado` o ya iniciado), lanza `EventoNoDisponibleEnCarteleraError`; si es visible, calcula la disponibilidad de cada localidad.
4. `ConsultarCartelera` devuelve únicamente los datos públicos autorizados (`EventoCartelera`: nombre, fecha/hora, lugar y localidades con nombre, precio en COP y cupo disponible).
5. `AdaptadorWebComprador` formatea la fecha y hora de inicio en `America/Bogota` (o traduce `EventoNoDisponibleEnCarteleraError` a un `404` con mensaje uniforme) y responde JSON al `Módulo Web Comprador`.
6. Para validación temporal (`EAC-03` cuando `RELOJ_MODO=controlable`), `DemoRelojBar` invoca `AdaptadorDemoReloj` (`/api/demo/reloj`) → `ControlTiempoDemo` (`RelojControlable`) para fijar o avanzar minutos en UTC y vuelve a ejecutar la consulta de cartelera con resultado inmediato.

---

## Datos

### Entidades y estructuras del dominio (`docs/diagramas/01-logica.puml`)

- `EstadoEvento` (`enum`): `borrador`, `publicado`, `cancelado` (solo `publicado` es elegible para cartelera).
- `Evento`: `id`, `organizador_id` (no expuesto en salida pública), `nombre`, `fecha_hora_inicio` (`datetime` UTC), `lugar`, `estado`, `localidades`. Métodos `esta_en_cartelera(ahora)` y `esta_abierto_para_ventas(ahora)`.
- `Localidad`: `id`, `evento_id`, `nombre`, `aforo` (usado solo internamente para calcular disponibilidad, no expuesto al comprador), `precio_cop` (`Decimal` entero `>= 0` en COP). Método `calcular_cupo_disponible(reservados_vigentes, boletas_emitidas)`.
- Proyecciones públicas en `ports/in_/consultar_cartelera_port.py`: `EventoCartelera` (`id`, `nombre`, `fecha_hora_inicio`, `lugar`, `localidades`) y `LocalidadDisponibilidad` (`id`, `nombre`, `precio_cop`, `cupo_disponible`).

### Tablas del modelo relacional (`PostgreSQL`, `src/backend/db/migrations/`)

Reutiliza `organizadores`, `eventos` y `localidades` de `001_esquema_inicial.sql` y añade `002_reservas_pagos_boletas.sql` (alineada con `01-logica.puml`, `ADR-002`, `ADR-005` y `ADR-006`) para consultar reservas vigentes/boletas emitidas y habilitar los datos semilla de `CU-03`:

- **`compradores`**: `documento VARCHAR(40) PRIMARY KEY`, `correo VARCHAR(255) NOT NULL`, `celular VARCHAR(30) NOT NULL`.
- **`reservas`**: `id UUID PRIMARY KEY`, `evento_id UUID NOT NULL REFERENCES eventos(id)`, `localidad_id UUID NOT NULL REFERENCES localidades(id)`, `comprador_documento VARCHAR(40) NOT NULL REFERENCES compradores(documento)`, `cantidad INTEGER NOT NULL CHECK (cantidad BETWEEN 1 AND 4)`, `monto_total_cop NUMERIC(12, 0) NOT NULL CHECK (monto_total_cop >= 0)`, `aplico_descuento_sia BOOLEAN NOT NULL DEFAULT FALSE`, `porcentaje_descuento_sia NUMERIC(5, 2) NOT NULL DEFAULT 0`, `estado VARCHAR(20) NOT NULL CHECK (estado IN ('vigente', 'confirmada', 'vencida', 'anulada'))`, `creada_en TIMESTAMPTZ NOT NULL`, `expira_en TIMESTAMPTZ NOT NULL`.
- **`pagos`**: `id UUID PRIMARY KEY`, `reserva_id UUID NOT NULL REFERENCES reservas(id)`, `proveedor_pasarela VARCHAR(50) NOT NULL`, `referencia_externa VARCHAR(120) NOT NULL`, `monto_cop NUMERIC(12, 0) NOT NULL CHECK (monto_cop >= 0)`, `estado VARCHAR(20) NOT NULL CHECK (estado IN ('pendiente', 'rechazado', 'aprobado', 'reembolsado'))`, `creado_en TIMESTAMPTZ NOT NULL`, `actualizado_en TIMESTAMPTZ NOT NULL`, más índice único parcial `uq_pago_pendiente_reserva ON pagos (reserva_id) WHERE estado = 'pendiente'` (`ADR-002`).
- **`boletas`**: `id UUID PRIMARY KEY`, `codigo VARCHAR(64) NOT NULL UNIQUE`, `evento_id UUID NOT NULL REFERENCES eventos(id)`, `localidad_id UUID NOT NULL REFERENCES localidades(id)`, `reserva_id UUID NOT NULL REFERENCES reservas(id)`, `pago_id UUID REFERENCES pagos(id)` *(anulable para localidades gratuitas de `0 COP`, alineado con `ADR-002` y `01-logica.puml`)*, `comprador_documento VARCHAR(40) NOT NULL REFERENCES compradores(documento)`, `precio_pagado_cop NUMERIC(12, 0) NOT NULL CHECK (precio_pagado_cop >= 0)`, `tiene_descuento_sia BOOLEAN NOT NULL DEFAULT FALSE`, `qr_contenido TEXT NOT NULL`, `qr_imagen_base64 TEXT NOT NULL`, `qr_formato VARCHAR(16) NOT NULL`, `emitida_en TIMESTAMPTZ NOT NULL`.
- **Índices de consulta (`EAC-06`):** `idx_eventos_cartelera ON eventos (estado, fecha_hora_inicio)` e `idx_reservas_vigentes_evento_loc ON reservas (evento_id, localidad_id, expira_en) WHERE estado = 'vigente'`.

---

## Fuera de alcance

- Creación de reservas temporales, validación de tope de 4 boletas, descuentos institucionales vía SIA, procesamiento/reintento de pagos, confirmaciones tardías y emisión/entrega de boletas con `CodigoQR` (`CU-04` a `CU-08`).
- Proceso periódico de expiración y cierre de ventas en segundo plano (`CU-09` / `PlanificadorExpiracion`), sin perjuicio de que `CU-03` aplique expiración *lazy* en lectura mediante `expira_en > ahora`.
- Cancelación de eventos (`CU-10`) y gestión de borradores o publicación (`CU-01`, `CU-02`).
- Exposición de datos del organizador o del aforo total de las localidades en cartelera y detalle público.
- Cuentas con contraseña, filtros adicionales distintos a texto y fecha, diseño visual avanzado o suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR para implementar `CU-03`: arquitectura hexagonal, consultas relacionales y esquema de reservas/boletas en PostgreSQL, modelado temporal con puerto `Reloj` (`RelojSistema` / `RelojControlable`) y stack FastAPI + `psycopg` v3 + Vue 3 están cubiertos en `ADR-001`, `ADR-002`, `ADR-003` y `ADR-007`, y todos los componentes corresponden a `docs/diagramas/01-logica.puml` y `docs/diagramas/03-desarrollo.puml`.

*(Nota de actualización v1.0: ADRs aceptados el `01/12/2026`; el diagrama `docs/diagramas/secuencias/cu06-procesar-pago.puml` existe y `bootstrap.py` inyecta `EmitirYEntregarBoletas` (`CU-08`) en `ProcesarPago`; no se usó adaptador puente.)*
