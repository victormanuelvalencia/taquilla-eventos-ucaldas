# Retrospectiva de la iteración 1

Fecha: 04/12/2026

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)

Modera: Andrei Carro Flores (`@Kippie01PW`, gerente de calidad y proceso en Iteración 1) · Redacción conjunta: `@Kippie01PW` y `@JuaanJoH`

Formato: Bien, mejorar, acciones

## Datos de la iteración

| Dato | Valor |
|---|---|
| Horas planeadas | `30.00 h` efectivas en casos de uso (`+ 6.00 h` de reserva para imprevistos) |
| Horas reales completadas en casos de uso | `23.00 h` (`CU-01`: `7.00 h`, `CU-02`: `3.00 h`, `CU-03`: `4.00 h`, `CU-04`: `6.00 h`, `CU-05`: `3.00 h`; quedando `7.00 h` de `CU-06` para Iteración 2 y empleando la reserva en `RP-01`–`RP-15`) |
| Ítems terminados | `5 de 6` casos de uso (`33 de 40` sub-issues cerrados en `main`, más `15/15` tareas `RP-01`–`RP-15`) |
| Pull requests revisados en un día hábil | `52 de 53` (`PR #86` a `#153`; únicamente `PR #113` esperó `~46 h` mientras se priorizaba el bloque arquitectónico `RP-01`–`RP-15`) |

## Qué salió bien

- **Respeto estricto de la regla de dependencia hexagonal:** los cinco casos de uso integrados (`CU-01` a `CU-05`) conservaron `0` violaciones en los 3 contratos de `import-linter`, manteniendo `src/backend/src/core/` libre de frameworks y del reloj físico.
- **Reacción rápida y colaborativa ante la retroalimentación arquitectónica:** el equipo dividió en paralelo las 15 tareas de vistas C4/4+1 y secuencias (`RP-01` a `RP-15`) en ramas atómicas sin bloqueos de fusión, dejándolas integradas antes del cierre junto con `CU-04` y `CU-05`.
- **Ritmo ágil de revisión por pares y validación temprana de drivers:** `52 de 53` Pull Requests se revisaron en menos de 24 horas y quedaron demostrados `EAC-01` (cero sobreventa y unicidad SIA concurrente) y `EAC-03` (`RelojControlable`).

## Qué se puede mejorar

- **Desviación en el ejercicio de roles TSPi sobre el backlog y la planeación:** al inicio de la Iteración 1 hubo inconvenientes de coordinación y el Líder de equipo junto con el Gerente de desarrollo asumieron la administración del backlog, cuando correspondía ejercerla directamente desde la Gerencia de planeación.
- **Asignación monolítica de casos de uso completos por integrante:** asignar un caso de uso entero a una sola persona redujo el paralelismo y, sumado a la atención de `RP-01`–`RP-15`, impidió iniciar `CU-06` (`#41`, `7.00 h`), desplazándolo a la Iteración 2.
- **Falta de plantilla de Pull Request y sincronización continua de `README.md`:** no se alcanzó a crear `.github/pull_request_template.md` en el repositorio para verificar uniformemente `Closes #<id>`, linters/entorno local y actualización de `README.md` al cerrar cada caso de uso.
- **Ausencia de registro escrito del *Daily* en GitHub Discussions:** las reuniones diarias sincrónicas por Google Meet no quedaron respaldadas simultáneamente en la pestaña *Discussions* (categoría `Daily`), que además permanecía deshabilitada en la configuración del repositorio.

## Acciones

| Acción | Responsable | Verificación | Issue |
|---|---|---|---|
| Administrar directamente el backlog en GitHub Projects `#4` desde la Gerencia de planeación y repartir los *sub-issues* de cada caso de uso entre varios integrantes para avanzar en paralelo | Marita Costilla (`@MaritaCostilla`, Planeación It. 2) | Acta `iteracion-02/planeacion.md` y tablero con tareas `<= 4.00 h` distribuidas en paralelo por CU y gestionadas por Planeación | `#155` |
| Incorporar `.github/pull_request_template.md` y auditar en cada PR el cumplimiento de `Closes #<id>`, regla de dependencia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`) y sincronización documental (`spec.md`, `tasks.md`, `README.md`) | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`, Calidad It. 2) | Plantilla activa en `main` y lista de chequeo cumplida en el 100% de los PRs de la Iteración 2 | `#156` |
| Habilitar GitHub Discussions (categoría `Daily`) y registrar por escrito las 3 preguntas del seguimiento diario con el tablero actualizado antes de cada reunión | Andrei Carro Flores (`@Kippie01PW`, Líder It. 2) | Pestaña *Discussions* activa y publicaciones diarias de lunes a sábado durante toda la Iteración 2 | `#157` |
| Verificar la alineación previa de `spec.md` y `plan.md` (`CU-07` a `CU-10`) contra ADRs y vistas 4+1, coordinando el cierre conjunto de `CU-06` y `CU-08` para eliminar el puente temporal `DT-03` | Juan José Hernández Velásquez (`@JuaanJoH`, Desarrollo It. 2) | `specs/007` a `010` aprobadas antes de codificar y `CU-06`/`CU-08` integrados sin adaptador puente temporal | `#158` |

Cada acción se registró como issue con la etiqueta `mejora` en el Milestone `Iteracion 2`.

## Seguimiento de acciones anteriores

No aplica: es la primera retrospectiva.
