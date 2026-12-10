# Revisión de la iteración 1

Fecha: 04/12/2026

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) y retroalimentación del docente Johnny Alexander Salazar Cardona

Presenta: Juan José Hernández Velásquez (`@JuaanJoH`, líder de equipo en Iteración 1) · Redacción de cierre: `@JuaanJoH` y `@Kippie01PW`

## Objetivo de la iteración

Construir el andamiaje de Arquitectura Hexagonal (`src/backend/src/core/`, PostgreSQL + `psycopg` v3, FastAPI y Vue 3 + TypeScript) y entregar el flujo funcional completo de `CU-01` a `CU-06`: que el organizador registre y publique eventos en cartelera (con localidades inmutables tras publicar) y que el comprador sin contraseña consulte la cartelera, cree una reserva temporal de 10 minutos con 0% de sobreventa y descuento institucional SIA, y procese o reintente su pago sobre dos pasarelas intercambiables por configuración. Al cierre, contar con `validacion.md` por caso de uso completado, verificación estática limpia, consolidación de ADRs/vistas 4+1 y etiqueta `v0.1` en Git.

## Capacidad del equipo e ítems seleccionados según la matriz de priorización

Capacidad proyectada según [`docs/equipo/normas.md`](../../equipo/normas.md) para los 4 integrantes bajo roles TSPi de Iteración 1 ([`docs/equipo/roles.md`](../../equipo/roles.md)):

| Concepto | Horas planeadas | Horas reales ejecutadas | Observación |
|---|---:|---:|---|
| Capacidad efectiva comprometida en casos de uso | 30.00 h | 23.00 h | `5 de 6` CUs completados (`33/40` sub-issues `<= 4.00 h`); `CU-06` (`7.00 h`) pasa a Iteración 2 |
| Reserva para imprevistos (16.7%) + horas reasignadas a arquitectura | 6.00 h | 13.00 h | Empleadas en las `15` tareas emergentes `RP-01`–`RP-15` (`#115`–`#129`) y migración a `src/` (`PR #148`) |
| **Capacidad total de la iteración (1 semana)** | **36.00 h** | **36.00 h** | **100% de la capacidad total invertida sin horas ociosas** |

Selección de ítems conforme a la matriz de priorización de [`docs/drivers.md`](../../drivers.md#5-matriz-de-priorización) y resultado frente a criterios de aceptación:

## Resultado por ítem

| Issue | Ítem | Cuadrante matriz (`drivers.md`) | ¿Primario? | Sub-issues | Est. | Real | Estado | Cumple criterios de aceptación |
|---|---|---|---|---:|---:|---:|---|---|
| `#18` | `CU-01` Registrar y editar evento en borrador | Hacer ya | No | `9/9` | 7.00 h | 7.00 h | Terminado (`Done`) | Sí: sub-issues `#46`, `#49`, `#50`, `#60`, `#68`–`#72` cerrados y `25/25` escenarios validados en [`specs/001-registrar-evento/validacion.md`](../../../specs/001-registrar-evento/validacion.md) |
| `#19` | `CU-02` Publicar evento en cartelera | Hacer ya | No | `6/6` | 3.00 h | 3.00 h | Terminado (`Done`) | Sí: sub-issues `#73`–`#78` cerrados y `15/15` escenarios validados en [`specs/002-publicar-evento/validacion.md`](../../../specs/002-publicar-evento/validacion.md) |
| `#20` | `CU-03` Consultar cartelera pública y disponibilidad | Hacer ya | No | `7/7` | 4.00 h | 4.00 h | Terminado (`Done`) | Sí: sub-issues `#79`–`#85` cerrados y `20/20` escenarios validados (`EAC-03`, `EAC-06`) en [`specs/003-consultar-cartelera/validacion.md`](../../../specs/003-consultar-cartelera/validacion.md) |
| `#21` | `CU-04` Crear reserva temporal de boletas | Atender primero | Sí | `6/6` | 6.00 h | 6.00 h | Terminado (`Done`) | Sí: sub-issues `#47`, `#48`, `#51`–`#54` cerrados y `25/25` escenarios validados (`EAC-01`, `EAC-03`, `EAC-06`) en [`specs/004-crear-reserva/validacion.md`](../../../specs/004-crear-reserva/validacion.md) |
| `#22` | `CU-05` Consultar SIA y aplicar descuento institucional | Hacer ya | No | `5/5` | 3.00 h | 3.00 h | Terminado (`Done`) | Sí: sub-issues `#55`–`#59` cerrados y `21/21` escenarios validados (`EAC-01`, `EAC-06`) en [`specs/005-aplicar-descuento-sia/validacion.md`](../../../specs/005-aplicar-descuento-sia/validacion.md) |
| `#41` | `CU-06` Procesar y reintentar pago de reserva | Atender primero | Sí | `0/7` | 7.00 h | 0.00 h | No terminado *(arrastre It. 2)* | No: `0/7` sub-issues integrados en `main` (`#61`–`#67`); cuenta con `spec.md`, `plan.md` y `tasks.md` aprobados y pasa a la Iteración 2 (`#187`–`#193`) |
| `#115`–`#129` | `RP-01` a `RP-15` Consolidación C4, 4+1, secuencias `+1`, ADRs, `USO_IA.md` y `src/` | Habilitantes `RT-01`..`RT-07` | — | `15/15` | 6.00 h *(reserva)* | 13.00 h | Terminado (`Done`) | Sí: `PR #130`–`#145` y `PR #148` fusionados con `0` violaciones hexagonales (`lint-imports`: 3/3 contratos) |

**En Backlog para la Iteración 2 (según matriz de priorización):** `#41` `CU-06` *(Atender primero, arrastre)*, `#24` `CU-07` *(Atender primero)*, `#31` `CU-08` *(Hacer ya)*, `#26` `CU-09` *(Atender primero)* y `#27` `CU-10` *(Atender primero)*.

## Planeación vs. Real y desviaciones ocurridas

### Desempeño por integrante y rol TSPi

| Integrante | Rol TSPi en Iteración 1 | CUs planeados | Horas est. CUs | Horas reales CUs | Horas reserva / `RP` | Total real | Sub-issues ejecutados en Git |
|---|---|---|---:|---:|---:|---:|---|
| `@victormanuelvalencia` | Gerente de desarrollo y Gerente de soporte *(doble asignación)* | `CU-01` | 7.00 h | 7.00 h | 2.00 h | 9.00 h | `9` (`CU-01-T01`..`T09`) + ADRs, alineación de vistas (`PR #137`) y estructura `src/` (`PR #148`) |
| `@JuaanJoH` | Líder de equipo | `CU-03`, `CU-04` | 10.00 h | 7.25 h | 3.25 h | 10.50 h | `10` (`CU-03-T01`..`T07`, `CU-04-T02`..`T04`) + `RP-01`..`RP-04` (`PR #130`–`#133`) y actas |
| `@MaritaCostilla` | Gerente de planeación | `CU-02`, `CU-05` | 6.00 h | 5.75 h | 3.75 h | 9.50 h | `9` (`CU-02-T01`..`T06`, `CU-04-T01`, `T05`, `T06`) + `RP-05`, `07`, `09`, `11`, `13`, `15` |
| `@Kippie01PW` | Gerente de calidad y proceso | `CU-06` | 7.00 h | 3.00 h | 4.00 h | 7.00 h | `5` (`CU-05-T01`..`T05`) + `RP-06`, `08`, `10`, `12`, `14` y auditoría de PRs |
| **Total equipo** | — | **6 CUs** | **30.00 h** | **23.00 h** | **13.00 h** | **36.00 h** | **`33` sub-issues de CUs (`106` escenarios validados) + `15` tareas `RP`** |

### Desviaciones registradas y gestión aplicada

- **Desviación de alcance funcional (`-7.00 h` en `CU-06` compensadas con `+7.00 h` en arquitectura `RP-01`–`RP-15`):** Para atender de inmediato la retroalimentación del docente sobre vistas C4/4+1 y secuencias `+1`, el equipo utilizó las `6.00 h` de reserva más `7.00 h` liberadas al diferir `CU-06` a la Iteración 2, cerrando el 100% de la arquitectura documental antes del tag `v0.1`.
- **Redistribución táctica de subtareas entre integrantes:** La asignación monolítica inicial de un caso de uso completo por integrante generó riesgo de cuello de botella en `CU-04` (`@JuaanJoH`, `10.00 h`). Se activó la redistribución prevista en `planeacion.md` (`@MaritaCostilla` cerró `CU-04-T01`, `T05` y `T06`; `@Kippie01PW` cerró `CU-05-T01`..`T05`), adoptando para la Iteración 2 el reparto paralelo obligatorio de sub-issues por caso de uso (`#155`).
- **Desviaciones de proceso TSPi y control de calidad:** (1) El backlog fue operado inicialmente por Líder y Desarrollo en vez de Planeación (`#155`); (2) `52/53` PRs se revisaron en `< 24 h`, salvo `PR #113` (`CU-04-T04`, `~46 h`, cuyo commit `4c350a8` citó `PR #52` en vez del sub-issue `#52`) por falta de plantilla de PR (`#156`); y (3) el *Daily* sincrónico no quedó escrito en GitHub Discussions (`#157`).
**Hitos arquitectónicos entregados en la iteración:** aceptación formal del estilo arquitectónico hexagonal ([`ADR-001`](../../adr/ADR-001-estilo-arquitectonico.md), aceptado el `01/12/2026` tras la evaluación comparativa frente a Clean Architecture) junto con la consolidación de [`ADR-002`](../../adr/ADR-002-persistencia-relacional-y-bloqueos.md) a [`ADR-007`](../../adr/ADR-007-stack-tecnologico.md) en estado `Aceptado` (`PR #95`, commit `59770fd`); contexto C4 Nivel 1 (`docs/contexto.md`); las 4 vistas arquitectónicas (`docs/vistas/01-logica.md` a `04-fisica.md`); los 6 diagramas de secuencia `+1` (`docs/diagramas/secuencias/`); diligenciamiento de `docs/USO_IA.md` (`RP-01` a `RP-15`, issues `#115`–`#129`); reorganización modular en `src/` (`PR #148`); y `0` violaciones de la regla de dependencia hexagonal (`lint-imports`: 3 contratos cumplidos, 0 rotos).

## Evidencia de participación del equipo (Git — Iteración 1)

Todos los integrantes participaron activamente en código, arquitectura, validación y revisión por pares durante la Iteración 1 (incluyendo la redistribución operativa de `CU-04` y `CU-05` para cerrar el incremento `v0.1` sin cuellos de botella):

| Integrante | Rol TSPi (Iteración 1) | Entregables principales verificables en Git |
|---|---|---|
| **Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)** | Gerente de desarrollo y Gerente de soporte *(doble asignación)* | Implementación y validación completa de `CU-01` (`T01`–`T09`, `671e4b5`–`03a8fcb`), aceptación formal de `ADR-001`–`ADR-007` (`59770fd`), reorganización en `src/` (`9a94f64`), ajustes de revisión en diagramas (`9742c3a`, `0b7d4f7`, `914e19a`) y actualización de `USO_IA.md` (`68d1b75`). |
| **Marita Costilla (`@MaritaCostilla`)** | Gerente de planeación | Implementación y validación completa de `CU-02` (`T01`–`T06`, `b77a8d1`–`aa850be`), apoyo en `CU-04` (`T01` dominio `3b1423a`, `T05` frontend `e514a43`, `T06` validación `73ee822`) y artefactos `RP-05`, `RP-07`, `RP-09`, `RP-11`, `RP-13`, `RP-15` (`9533a96`–`a30564c`). |
| **Juan José Hernández Velásquez (`@JuaanJoH`)** | Líder de equipo | Implementación y validación completa de `CU-03` (`T01`–`T07`, `3de4d95`–`e516e4f`), núcleo/persistencia/HTTP de `CU-04` (`T02`–`T04`, `f71d87a`–`7936a80`), vistas `RP-01`–`RP-04` (`8e6e0c4`–`1666f1d`) y actas de ceremonias (`planeacion.md`, `revision.md`, `retrospectiva.md`). |
| **Andrei Carro Flores (`@Kippie01PW`)** | Gerente de calidad y proceso | Implementación y validación completa de `CU-05` (`T01`–`T05`, `6e27627`–`79bc94f`), artefactos `RP-06`, `RP-08`, `RP-10`, `RP-12`, `RP-14` (`22ce1ca`–`8dec017`), moderación de retrospectiva (`3d6436c`) y revisión/integración de Pull Requests (`PR #87`–`#153`). |

## Demostración

Escenarios validados sobre los módulos web de Organizador (`/organizador`) y Comprador (`/cartelera`), API FastAPI (`/docs`) y semillas de `src/scripts/datos_demo.py`:

- **Registro y publicación de eventos (`CU-01`, `CU-02`):** creación y edición de eventos en `borrador` con localidades pagadas y gratuitas (`0 COP`), publicación en cartelera y verificación del bloqueo de inmutabilidad sobre datos generales y localidades tras publicar.
- **Cartelera pública y control temporal determinista (`CU-03`, `EAC-03`, `EAC-06`):** consulta sin contraseña en orden cronológico, filtros por búsqueda/fecha y avance del tiempo con `RelojControlable` (`/api/demo/reloj` y `DemoRelojBar.vue`) evidenciando liberación automática de cupos a los 10 minutos y ocultamiento a la hora exacta de inicio.
- **Reserva temporal sin contraseña y descuento institucional SIA (`CU-04`, `CU-05`):** reserva de 1 a 4 boletas con control del tope acumulado de 4 boletas por comprador/evento, aplicación automática de descuento vía `SIASimulado` (`50%` estudiante, `30%` egresado, `50%` doble vínculo en máximo 1 boleta con redondeo bancario `ROUND_HALF_EVEN`) y respaldo con advertencia explícita ante indisponibilidad simulada del SIA (`SIA_SIMULAR_FALLA=true`).
- **Integridad bajo concurrencia (`EAC-01`):** ejecución de `src/scripts/validar_concurrencia_reservas.py` comprobando `0%` de sobreventa sobre últimos cupos disponibles, tope por comprador y aplicación única del descuento SIA ante solicitudes simultáneas.
- **Versión asociada al cierre:** `release v0.1` en GitHub (tras integrar las actas de cierre de la Iteración 1 en `main`).

## Retroalimentación recibida

| Comentario | Quién | Acción |
|---|---|---|
| Completar formalmente el contexto C4, las vistas 4+1 (`01` a `04`), los diagramas de secuencia de los casos de uso primarios y su trazabilidad hacia `drivers.md`, ADRs y `arquitectura.md` | Docente | Atendido al cierre de la Iteración 1 mediante las 15 tareas arquitectónicas `RP-01` a `RP-15` (issues `#115`–`#129`, integrados en `PR #130`–`#145`) |
| Mejorar la gestión de la planeación y respetar estrictamente los roles TSPi, dado que el Líder de equipo y el Gerente de desarrollo asumieron el manejo del backlog que correspondía a la Gerente de planeación, además de evitar cuellos de botella por concentración de carga | Docente | Nuevo issue `#155` (`mejora`) en el backlog de la Iteración 2, rotación formal de roles TSPi y reparto en paralelo de sub-issues por caso de uso entre varios integrantes |

## Cambios al backlog

- **Ítems cerrados en la Iteración 1 (Milestone `Iteracion 1`):** `#18` (`CU-01`), `#19` (`CU-02`), `#20` (`CU-03`), `#21` (`CU-04`), `#22` (`CU-05`) y los issues arquitectónicos `#115`–`#129` (`RP-01` a `RP-15`).
- **Ítem no terminado que pasa a la Iteración 2:** `#41` (`CU-06` Procesar y reintentar pago de reserva, `7.00 h`, sub-issues `#61`–`#67`), que se ejecutará repartido entre varios integrantes e integrado con `#31` (`CU-08`) para eliminar el puente temporal `DT-03`.
- **Ítems nuevos de mejora para la Iteración 2:** `#155`, `#156`, `#157` y `#158` (etiqueta `mejora`, derivados de [`retrospectiva.md`](retrospectiva.md)), junto con los casos de uso de la Iteración 2: `#24` (`CU-07`), `#31` (`CU-08`), `#26` (`CU-09`) y `#27` (`CU-10`).

## Próximos pasos

- Retrospectiva de la Iteración 1: registrada en [`retrospectiva.md`](retrospectiva.md).
- Publicación del tag/release `v0.1` y cierre del Milestone `Iteracion 1` tras fusionar el PR de cierre documental.
- Rotación de roles TSPi y Planeación de la Iteración 2: sábado 05/12/2026 (`docs/ceremonias/iteracion-02/planeacion.md`).
