# Revisión de la iteración 2

Fecha: 09/12/2026 *(cierre técnico hacia entrega `v1.0` del 11/12/2026)*

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) y retroalimentación del docente Johnny Alexander Salazar Cardona

Presenta: Andrei Carro Flores (`@Kippie01PW`, líder de equipo en Iteración 2) · Validación técnica y de calidad: `@JuaanJoH` (gerente de desarrollo) y `@victormanuelvalencia` (gerente de calidad y proceso)

## Objetivo de la iteración

Completar de principio a fin el MVP **Taquilla Eventos UCaldas** hacia la entrega **`v1.0`** sobre la Arquitectura Hexagonal establecida en `v0.1`, integrando los cinco casos de uso primarios comprometidos (`CU-06` a `CU-10`): procesamiento y reintento de pagos con prevención de doble cobro y pasarelas intercambiables (`CU-06`), procesamiento idempotente y compensatorio de confirmaciones tardías (`CU-07`), emisión y entrega de boletas individuales con código seguro CSPRNG e imagen QR eliminando el puente temporal `DT-03` (`CU-08`), expiración automática a los 10 minutos y cierre de ventas a la hora exacta de inicio mediante `PlanificadorExpiracion` y `RelojControlable` (`CU-09`), y cancelación de eventos culturales con anulación masiva, reembolsos por pasarela original y notificaciones (`CU-10`). Al cierre, contar con el 100% de los `10` casos de uso validados (`validacion.md`), verificación estática limpia (`lint-imports`, `ruff`, `mypy --strict`, `vue-tsc`, `npm run build`), documentación actualizada y preparación del Release **`v1.0`**.

## Resultado por ítem

| Issue | Ítem | Estado | Cumple criterios de aceptación |
|---|---|---|---|
| `#41` | `CU-06` Procesar y reintentar pago de reserva *(Primario, arrastre It. 1)* | Terminado | Sí: `7/7` sub-issues cerrados en `main` (`#187`–`#193`, `PR #217`–`#221`, `#227`–`#229`) y `29/29` escenarios validados (`EAC-02`, `EAC-03`, `EAC-04`, `EAC-06` + resiliencia post-*commit*) en [`specs/006-procesar-pago/validacion.md`](../../../specs/006-procesar-pago/validacion.md) |
| `#24` | `CU-07` Procesar confirmación tardía de pago *(Primario)* | Terminado | Sí: `6/6` sub-issues cerrados en `main` (`#194`–`#199`, `PR #220`, `#222`, `#223`, `#232`, `#234`, `#237`) y `17/17` escenarios validados (`EAC-01`, `EAC-02`, `EAC-03`, `EAC-04`, `bitacora_compensaciones`) en [`specs/007-confirmacion-tardia/validacion.md`](../../../specs/007-confirmacion-tardia/validacion.md) |
| `#31` | `CU-08` Emitir y entregar boletas con código QR *(Primario)* | Terminado | Sí: `6/6` sub-issues cerrados en `main` (`#200`–`#205`, `PR #224`–`#226`, `#230`, `#231`, `#233`), puente `DT-03` eliminado en `bootstrap.py` y `12/12` escenarios validados (`EAC-02`, `EAC-05`, `EAC-06`) en [`specs/008-emitir-boletas-qr/validacion.md`](../../../specs/008-emitir-boletas-qr/validacion.md) |
| `#26` | `CU-09` Liberar reservas vencidas y cerrar ventas *(Primario)* | Implementado / Validación lista para merge | Sí (`4/5` sub-issues integrados en `main`: `#206`–`#209`, `PR #235`, `#239`, `#240`, `#242`; validación `#210` `CU-09-T05` con `10/10` escenarios `EAC-03` aprobados lista en rama remota `docs/cu-09-t05-validacion-liberar-reservas-cerrar-ventas`, commits `dde0ff8` y `abec1be`, pendiente de merge final a `main`) |
| `#27` | `CU-10` Cancelar evento cultural *(Primario)* | Implementado / Validación lista para merge | Sí (`5/6` sub-issues integrados en `main`: `#211`–`#215`, `PR #236`, `#238`, `#244`, `#245`, `#246`; validación `#216` `CU-10-T06` con `11/11` escenarios `EAC-02`/`EAC-04` aprobados lista en rama remota `docs/cu-10-t06-validacion-cancelar-evento`, commit `dfe1fc3`, pendiente de merge final a `main`) |

**Resumen acumulado del MVP (`v0.1` + `v1.0`):** `10/10` casos de uso (`CU-01` a `CU-10`) implementados de principio a fin y validados con **`185/185` escenarios aprobados** (`106` en Iteración 1 y `79` en Iteración 2), `28/30` sub-issues de Iteración 2 ya fusionados en `main` y los `2` sub-issues finales de documentación de validación (`CU-09-T05` y `CU-10-T06`) ejecutados y listos para integración previa al etiquetado `v1.0`.

**Hitos arquitectónicos, de calidad y de proceso verificados:**
- **Regla de dependencia hexagonal (`ADR-001`, `RI-01`):** `import-linter` verifica `115` archivos y `456` dependencias con **`3 kept, 0 broken`** (`0` importaciones de frameworks, base de datos o adaptadores desde `src/backend/src/core/`).
- **Calidad estática y tipado estricto:** `ruff check src ../scripts` limpio (incluyendo regla `TID251` de aislamiento del reloj en `core/`); `mypy --strict src ../scripts` en **`0` errores sobre `93` archivos** tras el PR de saneamiento `PR #241` (`d439658`); y frontend `vue-tsc --noEmit` + `vite build` exitosos (`66` módulos compilados).
- **Modificabilidad sin tocar el núcleo (`EAC-02`, `RT-02`, `ADR-004`):** demostrado en `git log` con **`0` modificaciones en `src/backend/src/core/`** al introducir e intercambiar `PasarelaSimuladaA` ↔ `PasarelaSimuladaB` (`PASARELA_PAGO`) y `MensajeriaConsola` ↔ `MensajeriaArchivo` (`MENSAJERIA_PROVEEDOR`), así como al alternar `RELOJ_MODO=sistema` ↔ `controlable`.
- **Eliminación de deuda temporal `DT-03`:** `_PuenteEmisionBoletasTemporal` fue reemplazado por `EmitirYEntregarBoletas` en `src/backend/src/config/bootstrap.py` (`PR #230`, `db799d0`) sin modificar `ProcesarPago`.
- **Cumplimiento de acciones de mejora de Retrospectiva 1 (`#155`–`#158`):** gestión directa del backlog y reparto paralelo por sub-issues (`#155`), plantilla `.github/pull_request_template.md` activa (`#156`, `e87f7d9`), seguimiento escrito en GitHub Discussions `Daily` (`#157`), y aprobación técnica previa de `specs/007`–`010` + cierre conjunto `CU-06`/`CU-08` (`#158`, `PR #154`).

## Evidencia de participación del equipo (Git — Iteración 2)

El reparto paralelo acordado en [`planeacion.md`](planeacion.md) (`#155`) permitió que los 4 integrantes contribuyeran simultáneamente en múltiples casos de uso, revisiones de PR y aseguramiento de calidad:

| Integrante | Rol TSPi (Iteración 2) | Sub-issues y entregables verificables en Git |
|---|---|---|
| **Andrei Carro Flores (`@Kippie01PW`)** | Líder de equipo | Dominio, puertos, casos de uso y persistencia/QR de `CU-06` (`T01`–`T02`: `1e86b26`, `3a827c7`, `3ebd6dd`, `54795dd`), `CU-07` (`T01`–`T03`: `4dee42c`, `1f0bb29`, `50aabe2`) y `CU-08` (`T01`–`T03`: `1941206`, `b11d242`, `f11f069`); integración de validaciones (`PR #229`, `#233`, `#237`) y coordinación de cierre `v1.0`. |
| **Juan José Hernández Velásquez (`@JuaanJoH`)** | Gerente de desarrollo | Adaptadores HTTP, persistencia transaccional, composición y frontend de `CU-06` (`T05`–`T06`: `dbff480`, `049f2f2`), `CU-07` (`T04`–`T05`: `dca7ada`, `bbac2b6`, `4676bb6`, `5e7b1b0`), `CU-09` (`T02`–`T03`: `a3bf297`, `7362d07`) y `CU-10` (`T03`–`T04`: `6aa07af`, `d293383`, `a6a321c`, `9e7a7ec`, `2383f87`); actualización inicial de roles/normas y plantilla PR (`e87f7d9`). |
| **Marita Costilla (`@MaritaCostilla`)** | Gerente de planeación y Gerente de soporte *(doble asignación)* | Especificaciones `CU-07`–`CU-10` (`f79bb2b`, `7a15c77`, `f058498`), acta `iteracion-02/planeacion.md` (`c619906`, `acbdce5`), persistencia y pasarelas simuladas de `CU-06` (`T03`–`T04`: `78388e1`, `b74acb4`, `7b2b543`), mensajería y UI QR de `CU-08` (`T04`–`T05`: `db799d0`, `8e1b353`), y dominio/aplicación de `CU-09` (`T01`: `b7ad3be`) y `CU-10` (`T01`–`T02`: `3cb3379`, `4c3e295`). |
| **Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)** | Gerente de calidad y proceso | `PlanificadorExpiracion` y sincronización de reloj demo (`CU-09-T04`: `5861a62`), UI de cancelación en Módulo Web Organizador (`CU-10-T05`: `b5ab159`), saneamiento global de `mypy --strict` (`PR #241`, `d439658`), validación funcional/arquitectónica de los 5 casos de uso (`CU-06-T07`: `b82a134`, `CU-07-T06`: `da949dc`, `CU-08-T06`: `36fab0a`, `CU-09-T05`: `dde0ff8` + `abec1be`, `CU-10-T06`: `dfe1fc3`) y auditoría de PRs (`PR #186`, `#217`–`#246`). |

## Demostración hacia `v1.0`

Flujo integral verificado sobre el **Módulo Web Organizador** (`/organizador`), el **Módulo Web Comprador** (`/cartelera`), **API FastAPI** (`/docs`), **Receptor de Confirmación Tardía** (`/api/pagos/confirmacion-tardia`), **Reloj Controlable** (`/api/demo/reloj`) y semillas idempotentes (`src/scripts/datos_demo.py`):

- **Pago, reintento, gratuidad y bloqueo de doble cobro (`CU-06`, `EAC-02`, `EAC-04`):** pago aprobado, rechazado con múltiples reintentos dentro de los 10 minutos, bloqueo `HTTP 409` en estado `pendiente`, confirmación instantánea sin pasarela para localidades de `0 COP`, validación concurrente (`src/scripts/validar_concurrencia_pagos.py`) con `0%` cobros duplicados e intercambio de `PASARELA_PAGO=simulada_a` ↔ `simulada_b` solo vía `.env`.
- **Emisión y entrega de boletas con código QR (`CU-08`, `EAC-02`, `EAC-05`, `EAC-06`):** generación de códigos aleatorios CSPRNG (`128` bits Base32 sin ambiguos, `0%` consecutivos) e imagen QR `SVG` Base64 individual con visualización y descarga sin contraseña en `< 2 s`, e intercambio `MENSAJERIA_PROVEEDOR=consola` ↔ `archivo` (`logs/mensajeria.log`) sin tocar el núcleo.
- **Confirmación tardía atómica e idempotente (`CU-07`, `EAC-01`, `EAC-04`):** reactivación y emisión de boletas cuando hay cupo antes del inicio del evento, o reembolso automático idempotente por la pasarela original + notificación + `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`) si no hay cupo, excede tope de 4 boletas, duplica SIA, el evento inició o fue cancelado; verificado concurrentemente con `src/scripts/validar_concurrencia_confirmacion_tardia.py`.
- **Vencimiento de 10 minutos y cierre de ventas (`CU-09`, `EAC-03`):** liberación automática con `FOR UPDATE SKIP LOCKED` al avanzar `RelojControlable` `+10 min` (aun con pago `pendiente`), cierre exacto de cartelera, reservas y pagos a la hora de inicio, y operación autónoma de `PlanificadorExpiracion` en `RELOJ_MODO=sistema`.
- **Cancelación de evento cultural (`CU-10`, `EAC-02`, `EAC-04`):** retiro inmediato de cartelera, anulación masiva de reservas activas, reembolso automático en la pasarela original de cada pago aprobado (`simulada_a`/`simulada_b`), notificación deduplicada a compradores afectados y resumen de compensaciones en el Módulo Web Organizador.
- **Versión objetivo de cierre:** Release **`v1.0`** en GitHub (al integrar los PRs finales de validación y documentación).

## Retroalimentación y hallazgos menores de cierre

| Observación / Hallazgo | Origen | Acción acordada hacia `v1.0` |
|---|---|---|
| Errores preexistentes de `mypy --strict` detectados durante las validaciones de `CU-06`, `CU-07` y `CU-08` (`boleta.py` y `validar_concurrencia_reservas.py`) | Auditoría `CU-06`/`CU-08` (`@victormanuelvalencia`) | **Resuelto en `main`** mediante `PR #241` (`d439658`); `mypy --strict` pasó a `0` errores en `93` archivos |
| Validación estricta de zona horaria en `PUT /api/demo/reloj` detectada durante `CU-09-T05` | Auditoría `CU-09-T05` (`@victormanuelvalencia`) | **Resuelto** en commit `abec1be` (`esquemas_demo_reloj.py`, `HTTP 422` ante fecha ingenua) dentro de la rama de `CU-09-T05` |
| Posible doble notificación si dos webhooks idénticos compiten exactamente en paralelo en la ruta de reembolso de `CU-07` y docstring `(CU-01 a CU-09)` en `datos_demo.py` | Observaciones menores de `CU-07-T06` y `CU-10-T06` | Documentadas como mejoras menores post-MVP (sin impacto en los escenarios aceptados; `clave_idempotencia` ya impide doble reembolso) |
| Sincronización final de `README.md` (estado `v1.0` y tabla de `CU-07`–`CU-10`) y publicación de `retrospectiva.md` de Iteración 2 | Auditoría documental de cierre (`@Kippie01PW`) | Ejecutar antes de etiquetar `v1.0` junto con el merge de `CU-09-T05` y `CU-10-T06` |

## Cambios al backlog

- **Ítems completados del Milestone `Iteracion 2`:** `#41` (`CU-06`), `#24` (`CU-07`), `#31` (`CU-08`), `#26` (`CU-09` tras merge de `#210`), `#27` (`CU-10` tras merge de `#216`) y mejoras de proceso `#155`–`#158`.
- **Deuda técnica aceptada que permanece documentada para evolución futura (`docs/arquitectura.md` §9):** `DT-01` (adaptadores simulados en lugar de pasarelas/SIA/mensajería productivos), `DT-02` (autenticación real de organizadores), `DT-03` parcial (reintento automático asíncrono de compensaciones en `bitacora_compensaciones`) y `DT-05` (despliegue distribuido).

## Próximos pasos para publicar `v1.0`

1. Revisar e integrar en `main` los dos PRs finales de validación ya listos en remoto: `docs/cu-09-t05-validacion-liberar-reservas-cerrar-ventas` (`#210`) y `docs/cu-10-t06-validacion-cancelar-evento` (`#216`).
2. Integrar esta acta de revisión (`docs/ceremonias/iteracion-02/revision.md`), la actualización final de [`docs/USO_IA.md`](../../USO_IA.md) y la sincronización de [`README.md`](../../../README.md) al estado `v1.0` (Gerente de soporte, `@MaritaCostilla`).
3. Ejecutar y registrar la Retrospectiva de cierre de la Iteración 2 en `docs/ceremonias/iteracion-02/retrospectiva.md` (modera `@victormanuelvalencia`, gerente de calidad y proceso).
4. Cerrar el Milestone `Iteracion 2` y publicar el tag y Release oficial **`v1.0`** en GitHub el `11/12/2026`.
