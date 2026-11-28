# Tareas: 006 procesar-pago

> **Referencia:** Descomposición de [`specs/006-procesar-pago/spec.md`](spec.md) y [`specs/006-procesar-pago/plan.md`](plan.md). Se construye sobre la base modular de dominio, persistencia transaccional, reloj y módulo comprador establecida en `CU-01` a `CU-05`, organizada en 7 tareas de 3 a 4 horas ordenadas de adentro hacia afuera.

- [ ] CU-06-T01 Implementar máquina de estados de `Pago`, confirmación en `Reserva` y excepciones de pago en el dominio
      Estimación: 3 h
      Archivos: `backend/src/core/domain/__init__.py`, `backend/src/core/domain/excepciones.py`, `backend/src/core/domain/pago.py`, `backend/src/core/domain/reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23, 27
      Depende de: ninguna *(requiere base de dominio de `CU-01-T01`, `CU-03-T01` y `CU-04-T01`)*
      Alcance y calidad: Modela en Python 3.12+ stdlib pura (0 dependencias externas ni llamadas a reloj físico) `EstadoPago` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`) y `Pago` con máquina de estados estricta (`pendiente -> aprobado | rechazado | reembolsado`, `aprobado -> reembolsado`, estados terminales `rechazado` y `reembolsado`), `bloquea_reintento()`, `aprobar(ahora)`, `rechazar(ahora)` y `reembolsar(ahora)` conforme a `ADR-005` y `01-logica.puml`. Completa en `Reserva` `puede_iniciar_pago(ahora, evento)` y `confirmar()` manteniendo inmutable `expira_en`, y agrega las excepciones puras de dominio para reserva inexistente/vencida/anulada/confirmada, bloqueo por `Pago` `pendiente`/`aprobado`, evento cancelado o cerrado por hora de inicio y error técnico de pasarela.

- [ ] CU-06-T02 Definir puertos de pago/pasarela/emisión e implementar caso de uso `ProcesarPago`
      Estimación: 4 h
      Archivos: `backend/src/core/ports/in_/__init__.py`, `backend/src/core/ports/in_/procesar_pago_port.py`, `backend/src/core/ports/in_/emitir_y_entregar_boletas_port.py`, `backend/src/core/ports/out/__init__.py`, `backend/src/core/ports/out/pasarela_pago.py`, `backend/src/core/ports/out/repositorio_pagos.py`, `backend/src/core/ports/out/repositorio_reservas.py`, `backend/src/core/application/__init__.py`, `backend/src/core/application/procesar_pago.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28
      Depende de: CU-06-T01 *(requiere puertos base `Reloj`, `GestorTransacciones` y `RepositorioEventos` de `CU-03-T02` y `CU-04-T02`)*
      Alcance y calidad: Define `ProcesarPagoPort` (`procesar_pago` y `consultar_estado_pago`), declara `EmitirYEntregarBoletasPort` (`CU-08`), define los puertos de salida agnósticos `PasarelaPago` (`iniciar_pago`, `consultar_estado`, `solicitar_reembolso`, `nombre_proveedor`, `SolicitudCobro`, `ResultadoPago`, `PasarelaPagoError`) y `RepositorioPagos`, y extiende `RepositorioReservas` con bloqueo y actualización de reserva. Implementa `ProcesarPago` dentro de `GestorTransacciones`: cobra el `monto_total_cop` fijo sin consultar `ServicioSIA`, confirma reservas de `0 COP` vía `EmitirYEntregarBoletasPort` sin invocar `PasarelaPago`, bloquea reintentos con `Pago` `pendiente` (con `referencia_externa`) o `aprobado` (`EAC-04`), permite múltiples reintentos tras `rechazado`, valida `ahora < expira_en` y `ahora < fecha_hora_inicio` vía `Reloj`, permite consultar estado `pendiente` solo dentro de la vigencia delegando aprobaciones tardías a `CU-07`, y maneja `PasarelaPagoError` sin registrar `Pago` `pendiente`.

- [ ] CU-06-T03 Crear migración de índices/nulabilidad e implementar `RepositorioPagosPostgres` y actualización transaccional de reservas
      Estimación: 3 h
      Archivos: `backend/db/migrations/004_cu06_pagos_indices_y_gratuitas.sql`, `backend/src/adapters/out/persistence/__init__.py`, `backend/src/adapters/out/persistence/repositorio_pagos_postgres.py`, `backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 28
      Depende de: CU-06-T02 *(requiere `conexion.py`, `GestorTransaccionesPostgres` y repositorios de `CU-04-T03`)*
      Alcance y calidad: Crea `004_cu06_pagos_indices_y_gratuitas.sql` con `uq_pago_aprobado_reserva`, `uq_pagos_proveedor_referencia`, `idx_pagos_reserva_estado` y `pago_id` anulable en `boletas` para localidades gratuitas de `0 COP`. Implementa `RepositorioPagosPostgres` y extiende `RepositorioReservasPostgres` con `psycopg` v3 y SQL parametrizado ejecutando `SELECT ... FROM reservas WHERE id = %s FOR UPDATE` en la transacción de `GestorTransaccionesPostgres` para serializar pagos concurrentes sobre la misma reserva (`0%` cobros duplicados, `EAC-04`), traducir violaciones de índices únicos parciales a errores de dominio controlados y sostener tiempos `< 2 s` (`EAC-06`).

- [ ] CU-06-T04 Implementar dos adaptadores intercambiables de `PasarelaPago` (`PasarelaSimuladaA` y `PasarelaSimuladaB`)
      Estimación: 3 h
      Archivos: `backend/src/adapters/out/payments/__init__.py`, `backend/src/adapters/out/payments/pasarela_simulada_a.py`, `backend/src/adapters/out/payments/pasarela_simulada_b.py`, `.env.example`
      Escenarios: 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 14, 15, 24, 25, 26, 28
      Depende de: CU-06-T02
      Alcance y calidad: Implementa `PasarelaSimuladaA` (`simulada_a`) y `PasarelaSimuladaB` (`simulada_b`) sobre el puerto `PasarelaPago` (`ADR-004`) con formatos de referencia externa y mapeos propios distintos entre sí, cubriendo estados `aprobado`, `rechazado`, `pendiente`, falla técnica/timeout (`PasarelaPagoError` sin respuesta válida ni referencia) y consulta de estado (`consultar_estado`) para validar transiciones desde `pendiente`. Documenta `PASARELA_PAGO=simulada_a|simulada_b` y variables de simulación en `.env.example` para demostrar intercambio por configuración con `0` cambios en `backend/src/core/` (`EAC-02`).

- [ ] CU-06-T05 Exponer endpoints de pago en `AdaptadorWebComprador`, ensamblar `bootstrap.py` y ampliar datos demo
      Estimación: 3 h
      Archivos: `backend/src/adapters/in_/http/esquemas_comprador.py`, `backend/src/adapters/in_/http/errores_http.py`, `backend/src/adapters/in_/http/adaptador_web_comprador.py`, `backend/src/config/bootstrap.py`, `scripts/datos_demo.py`, `scripts/validar_concurrencia_pagos.py`, `README.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28
      Depende de: CU-06-T03, CU-06-T04 *(requiere `AdaptadorWebComprador` y `RelojControlable` de `CU-04-T05`)*
      Alcance y calidad: Añade rutas públicas sin contraseña en `AdaptadorWebComprador` para procesar/reintentar pago (o confirmar `0 COP`) y consultar/refrescar estado de pago `pendiente` con DTOs Pydantic, fechas en `America/Bogota` y mapeo de errores a códigos HTTP claros (`404`, `409`, `422`, `502`/`503`). Compone `PASARELA_PAGO`, `RepositorioPagosPostgres`, `ProcesarPago` y el puente temporal de `EmitirYEntregarBoletasPort` (hasta integrar `CU-08`) en `bootstrap.py`; amplía `scripts/datos_demo.py` (reservas pagables, `0 COP`, con descuento SIA, rechazadas, pendientes, confirmadas, anuladas, reembolsadas y próximas al inicio del evento) y crea `scripts/validar_concurrencia_pagos.py` (`EAC-04`), documentando el uso en `README.md`.

- [ ] CU-06-T06 Implementar flujo de pago, confirmación gratuita, reintento y consulta de estado en el `Módulo Web Comprador`
      Estimación: 4 h
      Archivos: `frontend/src/api/comprador.ts`, `frontend/src/modules/comprador/store.ts`, `frontend/src/modules/comprador/components/ReservaConfirmadaPanel.vue`, `frontend/src/modules/comprador/components/PagoReservaPanel.vue`, `frontend/src/modules/comprador/views/EventoPublicoDetalleView.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 19, 22, 23, 24, 25, 27, 28
      Depende de: CU-06-T05 *(requiere flujo de reserva de `CU-04-T06`)*
      Alcance y calidad: Agrega los clientes tipados en `comprador.ts` y extiende `store.ts` y `EventoPublicoDetalleView.vue` integrando `PagoReservaPanel.vue` desde `ReservaConfirmadaPanel.vue` sin contraseña: cobra exactamente `monto_total_cop`, ofrece confirmación directa sin pasarela para `0 COP`, permite simular resultados y reintentar tras `rechazado` conservando la expiración original, bloquea nuevos cobros en `pendiente` habilitando el botón de consulta/refresco de estado, muestra error controlado con reintento inmediato ante falla de pasarela y actualiza el estado ante avances en `DemoRelojBar.vue`.

- [ ] CU-06-T07 Ejecutar validación funcional, de concurrencia (`EAC-04`), modificabilidad (`EAC-02`) y temporal (`EAC-03`) de `CU-06`
      Estimación: 3 h
      Archivos: `specs/006-procesar-pago/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28
      Depende de: CU-06-T06
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 28 de `spec.md`) en el `Módulo Web Comprador` y OpenAPI con `scripts/datos_demo.py`, `RELOJ_MODO=controlable` y `scripts/validar_concurrencia_pagos.py`: verifica confirmación gratuita `0 COP` sin pasarela, reintentos tras `rechazado`, consulta/transición y bloqueo de `pendiente`, falla técnica sin `pendiente`, `0%` cobros duplicados bajo concurrencia (`EAC-04`), intercambio `simulada_a` ↔ `simulada_b` editando solo `.env` con `0` cambios en `backend/src/core/` en `git log` (`EAC-02`), validación temporal `< 2 min` sin esperas físicas (`EAC-03`), respuestas locales `< 2 s` (`EAC-06`), verificación estática (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), Clean Code, SOLID y ADRs aplicados, registrando evidencias en `validacion.md`.
