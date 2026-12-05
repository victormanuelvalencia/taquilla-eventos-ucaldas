# Revisión de la iteración 1

Fecha: 04/12/2026

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) y retroalimentación del docente Johnny Alexander Salazar Cardona

Presenta: Juan José Hernández Velásquez (`@JuaanJoH`, líder de equipo en Iteración 1) · Redacción de cierre: `@JuaanJoH` y `@Kippie01PW`

## Objetivo de la iteración

Construir el andamiaje de Arquitectura Hexagonal (`src/backend/src/core/`, PostgreSQL + `psycopg` v3, FastAPI y Vue 3 + TypeScript) y entregar el flujo funcional completo de `CU-01` a `CU-06`: que el organizador registre y publique eventos en cartelera (con localidades inmutables tras publicar) y que el comprador sin contraseña consulte la cartelera, cree una reserva temporal de 10 minutos con 0% de sobreventa y descuento institucional SIA, y procese o reintente su pago sobre dos pasarelas intercambiables por configuración. Al cierre, contar con `validacion.md` por caso de uso completado, verificación estática limpia, consolidación de ADRs/vistas 4+1 y etiqueta `v0.1` en Git.

## Resultado por ítem

| Issue | Ítem | Estado | Cumple criterios de aceptación |
|---|---|---|---|
| `#18` | `CU-01` Registrar y editar evento en borrador | Terminado | Sí: `9/9` sub-issues cerrados (`#46`, `#49`, `#50`, `#60`, `#68`–`#72`) y los `25` escenarios validados en [`specs/001-registrar-evento/validacion.md`](../../../specs/001-registrar-evento/validacion.md) |
| `#19` | `CU-02` Publicar evento en cartelera | Terminado | Sí: `6/6` sub-issues cerrados (`#73`–`#78`) y los `15` escenarios validados en [`specs/002-publicar-evento/validacion.md`](../../../specs/002-publicar-evento/validacion.md) |
| `#20` | `CU-03` Consultar cartelera pública y disponibilidad | Terminado | Sí: `7/7` sub-issues cerrados (`#79`–`#85`) y los `20` escenarios validados (incluyendo `EAC-03` y `EAC-06`) en [`specs/003-consultar-cartelera/validacion.md`](../../../specs/003-consultar-cartelera/validacion.md) |
| `#21` | `CU-04` Crear reserva temporal de boletas *(Primario)* | Terminado | Sí: `6/6` sub-issues cerrados (`#47`, `#48`, `#51`–`#54`) y los `25` escenarios validados (concurrencia `EAC-01`, `EAC-03` y `EAC-06`) en [`specs/004-crear-reserva/validacion.md`](../../../specs/004-crear-reserva/validacion.md) |
| `#22` | `CU-05` Consultar SIA y aplicar descuento institucional | Terminado | Sí: `5/5` sub-issues cerrados (`#55`–`#59`) y los `21` escenarios validados (unicidad concurrente `EAC-01` y `EAC-06`) en [`specs/005-aplicar-descuento-sia/validacion.md`](../../../specs/005-aplicar-descuento-sia/validacion.md) |
| `#41` | `CU-06` Procesar y reintentar pago de reserva *(Primario)* | No terminado | No: `0/7` sub-issues integrados en `main` (`#61`–`#67`); cuenta con `spec.md`, `plan.md` y `tasks.md` listos y pasa a la Iteración 2 |

**Hitos arquitectónicos entregados en la iteración:** consolidación de `ADR-001` a `ADR-007` en estado `Aceptado`, contexto C4 Nivel 1 (`docs/contexto.md`), las 4 vistas (`docs/vistas/01-logica.md` a `04-fisica.md`), los 6 diagramas de secuencia `+1` (`docs/diagramas/secuencias/`), diligenciamiento de `docs/USO_IA.md` (`RP-01` a `RP-15`, issues `#115`–`#129`), reorganización modular en `src/` (`PR #148`) y `0` violaciones de la regla de dependencia hexagonal (`lint-imports`: 3 contratos cumplidos).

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
