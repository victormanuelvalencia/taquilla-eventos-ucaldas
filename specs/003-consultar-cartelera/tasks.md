# Tareas: 003 consultar-cartelera

> **Referencia:** Descomposición de [`specs/003-consultar-cartelera/spec.md`](spec.md) y [`specs/003-consultar-cartelera/plan.md`](plan.md) para el issue padre **`#20` (`[CU-03] Consultar cartelera pública y disponibilidad`)** en la **Iteración 1** (`4.00 h` totales en **7 tareas atómicas `<= 4.00 h`**, máximo `0.75 h`). Se construye sobre la base modular establecida en `001-registrar-evento` (`CU-01`), ordenada de adentro hacia afuera.

- [X] CU-03-T01 Implementar reglas de cartelera y cálculo de cupo disponible en el dominio
      Issue padre: #20 | Sub-issue: #79 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@JuaanJoH` | PR: #90 (`3de4d95`)
      Archivos: `src/backend/src/core/domain/excepciones.py`, `src/backend/src/core/domain/evento.py`, `src/backend/src/core/domain/localidad.py`
      Escenarios: 1, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 20
      Depende de: ninguna *(requiere base de dominio de `CU-01-T01`)*
      Alcance y calidad: Implementa en Python 3.12+ stdlib pura (0 dependencias externas ni llamadas a reloj del sistema) los métodos `Evento.esta_en_cartelera(ahora)` (`estado == publicado` y `ahora < fecha_hora_inicio`), `Evento.esta_abierto_para_ventas(ahora)` y `Localidad.calcular_cupo_disponible(reservados_vigentes, boletas_emitidas)` / `tiene_cupo(...)` conforme a `docs/diagramas/01-logica.puml`. En manejo de errores y seguridad de información, define la excepción pura `EventoNoDisponibleEnCarteleraError` con semántica uniforme y garantiza que el cálculo nunca devuelva valores negativos ni excluya eventos publicados por estar agotados.

- [X] CU-03-T02 Definir puertos de cartelera/reloj e implementar caso de uso `ConsultarCartelera`
      Issue padre: #20 | Sub-issue: #80 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@JuaanJoH` | PR: #92 (`1d439ff`)
      Archivos: `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/consultar_cartelera_port.py`, `src/backend/src/core/ports/out/__init__.py`, `src/backend/src/core/ports/out/repositorio_eventos.py`, `src/backend/src/core/ports/out/repositorio_reservas.py`, `src/backend/src/core/ports/out/repositorio_boletas.py`, `src/backend/src/core/ports/out/reloj.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/consultar_cartelera.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-03-T01
      Alcance y calidad: Define `ConsultarCarteleraPort` (con proyecciones públicas `EventoCartelera` y `LocalidadDisponibilidad` que omiten `organizador_id` y `aforo` total), define los puertos de salida `Reloj` (`ahora() -> datetime` UTC), `RepositorioReservas` y `RepositorioBoletas`, y extiende `RepositorioEventos`. Implementa `ConsultarCartelera` orquestando los cuatro puertos (`docs/diagramas/03-desarrollo.puml`) sin usar `datetime.now()`/`time.time()`: ordena cronológicamente (`fecha_hora_inicio ASC`), aplica filtros por texto y rango UTC, evalúa expiración *lazy* frente a `reloj.ahora()`, mantiene visibles eventos publicados con `0` cupos y lanza `EventoNoDisponibleEnCarteleraError` de forma uniforme si el evento no existe, está en `borrador`, `cancelado` o ya inició.

- [X] CU-03-T03 Crear migración de reservas/pagos/boletas e implementar repositorios PostgreSQL de lectura
      Issue padre: #20 | Sub-issue: #81 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@JuaanJoH` | PR: #102 (`7a8f107`, `688d29f`)
      Archivos: `src/backend/db/migrations/002_reservas_pagos_boletas.sql`, `src/backend/src/adapters/out/persistence/repositorio_eventos_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19
      Depende de: CU-03-T02
      Alcance y calidad: Agrega `002_reservas_pagos_boletas.sql` (`compradores`, `reservas`, `pagos` con índice único parcial `uq_pago_pendiente_reserva` y `boletas` con `UNIQUE (codigo)` y `pago_id` anulable para localidades gratuitas de `0 COP` conforme a `ADR-002`, `ADR-005` y `ADR-006`, más índices para cartelera y reservas vigentes). Implementa en `RepositorioEventosPostgres` la consulta cronológica filtrada (`estado = 'publicado' AND fecha_hora_inicio > %s`, `ILIKE` y rango UTC) y crea `RepositorioReservasPostgres` (`estado = 'vigente' AND expira_en > %s`) y `RepositorioBoletasPostgres` con `psycopg` v3 y SQL parametrizado (prevención de inyección SQL, sin usar `NOW()` de PostgreSQL y asegurando consultas agregadas rápidas para responder en `< 2 s` según `EAC-06`).

- [X] CU-03-T04 Implementar adaptadores de tiempo (`RelojSistema`, `RelojControlable`) y `AdaptadorDemoReloj`
      Issue padre: #20 | Sub-issue: #82 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@JuaanJoH` | PR: #103 (`db2c317`)
      Archivos: `src/backend/src/adapters/out/clock/__init__.py`, `src/backend/src/adapters/out/clock/reloj_sistema.py`, `src/backend/src/adapters/out/clock/reloj_controlable.py`, `src/backend/src/adapters/in_/http/control_tiempo_demo.py`, `src/backend/src/adapters/in_/http/esquemas_demo_reloj.py`, `src/backend/src/adapters/in_/http/adaptador_demo_reloj.py`
      Escenarios: 8, 13, 18, 20
      Depende de: CU-03-T02
      Alcance y calidad: Implementa `RelojSistema` (UTC real) y `RelojControlable` (con `threading.Lock` para seguridad ante lecturas y ajustes concurrentes en UTC y operaciones `fijar`, `avanzar_minutos` y `restablecer` conforme a `ADR-003`). Define el protocolo local `ControlTiempoDemo` y el router FastAPI `AdaptadorDemoReloj` (`/api/demo/reloj`, montado únicamente en modo `controlable`), validando entradas con Pydantic para permitir demostrar vencimientos de 10 minutos y cierre a la hora de inicio en `< 2 min` sin esperas físicas (`EAC-03`).

- [X] CU-03-T05 Implementar `AdaptadorWebComprador`, composición en `bootstrap.py` y datos demo de cartelera
      Issue padre: #20 | Sub-issue: #83 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@JuaanJoH` | PR: #108 (`6b724a8`)
      Archivos: `src/backend/src/adapters/in_/http/esquemas_comprador.py`, `src/backend/src/adapters/in_/http/errores_http.py`, `src/backend/src/adapters/in_/http/adaptador_web_comprador.py`, `src/backend/src/config/bootstrap.py`, `src/scripts/datos_demo.py`, `.env.example`, `README.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-03-T03, CU-03-T04
      Alcance y calidad: Expone los endpoints públicos `GET /api/comprador/cartelera` (filtros opcionales `busqueda` y `fecha`) y `GET /api/comprador/cartelera/{evento_id}` en `AdaptadorWebComprador` sin requerir autenticación ni datos personales. Convierte fechas/horas entre `America/Bogota` y UTC (`ADR-003`), garantiza en los DTOs Pydantic que no se filtren `organizador` ni `aforo` total, y mapea `EventoNoDisponibleEnCarteleraError` a un `404` uniforme. Configura `RELOJ_MODO` (`sistema` | `controlable`) en `.env.example`, `README.md` y `bootstrap.py` (inyectando el reloj correspondiente y montando `AdaptadorDemoReloj` solo en modo `controlable`), y amplía `src/scripts/datos_demo.py` con eventos de múltiples organizadores/fechas, localidades gratuitas/agotadas, evento agotado, borradores/cancelados/pasados y reservas/pagos/boletas para cubrir todos los escenarios.

- [X] CU-03-T06 Implementar `Módulo Web Comprador` (cartelera, filtros, detalle y panel reloj demo)
      Issue padre: #20 | Sub-issue: #84 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@JuaanJoH` | PR: #109 (`c4cc5a8`)
      Archivos: `src/frontend/src/api/comprador.ts`, `src/frontend/src/api/demoReloj.ts`, `src/frontend/src/router/index.ts`, `src/frontend/src/App.vue`, `src/frontend/src/modules/comprador/store.ts`, `src/frontend/src/modules/comprador/components/DemoRelojBar.vue`, `src/frontend/src/modules/comprador/views/CarteleraView.vue`, `src/frontend/src/modules/comprador/views/EventoPublicoDetalleView.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-03-T05
      Alcance y calidad: Implementa los clientes OpenAPI (`comprador.ts`, `demoReloj.ts`), el store `Pinia` y las vistas públicas del comprador accesibles sin cuenta ni contraseña (`EAC-06`): `CarteleraView.vue` con orden cronológico, búsqueda por texto, filtro por fecha, estado vacío limpio y visualización estricta de `nombre`, `fecha`, `hora de inicio`, `lugar` y localidades con `precio en COP` y `cupo disponible` (marcando `0` como agotado sin mostrar organizador ni `aforo` total); `EventoPublicoDetalleView.vue` con manejo uniforme de error cuando el evento no está disponible; y `DemoRelojBar.vue` (visible solo si el backend expone `/api/demo/reloj`) para avanzar minutos y refrescar la cartelera en tiempo real durante la demo.

- [X] CU-03-T07 Ejecutar validación funcional y arquitectónica de `CU-03`
      Issue padre: #20 | Sub-issue: #85 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@JuaanJoH` | PR: #110 (`e516e4f`)
      Archivos: `specs/003-consultar-cartelera/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-03-T06
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 20 de `spec.md`) en el `Módulo Web Comprador` y API OpenAPI con `src/scripts/datos_demo.py` y `RELOJ_MODO=controlable`, mide tiempos de respuesta local `< 2 s` (`EAC-06`) y validación temporal en `< 2 min` con `0` esperas físicas (`EAC-03`), comprueba no exposición de organizador, `aforo` total ni motivo interno en `404` uniforme, verifica regla de dependencia y calidad estática (`lint-imports`, `ruff` prohibiendo `datetime.now`/`time.time` en `core/`, `mypy`, `vue-tsc`, `npm run build`), valida Clean Code, SOLID y ADRs aplicados, y registra las evidencias en `validacion.md`.
