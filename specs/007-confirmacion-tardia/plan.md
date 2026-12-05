# Plan: 007 confirmacion-tardia

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md` (`CU-07`, `ESC-03`), `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.md` a `04-fisica.md`, `docs/diagramas/03-desarrollo.puml`, `docs/diagramas/secuencias/cu07-confirmacion-tardia.puml` y `specs/006-procesar-pago/plan.md`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Mantiene toda la lógica de revalidación atómica, idempotencia y compensación dentro de `src/backend/src/core/` (`domain/`, `ports/in_/`, `ports/out/`, `application/`), sin dependencias hacia FastAPI, Pydantic, `psycopg` ni proveedores externos. `ProcesarConfirmacionTardia` colabora con `CU-08` exclusivamente a través del puerto de entrada `EmitirYEntregarBoletasPort` (respetando el DAG sin ciclos de `03-desarrollo.puml`) y se conecta a `ReceptorConfirmacionPago`, persistencia, pasarelas y mensajería en `src/backend/src/config/bootstrap.py`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Ejecuta la revalidación atómica dentro de `GestorTransaccionesPostgres` (`READ COMMITTED`, `psycopg` v3) respetando estrictamente el **orden determinista anti-*deadlock*** de `cu07-confirmacion-tardia.puml`:
  1. `pg_advisory_xact_lock` sobre `(evento_id, comprador_documento)` para serializar contra `CU-04` y webhooks duplicados simultáneos.
  2. `SELECT ... FROM localidades WHERE id = %s AND evento_id = %s FOR UPDATE` para proteger el aforo real (`0%` sobreventa, `EAC-01`).
  3. `SELECT ... FROM reservas ... FOR UPDATE` y `SELECT ... FROM pagos ... FOR UPDATE` para re-verificar el estado del pago tras adquirir bloqueos (anti-TOCTOU, `EAC-04`).
  Consolida el `COMMIT` financiero antes de invocar `EmitirYEntregarBoletasPort` (`CU-08`), o ejecuta `ROLLBACK` liberando bloqueos antes de solicitar el reembolso automático externo. Añade `005_cu07_bitacora_compensaciones.sql` para registrar fallas de compensación/notificación sin alterar el catálogo de 4 estados de `Pago`.

- **ADR-003 (`Aceptado`) — Modelado del tiempo mediante el puerto `Reloj`:**
  Evalúa `ahora = reloj.ahora()` en UTC para comprobar vencimiento (`expira_en`), apertura del evento (`ahora < evento.fecha_hora_inicio`), reservas vigentes competidoras (`estado = 'vigente' AND expira_en > ahora`) y timestamp `actualizado_en` del pago, sin usar `datetime.now()` en `core/` ni `NOW()` en SQL (`EAC-03`).

- **ADR-004 (`Aceptado`) — Inyección por configuración de proveedores externos:**
  Resuelve la pasarela que originó el cobro a partir de `pago.proveedor_pasarela` mediante un registro de adaptadores de `PasarelaPago` inyectado en `bootstrap.py` (`simulada_a`, `simulada_b`), y envía notificaciones de reembolso por el adaptador activo de `ServicioMensajeria` (`consola` | `archivo` según `MENSAJERIA_PROVEEDOR`), garantizando `0` cambios en `src/backend/src/core/` (`EAC-02`, `RT-02`).

- **ADR-005 (`Aceptado`) — Máquina de estados de `Pago`, idempotencia y compensación automática:**
  Aplica la clave de idempotencia `(proveedor_pasarela, referencia_externa)` respaldada por `uq_pagos_proveedor_referencia`, las transiciones `pendiente -> aprobado` (confirmación tardía válida) y `pendiente -> reembolsado` (compensación terminal), las 5 condiciones atómicas `(a)–(e)`, la clave de idempotencia de reembolso en `solicitar_reembolso(...)`, la emisión QR post-*commit* (`DT-03`) y el registro en bitácora de compensación ante `PasarelaPagoError`.

- **ADR-006 (`Aceptado`) — Boletas QR y flujo sin cuentas:**
  En confirmación tardía exitosa, delega la generación y entrega de boletas QR a `EmitirYEntregarBoletasPort` (`CU-08`); dado que no existe sesión web activa ni cuenta de comprador (`DT-05`), la entrega y los avisos de reembolso se canalizan mediante `ServicioMensajeria` al correo/celular registrado en `Comprador`.

- **ADR-007 (`Aceptado`) — Stack tecnológico (FastAPI + `psycopg` v3 + Vue 3):**
  Expone el webhook en FastAPI (`ReceptorConfirmacionPago`) con DTOs Pydantic, usa SQL parametrizado en `psycopg` v3, integra controles de demostración/estado en el `Módulo Web Comprador` (Vue 3 + TypeScript + Pinia) y verifica calidad estática (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`) más validación concurrente en `src/scripts/validar_concurrencia_confirmacion_tardia.py`.

---

## Componentes

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura)

- **Dominio (`src/backend/src/core/domain/`):**
  - `Reserva` (`src/backend/src/core/domain/reserva.py`): reutiliza el método ya existente `reactivar_y_confirmar()` (que permite transicionar desde `vigente` o `vencida` a `confirmada` durante la revalidación tardía de `CU-07`; `reserva.py` ya incluye igualmente `marcar_vencida()` sin parámetro `ahora` y `anular()`).
  - `Pago` (`pago.py`): valida la transición `pendiente -> aprobado` y `pendiente -> reembolsado` (`ADR-005`).
  - `Excepciones` (`excepciones.py`): agrega `PagoNoEncontradoError` y `ErrorCompensacionReembolso` para mapear respuestas HTTP (`404`, `503`).
- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `ProcesarConfirmacionTardiaPort` (`procesar_confirmacion_tardia_port.py`): define `ConfirmacionTardiaComando(proveedor_pasarela: str, referencia_externa: str)`, `ResultadoConfirmacionTardia(accion: str, pago_estado: str, reserva_estado: str, motivo: str | None, boletas_emitidas: list[BoletaEmitida], advertencia: str | None)` y `procesar_confirmacion_tardia(comando) -> ResultadoConfirmacionTardia`.
  - Reutiliza `EmitirYEntregarBoletasPort` (`CU-08`, retornando `list[BoletaEmitida]`).
- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  - `RepositorioPagos` (`repositorio_pagos.py`): extiende con `obtener_por_proveedor_y_referencia(proveedor_pasarela: str, referencia_externa: str)` (y variante con bloqueo `FOR UPDATE`) y `registrar_falla_compensacion(...)` (o puerto dedicado `RegistroBitacoraCompensacion` en `ports/out/`).
  - `RegistroPasarelasPago` / `PasarelaPago` (`pasarela_pago.py`): permite resolver la pasarela por `proveedor_pasarela` e invocar `solicitar_reembolso(referencia_externa, monto_cop, clave_idempotencia)`.
  - Reutiliza `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas`, `Reloj` y `ServicioMensajeria` (`notificar_reembolso`).
- **Casos de uso (`src/backend/src/core/application/`):**
  - `ProcesarConfirmacionTardia` (`procesar_confirmacion_tardia.py`): implementa el flujo exacto de `docs/diagramas/secuencias/cu07-confirmacion-tardia.puml` (idempotencia inicial, re-emisión idempotente si ya estaba `aprobado` con 0 boletas, bloqueos en orden determinista, anti-TOCTOU, evaluación de condiciones `(a)–(e)`, `COMMIT` + `EmitirYEntregarBoletasPort` o `ROLLBACK` + reembolso automático por la misma pasarela + `reembolsado` + `ServicioMensajeria.notificar_reembolso`, o bitácora ante `PasarelaPagoError`).

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Entrada HTTP (`src/backend/src/adapters/in_/http/`):**
  - `ReceptorConfirmacionPago` (`receptor_confirmacion_pago.py` y DTOs Pydantic): expone `POST /api/pagos/confirmacion-tardia` mapeando `404` (pago inexistente), `200` (confirmado, compensado o idempotente) y `503` (falla técnica al reembolsar registrada en bitácora).
- **Persistencia (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioPagosPostgres`, `RepositorioReservasPostgres`, `RepositorioEventosPostgres`, `RepositorioBoletasPostgres` y `GestorTransaccionesPostgres`: implementan lectura por `(proveedor_pasarela, referencia_externa)`, orden determinista de bloqueos (`pg_advisory_xact_lock` → `localidades FOR UPDATE` → `reservas`/`pagos FOR UPDATE`), conteo atómico de cupo/tope/beneficio SIA excluyendo la propia reserva vencida y persistencia en `bitacora_compensaciones`.
- **Pasarelas y Mensajería (`src/backend/src/adapters/out/payments/`, `src/backend/src/adapters/out/messaging/`):**
  - Extiende `PasarelaSimuladaA` y `PasarelaSimuladaB` para soportar `solicitar_reembolso(...)` idempotente y simulación configurable de falla técnica de reembolso (`.env`), y consume `ServicioMensajeria.notificar_reembolso(...)`.
- **Frontend (`src/frontend/src/`):**
  - Extiende `src/frontend/src/api/comprador.ts` y el `Módulo Web Comprador` (`PagoReservaPanel.vue`, `store.ts`) para reflejar el estado actualizado de reservas vencidas con pago `pendiente` (confirmación tardía o `reembolsado`) y facilitar la demostración de `ESC-03` en modo demo sin cuentas ni contraseñas.

### 3. Composición, migraciones y utilidades

- **`src/backend/db/migrations/005_cu07_bitacora_compensaciones.sql`:** crea la tabla `bitacora_compensaciones` (reutilizada también por `CU-10`) con columnas `id`, `tipo_evento`, `pago_id`, `evento_id`, `proveedor_pasarela`, `referencia_externa`, `detalle_error`, `registrado_en TIMESTAMPTZ`.
- **`src/backend/src/config/bootstrap.py`:** registra el mapa de pasarelas (`{"simulada_a": ..., "simulada_b": ...}`), ensambla `ProcesarConfirmacionTardia` y monta `ReceptorConfirmacionPago`.
- **`src/scripts/datos_demo.py` y `src/scripts/validar_concurrencia_confirmacion_tardia.py`:** añade reservas vencidas con pagos `pendiente` en `simulada_a` y `simulada_b` (con cupo, sin cupo, tope de 4 y conflicto SIA) y script concurrente para validar `EAC-01` y `EAC-04`.

---

## Flujo

Sigue paso a paso el diagrama arquitectónico [`docs/diagramas/secuencias/cu07-confirmacion-tardia.puml`](../../docs/diagramas/secuencias/cu07-confirmacion-tardia.puml) (`ESC-03`):
1. Recepción del webhook en `ReceptorConfirmacionPago` y lectura inicial por `(proveedor_pasarela, referencia_externa)` con guardas de idempotencia (`404` si no existe, `200` si ya está `reembolsado` o `aprobado` con boletas, o re-emisión idempotente vía `CU-08` si ya estaba `aprobado` sin boletas).
2. Adquisición determinista de bloqueos en PostgreSQL (`pg_advisory_xact_lock` → `localidades FOR UPDATE` → `reservas`/`pagos FOR UPDATE`) y re-verificación anti-TOCTOU de que el pago sigue `pendiente`.
3. Evaluación atómica de las condiciones `(a)–(e)` de `ADR-005`.
4. Si todas se cumplen: `COMMIT` de `reserva='confirmada'` y `pago='aprobado'`, seguido de emisión y entrega post-*commit* vía `EmitirYEntregarBoletasPort` (`CU-08`, con manejo resiliente de `advertencia_emision`).
5. Si alguna falla: `ROLLBACK` liberando bloqueos, solicitud de reembolso automático idempotente a la misma `PasarelaPago`, actualización a `reembolsado` + `ServicioMensajeria.notificar_reembolso(...)`, o registro en `bitacora_compensaciones` (`503`) si falla la pasarela.

---

## Datos

- **Dominio:** `Pago`, `EstadoPago`, `Reserva`, `EstadoReserva`, `Evento`, `Localidad`, `Comprador`, `Boleta`, `CodigoQR`.
- **Tablas PostgreSQL:** `eventos`, `localidades`, `compradores`, `reservas`, `pagos` (`uq_pagos_proveedor_referencia`, `uq_pago_aprobado_reserva`), `boletas` y nueva tabla `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`).

---

## Fuera de alcance

- Flujo síncrono de pago/reintento dentro de la vigencia de 10 minutos (`CU-06`).
- Generación criptográfica CSPRNG y renderizado QR internos (`CU-08`, consumidos solo mediante `EmitirYEntregarBoletasPort`).
- Cola asíncrona distribuida de reintentos automáticos de bitácora (`DT-03`) o firma criptográfica con credenciales productivas de pasarelas bancarias (`SUP-02`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica pendiente: `ADR-001` a `ADR-007` y `docs/diagramas/secuencias/cu07-confirmacion-tardia.puml` definen completamente el comportamiento, orden de bloqueos, idempotencia y compensación de `CU-07`.
