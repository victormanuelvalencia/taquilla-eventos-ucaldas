# Plan: 009 liberar-reservas-cerrar-ventas

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md` (`CU-09`, `ESC-05`), `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.md` a `04-fisica.md`, `docs/diagramas/03-desarrollo.puml` y `docs/diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Define `LiberarReservasYCerrarVentasPort` y `LiberarReservasYCerrarVentas` dentro de `src/backend/src/core/`, invocados desde dos adaptadores de entrada simétricos según `RELOJ_MODO`: `PlanificadorExpiracion` (`src/backend/src/adapters/in_/scheduler/`) en modo `sistema`, y el callback `al_cambiar_tiempo` de `AdaptadorDemoReloj` (`src/backend/src/adapters/in_/http/`) en modo `controlable`, sin que `core/` conozca FastAPI, hilos ni tareas periódicas.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y concurrencia:**
  Ejecuta la transición masiva de reservas vencidas dentro de `GestorTransaccionesPostgres` (`READ COMMITTED`, `psycopg` v3) usando `SELECT id FROM reservas WHERE estado = 'vigente' AND expira_en <= %s FOR UPDATE SKIP LOCKED` seguido de `UPDATE reservas SET estado = 'vencida' WHERE id = ANY(%s) AND estado = 'vigente'`. El uso de `SKIP LOCKED` evita bloquear reservas que estén en medio de un pago concurrente (`CU-06`) y mantiene los registros de `pagos` en estado `pendiente` intactos para `CU-07`. No requiere nuevas migraciones SQL (aprovecha `idx_reservas_vigentes_evento_loc` de `002_reservas_pagos_boletas.sql`).

- **ADR-003 (`Aceptado`) — Puerto `Reloj` (`RelojSistema` y `RelojControlable`):**
  Toda comparación temporal consume `ahora = reloj.ahora()` en UTC consciente de zona horaria (prohibido `datetime.now()`/`time.time()` en `core/` vía `ruff TID251` y prohibido `NOW()` en SQL). Reutiliza `RelojSistema`, `RelojControlable`, `ControlTiempoDemo`, `AdaptadorDemoReloj` (`/api/demo/reloj`) y `DemoRelojBar.vue` ya implementados en `main` (`CU-03`), conectando por primera vez `al_cambiar_tiempo` con `LiberarReservasYCerrarVentasPort` en `bootstrap.py` y agregando `PlanificadorExpiracion` para modo `sistema` (`EAC-03`, `RT-05`).

- **ADR-005 (`Aceptado`) — Vigencia con pago pendiente y liberación del beneficio SIA:**
  Confirma que el plazo de `10` minutos corre incluso si la reserva posee un `Pago` en estado `pendiente`: la reserva pasa a `vencida` liberando cupo, tope acumulado de `4` boletas y derecho al descuento SIA, mientras el `Pago` permanece `pendiente` para `CU-07`.

- **ADR-007 (`Aceptado`) — Stack tecnológico (FastAPI + `psycopg` v3 + Vue 3):**
  Integra el ciclo de vida de `PlanificadorExpiracion` mediante `lifespan` de FastAPI en `bootstrap.py` (intervalo configurable por `.env`, ej. `EXPIRACION_INTERVALO_SEGUNDOS`, solo en modo `sistema`), mantiene el refresco inmediato de cartelera/reservas en `DemoRelojBar.vue` (Vue 3 + Pinia) y verifica calidad estática (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`).

---

## Componentes

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura)

- **Dominio (`src/backend/src/core/domain/`):**
  - `Reserva` (`src/backend/src/core/domain/reserva.py`): `marcar_vencida()` ya existe actualmente sin parámetro `ahora` (validando solo `estado == EstadoReserva.vigente`); se actualiza su firma a `marcar_vencida(ahora: datetime) -> None` si se va a validar `expira_en <= ahora` (en UTC) al transicionar a `EstadoReserva.vencida`.
  - `Evento` (`src/backend/src/core/domain/evento.py`): verifica y consolida el método ya existente `esta_abierto_para_ventas(ahora: datetime) -> bool` (`estado == publicado and ahora < fecha_hora_inicio`).
- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `LiberarReservasYCerrarVentasPort` (`liberar_reservas_cerrar_ventas_port.py`): define `ResultadoExpiracionReservas(reservas_vencidas: int, ejecutado_en: datetime)` y `ejecutar() -> ResultadoExpiracionReservas`.
- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  - `RepositorioReservas` (`repositorio_reservas.py`): extiende con `expirar_reservas_vencidas(ahora: datetime) -> int`.
  - Reutiliza `GestorTransacciones` y `Reloj`.
- **Casos de uso (`src/backend/src/core/application/`):**
  - `LiberarReservasYCerrarVentas` (`liberar_reservas_cerrar_ventas.py`): consulta `ahora = reloj.ahora()` (UTC) y, dentro de `GestorTransacciones.ejecutar_en_transaccion(...)`, invoca `repositorio_reservas.expirar_reservas_vencidas(ahora)` retornando el conteo de reservas vencidas y el instante evaluado.

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Persistencia (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioReservasPostgres`: implementa `expirar_reservas_vencidas(ahora: datetime) -> int` con `SELECT id FROM reservas WHERE estado = 'vigente' AND expira_en <= %s FOR UPDATE SKIP LOCKED` y `UPDATE reservas SET estado = 'vencida' WHERE id = ANY(%s) AND estado = 'vigente'` sin tocar `pagos` (`ADR-002`, `ADR-005`).
- **Planificador periódico (`src/backend/src/adapters/in_/scheduler/`):**
  - `PlanificadorExpiracion` (`planificador_expiracion.py`): ejecuta periódicamente en segundo plano (hilo daemon o tarea `asyncio` en el `lifespan` de FastAPI, sin librerías externas adicionales) `LiberarReservasYCerrarVentasPort.ejecutar()` únicamente cuando `RELOJ_MODO=sistema`, manejando apagado limpio (`detener()`) y registrando excepciones sin derribar el servidor.
- **Entrada HTTP Demo (`src/backend/src/adapters/in_/http/`):**
  - Reutiliza `AdaptadorDemoReloj` (`/api/demo/reloj`, en `src/backend/src/adapters/in_/http/adaptador_demo_reloj.py`), cuyo callback `al_cambiar_tiempo` tiene firma `Callable[[], object] | None` sin parámetros, inyectando directamente `al_cambiar_tiempo=liberar_reservas.ejecutar` desde `src/backend/src/config/bootstrap.py` cuando `RELOJ_MODO=controlable`.
- **Frontend (`src/frontend/src/`):**
  - Verifica y completa el refresco coordinado desde `DemoRelojBar.vue` sobre `useCompradorStore` para actualizar de inmediato cartelera, detalle de evento (cupos liberados o cierre por `fecha_hora_inicio`) y estado de reserva/pago al avanzar o fijar la hora simulada (`EAC-03`).

### 3. Composición, configuración y datos demo

- **`src/backend/src/config/bootstrap.py` y `.env.example`:** añade `EXPIRACION_INTERVALO_SEGUNDOS` (defecto `30` s en modo `sistema`), ensambla `LiberarReservasYCerrarVentas`, conecta `PlanificadorExpiracion` al `lifespan` de FastAPI si `RELOJ_MODO=sistema` y conecta `al_cambiar_tiempo=liberar_reservas.ejecutar` en `crear_router_demo_reloj(...)` si `RELOJ_MODO=controlable`.
- **`src/scripts/datos_demo.py`:** asegura datos semilla explícitos para `EAC-03` (reserva vigente próxima a vencer sin pago, reserva vigente próxima a vencer con pago `pendiente` y evento próximo a iniciar en `Gala Folclórica UCaldas`).

---

## Flujo

Sigue exactamente [`docs/diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml`](../../docs/diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) (`ESC-05`):
1. Disparo por `AdaptadorDemoReloj` (`POST /api/demo/reloj/avanzar` o `PUT /api/demo/reloj`) en `RELOJ_MODO=controlable`, o por ciclo periódico de `PlanificadorExpiracion` en `RELOJ_MODO=sistema`.
2. `LiberarReservasYCerrarVentas` obtiene `ahora_UTC = reloj.ahora()` y ejecuta en transacción `READ COMMITTED` la selección con `FOR UPDATE SKIP LOCKED` y actualización a `estado = 'vencida'`, manteniendo los pagos `pendiente` intactos y liberando cupos y beneficio SIA.
3. En paralelo, todas las lecturas y escrituras (`CU-03`, `CU-04`, `CU-05`, `CU-06`, `CU-07`) evalúan expiración *lazy* (`expira_en > ahora_UTC`) y cierre automático de ventas (`ahora_UTC < evento.fecha_hora_inicio`), reflejando cupos liberados y ocultando/bloqueando eventos iniciados inmediatamente.

---

## Datos

- **Dominio:** `Evento`, `Localidad`, `Reserva`, `EstadoReserva`, `Pago`, `Reloj`.
- **Tablas PostgreSQL:** `reservas` (`idx_reservas_vigentes_evento_loc`), `eventos` (`idx_eventos_cartelera`), `pagos` (sin modificación en `CU-09`). No requiere nuevas migraciones.

---

## Fuera de alcance

- Procesamiento de confirmaciones tardías aprobadas sobre pagos `pendiente` de reservas vencidas (`CU-07`).
- Cancelación manual de eventos con reembolso masivo (`CU-10`).
- Uso de schedulers externos distribuidos (Celery/Redis/cron externo), innecesarios en el MVP (`DT-03`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica pendiente: `ADR-002`, `ADR-003`, `ADR-005`, `ADR-007` y `docs/diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml` definen completamente `CU-09`.
