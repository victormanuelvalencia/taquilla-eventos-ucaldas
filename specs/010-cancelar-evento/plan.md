# Plan: 010 cancelar-evento

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md` (`CU-10`, `ESC-06`), `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.md` a `04-fisica.md`, `docs/diagramas/03-desarrollo.puml`, `docs/diagramas/secuencias/cu10-cancelar-evento.puml` y `specs/007-confirmacion-tardia/plan.md`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Encapsula las transiciones de cancelación (`Evento.cancelar()`, `Reserva.anular()`), el puerto `CancelarEventoPort` y el caso de uso `CancelarEvento` dentro de `src/backend/src/core/`, manteniendo la orquestación multi-puerto libre de FastAPI, Pydantic, `psycopg` y SDKs externos. `AdaptadorWebOrganizador` (entrada HTTP) consume exclusivamente `CancelarEventoPort`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Ejecuta la cancelación y anulación masiva dentro de una transacción ACID (`READ COMMITTED`) en `GestorTransaccionesPostgres` bloqueando primero la fila del evento (`SELECT ... FROM eventos WHERE id = %s FOR UPDATE`) y luego sus reservas activas (`SELECT ... FROM reservas WHERE evento_id = %s AND estado IN ('vigente', 'confirmada') FOR UPDATE`), consolidando `eventos.estado = 'cancelado'` y `reservas.estado = 'anulada'` con `COMMIT` **antes** de invocar los bucles externos de reembolso y notificación. Reutiliza la tabla `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`, sin requerir nueva migración) para registrar fallos de reembolso o notificación.

- **ADR-003 (`Aceptado`) — Puerto `Reloj`:**
  Obtiene `ahora = reloj.ahora()` en UTC para registrar `actualizado_en` en cada pago pasado a `reembolsado` y `registrado_en` en la bitácora de compensaciones, sin llamadas a `datetime.now()` en `core/` ni `NOW()` en SQL.

- **ADR-004 (`Aceptado`) — Inyección por configuración de proveedores externos (`PasarelaPago` y `ServicioMensajeria`):**
  Resuelve para cada pago `aprobado` la misma implementación de `PasarelaPago` registrada en `pago.proveedor_pasarela` desde el registro inyectado en `bootstrap.py` (`simulada_a` | `simulada_b`), y envía todas las notificaciones por el adaptador activo de `ServicioMensajeria` (`MENSAJERIA_PROVEEDOR=consola|archivo`) con `0` cambios en `core/` (`EAC-02`, `RT-02`).

- **ADR-005 (`Aceptado`) — Máquina de estados de `Pago` y compensación automática:**
  Aplica la transición `aprobado -> reembolsado` (estado terminal) exclusivamente en `CU-10` tras confirmación de `PasarelaPago.solicitar_reembolso(...)`. No reembolsa pagos en estado `pendiente` (que quedan delegados a `CU-07` si se aprueban tardíamente) ni reservas gratuitas de `0 COP` (`boletas.pago_id = NULL`), aunque sí notifica a sus compradores. Ante falla técnica de reembolso o mensajería, **nunca revierte** la cancelación del evento ni la anulación de reservas y registra bitácora para reintento controlado (`DT-03`, `EAC-04`).

- **ADR-007 (`Aceptado`) — Stack tecnológico (FastAPI + `psycopg` v3 + Vue 3):**
  Extiende `AdaptadorWebOrganizador` con `POST /api/organizador/eventos/{evento_id}/cancelar` (`X-Organizador-Id`) y el `Módulo Web Organizador` (Vue 3 + TypeScript + Pinia) con acción de cancelación, confirmación explícita y visualización del resumen de anulaciones, reembolsos y avisos.

---

## Componentes

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura)

- **Dominio (`src/backend/src/core/domain/`):**
  - `Evento` (`src/backend/src/core/domain/evento.py`): en `Evento` solo falta `Evento.cancelar() -> None`; se implementa la transición `borrador | publicado -> cancelado`, lanzando `EventoYaCanceladoError` si ya está `cancelado`.
  - `Reserva` (`src/backend/src/core/domain/reserva.py`): reutiliza el método ya existente `anular() -> None` (`vigente | confirmada -> anulada`; `reserva.py` ya incluye igualmente `reactivar_y_confirmar()` y `marcar_vencida()` sin parámetro `ahora`).
  - `Excepciones` (`excepciones.py`): agrega `EventoYaCanceladoError` mapeable a `409 Conflict`.
- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `CancelarEventoPort` (`cancelar_evento_port.py`): define `CancelarEventoComando(organizador_id: UUID, evento_id: UUID)`, `ResultadoCancelacionEvento(evento: Evento, reservas_anuladas: int, reembolsos_exitosos: int, reembolsos_fallidos: int, notificaciones_enviadas: int, notificaciones_fallidas: int, advertencias: tuple[str, ...])` y `cancelar_evento(comando) -> ResultadoCancelacionEvento`.
- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  - `RepositorioReservas` (`repositorio_reservas.py`): extiende con `anular_reservas_activas_evento(evento_id: UUID)` retornando las reservas anuladas y sus compradores afectados.
  - `RepositorioPagos` (`repositorio_pagos.py`): extiende con `listar_pagos_aprobados_evento(evento_id: UUID) -> list[Pago]` y reutiliza `actualizar_pago(...)` y `registrar_falla_compensacion(...)` (`CU-07`).
  - Reutiliza `GestorTransacciones`, `RepositorioEventos`, `Reloj`, registro multi-pasarela de `PasarelaPago` y `ServicioMensajeria.notificar_cancelacion_evento(...)`.
- **Casos de uso (`src/backend/src/core/application/`):**
  - `CancelarEvento` (`cancelar_evento.py`): ejecuta la transacción ACID (bloqueo de `Evento`, validación de existencia `404`, titularidad `403` y estado no `cancelado` `409`, actualización a `cancelado`, anulación de reservas `vigente`/`confirmada`, consulta de pagos `aprobado` y compradores afectados, y `COMMIT`), seguida de:
    1. Bucle de reembolsos automáticos por cada `Pago` `aprobado` invocando su pasarela original (`proveedor_pasarela`), actualizando a `reembolsado` o registrando fallo en bitácora sin revertir cancelación.
    2. Bucle de notificaciones a cada `Comprador` afectado (deduplicado por documento con el detalle de sus reservas/reembolsos, incluyendo gratuitos `0 COP`) vía `ServicioMensajeria`, registrando advertencia ante fallo sin revertir compensaciones.

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Entrada HTTP (`src/backend/src/adapters/in_/http/`):**
  - `AdaptadorWebOrganizador` (`adaptador_web_organizador.py`, `esquemas_organizador.py`, `errores_http.py`): añade `POST /api/organizador/eventos/{evento_id}/cancelar` con cabecera `X-Organizador-Id`, respuestas `200 OK` (`EventoCanceladoRespuesta` con resumen de compensaciones), `404`, `403` y `409`.
- **Persistencia (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioEventosPostgres`, `RepositorioReservasPostgres` y `RepositorioPagosPostgres`: implementan bloqueo `FOR UPDATE` sobre `eventos` y reservas activas, anulación masiva atómica, lectura de pagos `aprobado` y compradores afectados, actualización `aprobado -> reembolsado` y registro en `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`).
- **Frontend (`src/frontend/src/`):**
  - `src/frontend/src/api/organizador.ts`: agrega `cancelarEvento(organizadorId, eventoId)` y `EventoCanceladoDto`.
  - `src/frontend/src/modules/organizador/` (`store.ts`, `EventoDetalleView.vue`, `OrganizadorEventosView.vue`): incorpora botón "Cancelar evento" (disponible en `borrador` y `publicado`, oculto/deshabilitado en `cancelado`), diálogo de confirmación explícita y panel de resumen de reservas anuladas, reembolsos y notificaciones.

### 3. Composición y datos demo

- **`src/backend/src/config/bootstrap.py`:** ensambla `CancelarEvento` inyectando el registro de pasarelas (`simulada_a`, `simulada_b`), `ServicioMensajeria` configurado y repositorios PostgreSQL, y lo inyecta en `crear_router_organizador(...)`.
- **`src/scripts/datos_demo.py`:** asegura eventos semilla `publicado` con mezcla de reservas `vigente`, `confirmada` pagada en `simulada_a`/`simulada_b`, `confirmada` gratuita (`0 COP`) y `vigente` con pago `pendiente` listos para validar `CU-10`.

---

## Flujo

Sigue exactamente [`docs/diagramas/secuencias/cu10-cancelar-evento.puml`](../../docs/diagramas/secuencias/cu10-cancelar-evento.puml) (`ESC-06`):
1. `Organizador` solicita cancelar en `Aplicación web` → `POST /api/organizador/eventos/{evento_id}/cancelar` (`X-Organizador-Id`).
2. Bloqueo `FOR UPDATE` del evento en `PostgreSQL` y guardas `break` (`404` inexistente, `403` titularidad, `409` ya `cancelado`).
3. Transacción ACID: `eventos.estado = 'cancelado'`, bloqueo y anulación de reservas `vigente`/`confirmada` a `anulada`, consulta de pagos `aprobado` y compradores afectados, y `COMMIT`.
4. Bucle de reembolsos automáticos por la misma `PasarelaPago` (`alt` éxito → `reembolsado` / falla → `bitacora_compensaciones` sin revertir cancelación).
5. Bucle de notificaciones a cada comprador afectado vía `ServicioMensajeria` (sin revertir cancelación ni reembolsos ante fallo) y retorno del resumen `200 OK` al `Organizador`.

---

## Datos

- **Dominio:** `Organizador`, `Evento`, `EstadoEvento`, `Reserva`, `EstadoReserva`, `Pago`, `EstadoPago`, `Comprador`, `Boleta`.
- **Tablas PostgreSQL:** `eventos`, `reservas`, `pagos`, `compradores`, `boletas` y `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`). No requiere nueva migración adicional.

---

## Fuera de alcance

- Reapertura o reactivación de un evento `cancelado` (`cancelado` es estado terminal en `01-logica.md`).
- Reembolsos parciales o cambio de fecha/reprogramación de eventos.
- Cola distribuida de reintentos automáticos en segundo plano (`DT-03`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica pendiente: `ADR-001` a `ADR-005`, `ADR-007` y `docs/diagramas/secuencias/cu10-cancelar-evento.puml` cubren completamente `CU-10`.
