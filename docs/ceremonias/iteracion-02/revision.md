# Revisión de la iteración 2

Fecha: 09/12/2026 *(cierre funcional interno con 2 días de margen sobre el 11/12/2026 según `normas.md`)* · Hito de entrega: 11/12/2026 (`Release v1.0`)

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) y revisión final para el docente Johnny Alexander Salazar Cardona

Presenta: Andrei Carro Flores (`@Kippie01PW`, líder de equipo en Iteración 2) · Consolidación de planeación y métricas TSPi: `@MaritaCostilla` (gerente de planeación y gerente de soporte)

## Objetivo de la iteración

Completar el MVP **`v1.0`** de **Taquilla Eventos UCaldas** sobre la Arquitectura Hexagonal entregando los cinco casos de uso primarios restantes (`CU-06` a `CU-10`): procesamiento y reintento de pagos (y confirmación de reservas gratuitas `0 COP`) con dos pasarelas intercambiables por configuración (`CU-06`, `EAC-02`, `EAC-04`); emisión y entrega inmediata de boletas individuales con código CSPRNG no consecutivo e imagen `CodigoQR` más `ServicioMensajeria` intercambiable, eliminando el puente temporal `DT-03` (`CU-08`, `EAC-02`, `EAC-05`, `EAC-06`); procesamiento atómico e idempotente de confirmaciones tardías con emisión o reembolso automático y notificación (`CU-07`, `EAC-01`, `EAC-04`); liberación automática de reservas vencidas a los 10 minutos (aun con pago `pendiente`) y cierre de ventas a la hora exacta de inicio mediante `PlanificadorExpiracion` y `RelojControlable` (`CU-09`, `EAC-03`); y cancelación de eventos culturales con retiro inmediato de cartelera, anulación de reservas, reembolsos por la pasarela original y notificación a compradores afectados (`CU-10`, `EAC-02`, `EAC-04`). Además, cumplir las cuatro mejoras de proceso (`#155`–`#158`), cerrar con análisis estático limpio y publicar el release `v1.0`.

## Capacidad del equipo e ítems seleccionados según la matriz de priorización

Capacidad proyectada según [`docs/equipo/normas.md`](../../equipo/normas.md) para los 4 integrantes bajo la rotación vigente de roles TSPi ([`docs/equipo/roles.md`](../../equipo/roles.md)):

| Concepto | Horas planeadas | Horas reales ejecutadas | Observación |
|---|---:|---:|---|
| Capacidad efectiva comprometida en casos de uso (`CU-06`–`CU-10`) | 30.00 h | 31.30 h | `5 de 5` CUs primarios terminados (`30/30` sub-issues `<= 4.00 h` cerrados en `main`) |
| Reserva para imprevistos (16.7%: `QA`, concurrencia y auditoría `v1.0`) | 6.00 h | 0.80 h *(+1.30 h absorbidas en CUs = `2.10 h` usadas)* | `3.90 h` de holgura restante; cierre funcional completado el `09/12/2026` (2 días antes del `11/12/2026`) |
| **Capacidad total proyectada (Iteración 2)** | **36.00 h** | **32.10 h** | **Dentro del presupuesto de `36.00 h` con 100% del alcance entregado** |

Selección de ítems conforme a la matriz de priorización de [`docs/drivers.md`](../../drivers.md#5-matriz-de-priorización) y verificación de criterios de aceptación:

## Resultado por ítem

| Issue | Ítem | Cuadrante matriz (`drivers.md`) | ¿Primario? | Sub-issues | Est. | Real | Estado | Cumple criterios de aceptación |
|---|---|---|---|---:|---:|---:|---|---|
| `#41` | `CU-06` Procesar y reintentar pago de reserva *(arrastre It. 1)* | Atender primero | Sí | `7/7` | 7.00 h | 7.20 h | Terminado (`Done`) | Sí: sub-issues `#187`–`#193` cerrados (`PR #217`–`#219`, `#221`, `#227`–`#229`) y `28/28` escenarios de `spec.md` (`29/29` pruebas incluyendo fallo post-*commit*) validados (`EAC-02`, `EAC-03`, `EAC-04`, `EAC-06`) en [`specs/006-procesar-pago/validacion.md`](../../../specs/006-procesar-pago/validacion.md) |
| `#24` | `CU-07` Procesar confirmación tardía de pago | Atender primero | Sí | `6/6` | 6.80 h | 7.20 h | Terminado (`Done`) | Sí: sub-issues `#194`–`#199` cerrados (`PR #220`, `#222`, `#223`, `#232`, `#234`, `#237`) y `17/17` escenarios validados (`EAC-01`, `EAC-02`, `EAC-03`, `EAC-04`) en [`specs/007-confirmacion-tardia/validacion.md`](../../../specs/007-confirmacion-tardia/validacion.md) |
| `#31` | `CU-08` Emitir y entregar boletas con código QR | Hacer ya | Sí | `6/6` | 5.80 h | 5.80 h | Terminado (`Done`) | Sí: sub-issues `#200`–`#205` cerrados (`PR #224`–`#226`, `#230`, `#231`, `#233`), puente temporal `DT-03` eliminado en `bootstrap.py` y `12/12` escenarios validados (`EAC-02`, `EAC-05`, `EAC-06`) en [`specs/008-emitir-boletas-qr/validacion.md`](../../../specs/008-emitir-boletas-qr/validacion.md) |
| `#26` | `CU-09` Liberar reservas vencidas y cerrar ventas | Atender primero | Sí | `5/5` | 4.20 h | 4.50 h | Terminado (`Done`) | Sí: sub-issues `#206`–`#210` cerrados (`PR #235`, `#239`, `#240`, `#242`, `#243`) y `10/10` escenarios temporales validados (`EAC-03` en `1.85 s`) en [`specs/009-liberar-reservas-cerrar-ventas/validacion.md`](../../../specs/009-liberar-reservas-cerrar-ventas/validacion.md) |
| `#27` | `CU-10` Cancelar evento cultural | Atender primero | Sí | `6/6` | 6.20 h | 6.60 h | Terminado (`Done`) | Sí: sub-issues `#211`–`#216` cerrados (`PR #236`, `#238`, `#244`–`#247`) y `11/11` escenarios validados (`EAC-02`, `EAC-04`) en [`specs/010-cancelar-evento/validacion.md`](../../../specs/010-cancelar-evento/validacion.md) |
| `#155`–`#158` | Acciones de mejora de la Retrospectiva 1 + `QA` (`PR #241`) | Proceso TSPi (`RN-02`) | — | `4/4` | *(reserva)* | 0.80 h | Terminado (`Done`) | Sí: tablero gestionado por Planeación con reparto paralelo (`#155`), `.github/pull_request_template.md` auditado (`#156`), *Daily* escrito en Discussions (`#157`) y specs `007`–`010` + retiro de `DT-03` verificados (`#158`) |

**Calidad arquitectónica y estática al cierre de la Iteración 2:**
- `import-linter`: **`115` archivos y `456` dependencias analizadas — `3/3` contratos cumplidos, `0` violaciones**.
- `ruff check src ../scripts` (incluyendo regla `TID251` contra reloj físico en `core/`): **`0` errores**.
- `mypy --strict src ../scripts`: **`0` errores en `93` archivos fuente Python** (corregidos los `4` avisos preexistentes en `PR #241`).
- `vue-tsc --noEmit` y `npm run build` (`vite build`): **`0` errores (`66` módulos compilados)**.

## Planeación vs. Real y desviaciones ocurridas

### 1. Desempeño por integrante y rol TSPi (Iteración 2)

| Integrante | Rol TSPi en Iteración 2 | Sub-issues (Cerrados / Planeados) | Horas est. CUs | Horas reales CUs | Horas reserva (`QA` / auditoría) | Total real | Sub-issues ejecutados en Git |
|---|---|---:|---:|---:|---:|---:|---|
| `@Kippie01PW` | Líder de equipo | `8 / 8` | 8.00 h | 8.00 h | 0.00 h | 8.00 h | `#187`, `#188` (`CU-06-T01..T02`), `#194`–`#196` (`CU-07-T01..T03`), `#200`–`#202` (`CU-08-T01..T03`) + *Daily* (`#157`) |
| `@JuaanJoH` | Gerente de desarrollo | `8 / 8` | 8.40 h | 9.20 h | 0.30 h | 9.50 h | `#191`, `#192` (`CU-06-T05..T06`), `#197`, `#198` (`CU-07-T04..T05`), `#207`, `#208` (`CU-09-T02..T03`), `#213`, `#214` (`CU-10-T03..T04`) + `#158` |
| `@MaritaCostilla` | Gerente de planeación y Gerente de soporte *(doble asignación)* | `7 / 7` | 7.20 h | 7.40 h | 0.00 h | 7.40 h | `#189`, `#190` (`CU-06-T03..T04`), `#203`, `#204` (`CU-08-T04..T05`), `#206` (`CU-09-T01`), `#211`, `#212` (`CU-10-T01..T02`) + `#155` |
| `@victormanuelvalencia` | Gerente de calidad y proceso | `7 / 7` | 6.40 h | 6.70 h | 0.50 h | 7.20 h | `#193` (`CU-06-T07`), `#199` (`CU-07-T06`), `#205` (`CU-08-T06`), `#209`, `#210` (`CU-09-T04..T05`), `#215`, `#216` (`CU-10-T05..T06`) + `#156` y `PR #241` |
| **Total equipo** | — | **`30 / 30`** | **30.00 h** | **31.30 h** | **0.80 h** | **32.10 h** | **`30` sub-issues cerrados (`78` escenarios de `spec.md` validados)** |

### 2. Consolidado acumulado del proyecto (Iteración 1 + Iteración 2)

| Métrica | Iteración 1 (`v0.1`) | Iteración 2 (`v1.0`) | Total Proyecto |
|---|---:|---:|---:|
| Casos de uso del catálogo (`drivers.md`) en estado `Done` | `5` (`CU-01` a `CU-05`) | `5` (`CU-06` a `CU-10`) | **`10 / 10` (`100%`)** |
| Sub-issues atómicos (`<= 4.00 h`) cerrados con PR en `main` | `33` (`+ 15` tareas `RP-01`–`RP-15`) | `30` (`+ 4` mejoras `#155`–`#158`) | **`63 / 63` sub-issues de CU (`100%`)** |
| Escenarios Gherkin de `spec.md` validados en `validacion.md` | `106 / 106` | `78 / 78` | **`184 / 184` (`100%`)** |
| Horas efectivas planeadas vs. reales en casos de uso | `30.00 h` est. / `23.00 h` real | `30.00 h` est. / `31.30 h` real | **`60.00 h` est. / `54.30 h` real en CUs** |
| Horas de reserva + trabajo arquitectónico/QA | `6.00 h` est. / `13.00 h` real (`RP-01`–`RP-15`) | `6.00 h` est. / `0.80 h` real (`QA`/auditoría) | **`12.00 h` est. / `13.80 h` real** |
| **Esfuerzo total invertido frente a capacidad proyectada** | **`36.00 h` / `36.00 h`** | **`32.10 h` / `36.00 h`** | **`68.10 h` de `72.00 h` proyectadas** |

### 3. Desviaciones ocurridas y gestión aplicada

- **Adherencia del `100%` en responsables y cronograma:** A diferencia de la Iteración 1, el reparto paralelo por capas (`#155`) permitió que los `30` sub-issues fueran implementados exactamente por la persona asignada sin cuellos de botella ni arrastres pendientes, logrando el cierre funcional con **2 días de anticipación** (`09/12/2026`).
- **Desviación positiva de esfuerzo técnico (`+1.30 h` en CUs + `0.80 h` en `QA` = `2.10 h` cubiertas con la reserva de `6.00 h`):**
  1. `CU-06-T04` (`+0.20 h`, `PR #221`): extracción del motor de reglas de simulación (`_reglas_simulacion.py`) para proteger casos borde en ambas pasarelas.
  2. `CU-07-T04` (`+0.40 h`, `PR #232`): serialización por `reserva_id` en emisión de boletas ante confirmaciones tardías concurrentes (`4676bb6`) y aislamiento de semillas en `datos_demo.py` (`bbac2b6`).
  3. `QA` estático (`+0.50 h`, `PR #241`): corrección de `4` errores preexistentes de `mypy --strict` en `boleta.py` y `validar_concurrencia_reservas.py`.
  4. `CU-09-T05` (`+0.30 h`, `PR #243`): validación estricta de zona horaria en `esquemas_demo_reloj.py` (`abec1be`) detectada durante la ejecución de `validacion.md`.
  5. `CU-10-T03` (`+0.40 h`, `PR #244`): retiro de `FOR UPDATE` en `obtener_evento` (`d293383`) para prevenir *deadlocks* frente al orden determinista de bloqueos de `ADR-002`, más `+0.30 h` de auditoría documental pre-`v1.0`.
- **Desviación menor de nomenclatura de ramas:** En `CU-10-T01` (`PR #236`) y `CU-10-T02` (`PR #238`) los nombres de rama omitieron `-t01`/`-t02`, aunque los commits (`[CU-10-T01]` `3cb3379`, `[CU-10-T02]` `4c3e295`) y cierres de sub-issues (`#211`, `#212`) mantuvieron trazabilidad 1:1.

## Demostración

Recorrido funcional completo validado sobre los módulos web de Organizador (`/organizador`) y Comprador (`/cartelera`), API OpenAPI (`/docs`) y semillas de `src/scripts/datos_demo.py`:

- **Pagos, reintentos y modificabilidad de pasarela (`CU-06`, `EAC-02`, `EAC-04`, `EAC-06`):** cobro exacto de `monto_total_cop` (con o sin descuento SIA), confirmación gratuita `0 COP` sin pasarela, reintentos tras `rechazado` manteniendo `expira_en`, bloqueo de doble cobro en `pendiente` verificado con `src/scripts/validar_concurrencia_pagos.py` (`0%` cobros duplicados) e intercambio `PASARELA_PAGO=simulada_a` ↔ `simulada_b` con `0` cambios en `core/`.
- **Emisión y entrega segura de boletas con código QR (`CU-08`, `EAC-02`, `EAC-05`, `EAC-06`):** generación de `1..4` boletas individuales con entropía CSPRNG ≥ 128 bits no consecutiva, imagen `CodigoQR` SVG Base64 visualizada y descargable sin contraseña en `< 2 s`, resiliencia post-*commit* ante fallas de mensajería y conmutación `MENSAJERIA_PROVEEDOR=consola` ↔ `archivo` solo por `.env`.
- **Confirmación tardía e idempotencia (`CU-07`, `EAC-01`, `EAC-03`, `EAC-04`):** confirmación atómica y emisión QR cuando aún hay cupo/vigencia del evento/tope `<= 4`/unicidad SIA, o compensación con reembolso automático sobre la misma pasarela y notificación al comprador (con registro en `bitacora_compensaciones` ante fallas externas), validada bajo concurrencia con `src/scripts/validar_concurrencia_confirmacion_tardia.py`.
- **Liberación de reservas vencidas y cierre automático de ventas (`CU-09`, `EAC-03`):** expiración atómica con `FOR UPDATE SKIP LOCKED` a los 10 minutos (incluso con pago `pendiente`), operación automática con `PlanificadorExpiracion` (`RELOJ_MODO=sistema`) o inmediata desde `DemoRelojBar.vue` (`RELOJ_MODO=controlable`) y cierre de cartelera/reservas/pagos a la hora exacta de inicio en `< 2 min` sin esperas físicas.
- **Cancelación de evento cultural (`CU-10`, `EAC-02`, `EAC-04`):** cancelación de eventos en `borrador` o `publicado` desde el Módulo Web Organizador, retiro inmediato de cartelera, anulación de reservas `vigente`/`confirmada`, reembolsos por pasarela de origen (omitiendo `0 COP` y delegando `pendiente` a `CU-07`) y notificaciones deduplicadas con resumen de compensación.
- **Versión asociada al cierre:** `Release v1.0` en GitHub.

## Estado final del backlog (cierre `v1.0`)

- **Casos de uso de `docs/drivers.md` en `Done`:** **`10 de 10` (`100%`)** — `CU-01` a `CU-05` cerrados en Iteración 1 (`v0.1`) y `CU-06` a `CU-10` cerrados en Iteración 2 (`v1.0`), con sus `63` sub-issues (`<= 4.00 h`) fusionados por Pull Request en `main`.
- **Casos de uso de `docs/drivers.md` pendientes en `Backlog`:** **`0`** (ningún caso de uso del catálogo quedó sin construir).
- **Ítems mantenidos en `Backlog` / descartados fuera del MVP por matriz de priorización (`RN-02`, `RI-04`):**
  - *Cuadrante 4 — Cuestionar o reevaluar (excluidos para proteger el MVP)*: cuentas con contraseña para compradores, lector/escáner QR en puerta, reservas multi-localidad, personalización visual avanzada por evento, adaptadores productivos reales con SIA/bancos/mensajería (`DT-01`) y cola asíncrona externa de reintentos de compensación (`DT-03` parcial / `DT-05`).
  - *Cuadrante 3 — Hacer si sobra tiempo (Backlog opcional post-MVP)*: mejoras estéticas cosméticas no esenciales adicionales a la interfaz validada en `EAC-06`.

## Próximos pasos

- Celebrar y registrar la Retrospectiva de cierre en [`docs/ceremonias/iteracion-02/retrospectiva.md`](retrospectiva.md) (moderada por `@victormanuelvalencia`, Gerente de calidad y proceso).
- Sincronizar [`README.md`](../../../README.md) y [`docs/USO_IA.md`](../../USO_IA.md) con el cierre `v1.0`, cerrar el Milestone `Iteracion 2` y publicar el tag/release **`v1.0`**.

## Evidencia de participación del equipo (Git — Iteración 2)

El reparto paralelo acordado en [`planeacion.md`](planeacion.md) (`#155`) permitió que los 4 integrantes contribuyeran simultáneamente en múltiples casos de uso, revisiones de PR y aseguramiento de calidad:

| Integrante | Rol TSPi (Iteración 2) | Sub-issues y entregables verificables en Git (`main`) |
|---|---|---|
| **Andrei Carro Flores (`@Kippie01PW`)** | Líder de equipo | Dominio, puertos, casos de uso y persistencia/QR de `CU-06` (`T01`–`T02`: `1e86b26`, `54795dd`), `CU-07` (`T01`–`T03`: `4dee42c`, `1f0bb29`, `50aabe2`) y `CU-08` (`T01`–`T03`: `1941206`, `b11d242`, `f11f069`); revisión e integración de las 5 validaciones finales (`PR #229`, `#233`, `#237`, `#243`, `#247`) y cierre documental `v1.0`. |
| **Juan José Hernández Velásquez (`@JuaanJoH`)** | Gerente de desarrollo | Adaptadores HTTP, persistencia transaccional, composición y frontend de `CU-06` (`T05`–`T06`: `dbff480`, `049f2f2`), `CU-07` (`T04`–`T05`: `dca7ada`, `bbac2b6`, `4676bb6`, `5e7b1b0`), `CU-09` (`T02`–`T03`: `a3bf297`, `7362d07`) y `CU-10` (`T03`–`T04`: `6aa07af`, `d293383`, `a6a321c`, `9e7a7ec`, `2383f87`); plantilla PR (`e87f7d9`) y auditoría documental arquitectura/specs (`PR #248`, `bbb7fd0`). |
| **Marita Costilla (`@MaritaCostilla`)** | Gerente de planeación y Gerente de soporte *(doble asignación)* | Especificaciones `CU-07`–`CU-10` (`f79bb2b`, `7a15c77`, `f058498`), acta `iteracion-02/planeacion.md` (`c619906`, `acbdce5`), persistencia y pasarelas simuladas de `CU-06` (`T03`–`T04`: `78388e1`, `b74acb4`, `7b2b543`), mensajería y UI QR de `CU-08` (`T04`–`T05`: `db799d0`, `8e1b353`), y dominio/aplicación de `CU-09` (`T01`: `b7ad3be`) y `CU-10` (`T01`–`T02`: `3cb3379`, `4c3e295`). |
| **Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)** | Gerente de calidad y proceso | `PlanificadorExpiracion` y sincronización de reloj demo (`CU-09-T04`: `5861a62`), UI de cancelación en Módulo Web Organizador (`CU-10-T05`: `b5ab159`), saneamiento global de `mypy --strict` (`PR #241`, `d439658`), validación funcional/arquitectónica de los 5 casos de uso (`CU-06-T07`: `b82a134`, `CU-07-T06`: `da949dc`, `CU-08-T06`: `36fab0a`, `CU-09-T05`: `dde0ff8` + `abec1be`, `CU-10-T06`: `dfe1fc3`) y auditoría de PRs (`PR #186`, `#217`–`#248`). |

## Retroalimentación y hallazgos menores de cierre

| Observación / Hallazgo | Origen | Acción acordada hacia `v1.0` |
|---|---|---|
| Errores preexistentes de `mypy --strict` detectados durante las validaciones de `CU-06`, `CU-07` y `CU-08` (`boleta.py` y `validar_concurrencia_reservas.py`) | Auditoría `CU-06`/`CU-08` (`@victormanuelvalencia`) | **Resuelto en `main`** mediante `PR #241` (`d439658`); `mypy --strict` pasó a `0` errores en `93` archivos |
| Validación estricta de zona horaria en `PUT /api/demo/reloj` detectada durante `CU-09-T05` | Auditoría `CU-09-T05` (`@victormanuelvalencia`) | **Resuelto en `main`** mediante `PR #243` (`abec1be`, `esquemas_demo_reloj.py`, `HTTP 422` ante fecha sin zona horaria) |
| Posible doble notificación si dos webhooks idénticos compiten exactamente en paralelo en la ruta de reembolso de `CU-07` | Observación menor de `CU-07-T06` | Documentada como mejora menor post-MVP (sin impacto en los escenarios aceptados; `clave_idempotencia` ya impide doble reembolso) |
| Sincronización final de `README.md`, actas y vistas documentales previo al etiquetado definitivo `v1.0` | Auditoría documental de cierre (`@Kippie01PW`, `@MaritaCostilla`, `@victormanuelvalencia`) | **Resuelto en `main`** antes de publicar el release definitivo `v1.0` |
