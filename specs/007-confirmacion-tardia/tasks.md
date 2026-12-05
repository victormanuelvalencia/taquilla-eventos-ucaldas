# Tareas: 007 confirmacion-tardia

> **Referencia:** Descomposición de [`specs/007-confirmacion-tardia/spec.md`](spec.md) y [`specs/007-confirmacion-tardia/plan.md`](plan.md) para el issue padre **`#24` (`[CU-07] Procesar confirmación tardía de pago`)**. Organizada en **6 tareas** (≤ 4 h cada una, sin responsable asignado), ordenadas de adentro hacia afuera.

- [ ] CU-07-T01 Reutilizar transiciones de `Reserva`, verificar `Pago` y agregar excepciones para confirmación tardía en el dominio
      Estimación: 1.5 h | Responsable: Sin asignar | Issue padre: #24
      Archivos: `src/backend/src/core/domain/__init__.py`, `src/backend/src/core/domain/reserva.py` (verificación/reutilización), `src/backend/src/core/domain/pago.py`, `src/backend/src/core/domain/excepciones.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13
      Depende de: CU-06-T01
      Alcance y calidad: Reutiliza explícitamente los métodos ya existentes en `Reserva` (`src/backend/src/core/domain/reserva.py`: `reactivar_y_confirmar()`, junto con `marcar_vencida()` sin parámetro `ahora` y `anular()`), verifica en `Pago` las transiciones `pendiente -> aprobado` y `pendiente -> reembolsado` (`ADR-005`) e incorpora las excepciones puras `PagoNoEncontradoError` y `ErrorCompensacionReembolso` en Python 3.12+ stdlib pura sin reloj físico (`import-linter`, `ruff TID251`, `mypy --strict`).

- [ ] CU-07-T02 Definir puertos e implementar caso de uso `ProcesarConfirmacionTardia` con idempotencia y compensación
      Estimación: 2.5 h | Responsable: Sin asignar | Issue padre: #24
      Archivos: `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/procesar_confirmacion_tardia_port.py`, `src/backend/src/core/ports/out/__init__.py`, `src/backend/src/core/ports/out/repositorio_pagos.py`, `src/backend/src/core/ports/out/pasarela_pago.py`, `src/backend/src/core/ports/out/servicio_mensajeria.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/procesar_confirmacion_tardia.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17
      Depende de: CU-07-T01, CU-06-T02, CU-08-T02
      Alcance y calidad: Define `ProcesarConfirmacionTardiaPort` (`ConfirmacionTardiaComando`, `ResultadoConfirmacionTardia`), extiende puertos de salida para búsqueda por `(proveedor_pasarela, referencia_externa)`, resolución de pasarela por proveedor, reembolso idempotente y bitácora de compensación. Implementa `ProcesarConfirmacionTardia` siguiendo `cu07-confirmacion-tardia.puml`: idempotencia inicial y post-bloqueo (anti-TOCTOU), revalidación atómica `(a)–(e)`, emisión post-*commit* vía `EmitirYEntregarBoletasPort` (`CU-08`), o `ROLLBACK` + reembolso automático por la misma pasarela + `reembolsado` + notificación vía `ServicioMensajeria` (o bitácora ante `PasarelaPagoError`).

- [ ] CU-07-T03 Crear migración `005_cu07_bitacora_compensaciones.sql` e implementar bloqueos deterministas y persistencia tardía
      Estimación: 2.0 h | Responsable: Sin asignar | Issue padre: #24
      Archivos: `src/backend/db/migrations/005_cu07_bitacora_compensaciones.sql`, `src/backend/src/adapters/out/persistence/__init__.py`, `src/backend/src/adapters/out/persistence/repositorio_pagos_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15
      Depende de: CU-07-T02, CU-06-T03
      Alcance y calidad: Crea `005_cu07_bitacora_compensaciones.sql` (`TIMESTAMPTZ` en UTC) e implementa en `psycopg` v3 SQL parametrizado para consulta por `(proveedor_pasarela, referencia_externa)`, bloqueo en orden determinista (`pg_advisory_xact_lock` → `localidades FOR UPDATE` → `reservas`/`pagos FOR UPDATE`), cálculo atómico de cupo/tope/beneficio SIA excluyendo la reserva vencida en revalidación y persistencia en `bitacora_compensaciones` garantizando `0%` sobreventa (`EAC-01`) y `0%` duplicados (`EAC-04`).

- [ ] CU-07-T04 Implementar `ReceptorConfirmacionPago`, reembolso idempotente en pasarelas simuladas, composición y scripts demo
      Estimación: 2.0 h | Responsable: Sin asignar | Issue padre: #24
      Archivos: `src/backend/src/adapters/in_/http/__init__.py`, `src/backend/src/adapters/in_/http/esquemas_pagos.py`, `src/backend/src/adapters/in_/http/receptor_confirmacion_pago.py`, `src/backend/src/adapters/in_/http/errores_http.py`, `src/backend/src/adapters/out/payments/pasarela_simulada_a.py`, `src/backend/src/adapters/out/payments/pasarela_simulada_b.py`, `src/backend/src/config/bootstrap.py`, `src/scripts/datos_demo.py`, `src/scripts/validar_concurrencia_confirmacion_tardia.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17
      Depende de: CU-07-T03, CU-06-T04, CU-08-T04
      Alcance y calidad: Expone `POST /api/pagos/confirmacion-tardia` (`200`, `404`, `503`), implementa `solicitar_reembolso(...)` idempotente y falla configurable en `PasarelaSimuladaA`/`B` (`ADR-004`), registra ambas pasarelas en `bootstrap.py`, amplía `src/scripts/datos_demo.py` con escenarios de confirmación tardía y crea `src/scripts/validar_concurrencia_confirmacion_tardia.py` (`EAC-01`, `EAC-04`).

- [ ] CU-07-T05 Integrar reflejo de estado tardío y panel de demostración de compensación en el `Módulo Web Comprador`
      Estimación: 2.0 h | Responsable: Sin asignar | Issue padre: #24
      Archivos: `src/frontend/src/api/comprador.ts`, `src/frontend/src/modules/comprador/store.ts`, `src/frontend/src/modules/comprador/components/PagoReservaPanel.vue`, `src/frontend/src/modules/comprador/views/EventoPublicoDetalleView.vue`
      Escenarios: 1, 3, 4, 5, 6, 7, 8, 9, 12, 17
      Depende de: CU-07-T04, CU-06-T06
      Alcance y calidad: Refleja en `PagoReservaPanel.vue` el estado resultante de una confirmación tardía (`confirmada` con boletas QR o `reembolsado` con motivo de compensación) sin cuentas ni contraseñas, sincronizando cupos al refrescar o mover `DemoRelojBar.vue` y pasando `vue-tsc` y `npm run build`.

- [ ] CU-07-T06 Ejecutar validación funcional, de concurrencia (`EAC-01`), idempotencia/compensación (`EAC-04`) y temporal (`EAC-03`) de `CU-07`
      Estimación: 1.5 h | Responsable: Sin asignar | Issue padre: #24
      Archivos: `specs/007-confirmacion-tardia/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17
      Depende de: CU-07-T05
      Alcance y calidad: Ejecuta y documenta los 17 escenarios de `spec.md` con `src/scripts/datos_demo.py`, `RELOJ_MODO=controlable`, intercambio de pasarela/mensajería por `.env` (`EAC-02`) y `src/scripts/validar_concurrencia_confirmacion_tardia.py`, verificando `0%` sobreventa (`EAC-01`), `0%` duplicados y `100%` compensaciones (`EAC-04`), validación temporal `< 2 min` (`EAC-03`) y análisis estático limpio (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`).
