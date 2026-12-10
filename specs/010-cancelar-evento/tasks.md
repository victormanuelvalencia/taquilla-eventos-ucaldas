# Tareas: 010 cancelar-evento

> **Referencia:** Descomposición de [`specs/010-cancelar-evento/spec.md`](spec.md) y [`specs/010-cancelar-evento/plan.md`](plan.md) para el issue padre **`#27` (`[CU-10] Cancelar evento cultural`)** en la **Iteración 2** (`6.20 h` totales en **6 tareas atómicas `<= 4.00 h`**, máximo `1.20 h`), ordenadas de adentro hacia afuera con reparto paralelo sincronizado con GitHub Projects `#4`.

- [X] CU-10-T01 Implementar `Evento.cancelar()`, reutilizar `Reserva.anular()` y agregar excepciones de cancelación en el dominio
      Issue padre: #27 | Sub-issue: #211 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@MaritaCostilla` | PR: #236 (`3cb3379`)
      Archivos: `src/backend/src/core/domain/__init__.py`, `src/backend/src/core/domain/evento.py`, `src/backend/src/core/domain/reserva.py` (verificación/reutilización), `src/backend/src/core/domain/excepciones.py`
      Escenarios: 1, 2, 3, 4, 7
      Depende de: CU-02-T01, CU-04-T01
      Alcance y calidad: En `Evento` (`src/backend/src/core/domain/evento.py`) solo falta `Evento.cancelar()`, por lo que implementa en Python 3.12+ stdlib pura `Evento.cancelar()` (`borrador | publicado -> cancelado` terminal, rechazando si ya está `cancelado`) y `EventoYaCanceladoError`; reutiliza explícitamente los métodos ya existentes en `Reserva` (`src/backend/src/core/domain/reserva.py`: `anular()` para `vigente | confirmada -> anulada`, junto con `reactivar_y_confirmar()` y `marcar_vencida(ahora: datetime)`), verificados con `import-linter`, `ruff TID251` y `mypy --strict`.

- [X] CU-10-T02 Definir `CancelarEventoPort`, extender puertos de salida e implementar caso de uso `CancelarEvento`
      Issue padre: #27 | Sub-issue: #212 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@MaritaCostilla` | PR: #238 (`4c3e295`)
      Archivos: `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/cancelar_evento_port.py`, `src/backend/src/core/ports/out/repositorio_reservas.py`, `src/backend/src/core/ports/out/repositorio_pagos.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/cancelar_evento.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
      Depende de: CU-10-T01, CU-07-T02, CU-08-T02
      Alcance y calidad: Define `CancelarEventoPort` (`CancelarEventoComando`, `ResultadoCancelacionEvento`), extiende `RepositorioReservas` y `RepositorioPagos`, e implementa `CancelarEvento` siguiendo `cu10-cancelar-evento.puml`: transacción ACID (cancelación + anulación `vigente`/`confirmada` + `COMMIT`), bucle de reembolsos automáticos por la misma `PasarelaPago` (`aprobado -> reembolsado` o bitácora sin revertir cancelación, omitiendo `0 COP` y pagos `pendiente`) y bucle de notificaciones vía `ServicioMensajeria` (`ADR-004`, `ADR-005`, `EAC-04`).

- [X] CU-10-T03 Implementar persistencia transaccional de cancelación, anulación masiva y registro de compensación en PostgreSQL
      Issue padre: #27 | Sub-issue: #213 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@JuaanJoH` | PR: #244 (`6aa07af`, `d293383`, `a6a321c`)
      Archivos: `src/backend/src/adapters/out/persistence/repositorio_eventos_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_pagos_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 10
      Depende de: CU-10-T02, CU-07-T03
      Alcance y calidad: Implementa en `psycopg` v3 SQL parametrizado el bloqueo `FOR UPDATE` sobre `eventos` y reservas `vigente`/`confirmada`, la actualización atómica a `cancelado`/`anulada`, la consulta de pagos `aprobado` y compradores afectados (incluyendo gratuitos `0 COP`), la transición `aprobado -> reembolsado` y el registro de fallos en `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`).

- [X] CU-10-T04 Exponer `POST /api/organizador/eventos/{evento_id}/cancelar` en `AdaptadorWebOrganizador`, ensamblar `bootstrap.py` y ampliar datos demo
      Issue padre: #27 | Sub-issue: #214 | Iteración: 2 | Estimación: 1.20 h | Responsable: `@JuaanJoH` | PR: #245 (`9e7a7ec`, `2383f87`)
      Archivos: `src/backend/src/adapters/in_/http/esquemas_organizador.py`, `src/backend/src/adapters/in_/http/errores_http.py`, `src/backend/src/adapters/in_/http/adaptador_web_organizador.py`, `src/backend/src/config/bootstrap.py`, `src/scripts/datos_demo.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
      Depende de: CU-10-T03, CU-07-T04, CU-08-T04
      Alcance y calidad: Expone `POST /api/organizador/eventos/{evento_id}/cancelar` con cabecera `X-Organizador-Id` y DTO `EventoCanceladoRespuesta` (`200`, `403`, `404`, `409`), inyecta `CancelarEvento` (con registro multi-pasarela `simulada_a`/`simulada_b` y `ServicioMensajeria` activo) en `bootstrap.py` y amplía `src/scripts/datos_demo.py` con eventos cancelables que combinan reservas vigentes, pagadas y gratuitas de `0 COP`.

- [X] CU-10-T05 Integrar acción de cancelación y resumen de compensaciones en el `Módulo Web Organizador`
      Issue padre: #27 | Sub-issue: #215 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@victormanuelvalencia` | PR: #246 (`b5ab159`)
      Archivos: `src/frontend/src/api/organizador.ts`, `src/frontend/src/modules/organizador/store.ts`, `src/frontend/src/modules/organizador/views/EventoDetalleView.vue`, `src/frontend/src/modules/organizador/views/OrganizadorEventosView.vue`
      Escenarios: 1, 2, 3, 6, 7, 8, 9, 10
      Depende de: CU-10-T04
      Alcance y calidad: Añade el cliente tipado `cancelarEvento` en `organizador.ts`, extiende `useOrganizadorStore` y agrega en `EventoDetalleView.vue` el botón "Cancelar evento" con confirmación explícita (habilitado en `borrador`/`publicado`, bloqueado en `cancelado`) y despliegue del resumen de reservas anuladas, reembolsos y notificaciones, pasando `vue-tsc` y `npm run build`.

- [X] CU-10-T06 Ejecutar validación funcional, de compensación (`EAC-04`) y modificabilidad (`EAC-02`) de `CU-10`
      Issue padre: #27 | Sub-issue: #216 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@victormanuelvalencia` | PR: #247 (`dfe1fc3`)
      Archivos: `specs/010-cancelar-evento/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
      Depende de: CU-10-T05
      Alcance y calidad: Ejecuta y documenta los 11 escenarios de `spec.md` verificando retiro inmediato de cartelera, anulación de reservas `vigente`/`confirmada`, reembolsos por la misma pasarela (`simulada_a`/`simulada_b`), omisión de reembolso en `0 COP` y pagos `pendiente`, resiliencia con bitácora ante falla de pasarela/mensajería (`EAC-04`, `DT-03`), cambio de `MENSAJERIA_PROVEEDOR` sin tocar `core/` (`EAC-02`) y análisis estático limpio (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`).
