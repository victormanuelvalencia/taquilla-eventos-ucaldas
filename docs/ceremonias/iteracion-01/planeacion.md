# Planeación de la iteración 1

Fecha: 30/11/2026 · Duración de la iteración: 28/11/2026 a 04/12/2026 (1 semana, 6 días hábiles sin domingo)

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)

Modera: Juan José Hernández Velásquez (`@JuaanJoH`, líder de equipo) · Redacción conjunta: `@JuaanJoH` y `@MaritaCostilla` (gerente de planeación, `#9`)

## Objetivo de la iteración

Construir el andamiaje de Arquitectura Hexagonal (`src/backend/src/core/`, PostgreSQL + `psycopg` v3, FastAPI y Vue 3 + TypeScript) y entregar el flujo funcional completo de `CU-01` a `CU-06`: que el organizador registre y publique eventos en cartelera (con localidades inmutables tras publicar) y que el comprador sin contraseña consulte la cartelera, cree una reserva temporal de 10 minutos con 0% de sobreventa y descuento institucional SIA, y procese o reintente su pago sobre dos pasarelas intercambiables por configuración. Al cierre (04/12/2026), cada caso de uso contará con su `validacion.md`, verificación estática limpia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), consolidación de ADRs/vistas pendientes y etiqueta `v0.1` en Git.

## Capacidad del equipo

El proyecto se organiza en Semana 0 más 2 iteraciones de 1 semana. Según [`docs/equipo/normas.md`](../../equipo/normas.md), se proyectan **36 horas por iteración** (~2 h diarias por integrante de lunes a sábado, con domingos de descanso):

| Concepto | Proyecto (2 iteraciones) | Iteración 1 (1 semana) |
|---|---:|---:|
| Horas totales proyectadas | 72.00 h | 36.00 h |
| Reserva para imprevistos (16.7%) | 12.00 h | 6.00 h |
| **Capacidad efectiva de desarrollo** | **60.00 h** | **30.00 h** |

Distribución de carga comprometida en GitHub Projects `#4` (roles TSPi según [`docs/equipo/roles.md`](../../equipo/roles.md)):

| Integrante | Rol TSPi en Iteración 1 | Casos de uso | Sub-issues | Carga |
|---|---|---|---:|---:|
| `@victormanuelvalencia` | Gerente de desarrollo y Gerente de soporte *(doble asignación)* | `CU-01` | 9 | 7.00 h |
| `@MaritaCostilla` | Gerente de planeación | `CU-02` + `CU-05` | 11 | 6.00 h |
| `@JuaanJoH` | Líder de equipo | `CU-03` + `CU-04` | 13 | 10.00 h |
| `@Kippie01PW` | Gerente de calidad y proceso | `CU-06` | 7 | 7.00 h |
| **Total** | — | **6 CUs** | **40** | **30.00 h** |

> Dado que `@JuaanJoH` concentra `10.00 h` efectivas además de sus funciones de coordinación y actas, algunos de sus *sub-issues* podrán redistribuirse entre otros integrantes (apoyándose en el seguimiento diario de 8:00–9:00 p. m. y la reserva de `6.00 h`) si surgen problemas con los tiempos.

## Ítems seleccionados

El orden sigue la matriz de priorización y cadena de dependencias de [`docs/drivers.md`](../../drivers.md): los habilitantes de *Hacer ya* (`CU-01`, `CU-02`, `CU-03`, `CU-05`) junto con los casos de uso primarios de *Atender primero* (`CU-04` y `CU-06`), regidos por `RT-01`–`RT-07`, `RN-01`–`RN-02`, `PA-01`–`PA-06`, `EAC-01`–`EAC-04` y `EAC-06`. Las estimaciones consideran desarrollo con SDD y apoyo de IA a partir de cada `spec.md`, `plan.md` y `tasks.md`.

| Issue | Ítem | Origen | Cuadrante matriz (`drivers.md`) | ¿Primario? | Sub-issues | Responsable | Estimación |
|---|---|---|---|---|---:|---|---:|
| `#18` | `CU-01` Registrar y editar evento en borrador | `specs/001-registrar-evento` | Hacer ya *(Alta imp. / Baja dif.)* | No | 9 | `@victormanuelvalencia` | 7.00 h |
| `#19` | `CU-02` Publicar evento en cartelera | `specs/002-publicar-evento` | Hacer ya *(Alta imp. / Baja dif.)* | No | 6 | `@MaritaCostilla` | 3.00 h |
| `#20` | `CU-03` Consultar cartelera pública y disponibilidad | `specs/003-consultar-cartelera` | Hacer ya *(Alta imp. / Baja dif.)* | No | 7 | `@JuaanJoH` | 4.00 h |
| `#21` | `CU-04` Crear reserva temporal de boletas | `specs/004-crear-reserva` | Atender primero *(Alta imp. / Alta dif.)* | Sí | 6 | `@JuaanJoH` | 6.00 h |
| `#22` | `CU-05` Consultar SIA y aplicar descuento institucional | `specs/005-aplicar-descuento-sia` | Hacer ya *(Alta imp. / Baja dif.)* | No | 5 | `@MaritaCostilla` | 3.00 h |
| `#41` | `CU-06` Procesar y reintentar pago de reserva | `specs/006-procesar-pago` | Atender primero *(Alta imp. / Alta dif.)* | Sí | 7 | `@Kippie01PW` | 7.00 h |
| | **Total planeado** | | | | **40** | | **30.00 h de 30.00 h efectivas** |

No entran en esta iteración (quedan en `Backlog` para la Iteración 2): `#24` `CU-07` Procesar confirmación tardía de pago, `#31` `CU-08` Emitir y entregar boletas con código QR, `#26` `CU-09` Liberar reservas vencidas y cerrar ventas y `#27` `CU-10` Cancelar evento cultural.

**Hitos arquitectónicos y de entrega (sin duplicar las `30.00 h` de *sub-issues*):** `@victormanuelvalencia` actualiza `ADR-002`–`ADR-007` a `Aceptado` al inicio y consolida `ADR-001` tras la clase de arquitectura hexagonal en [`docs/arquitectura.md`](../../arquitectura.md); coordina las vistas pendientes en `docs/vistas/` (`contexto.puml`, `02-procesos.puml`, `04-fisica.puml` y secuencias de `CU-04`/`CU-06`); y publica el tag **`v0.1`** al cierre del 04/12/2026 junto con las actas de revisión y retrospectiva.

## Tareas

Las 40 tareas (`#46`–`#85`) corresponden 1:1 con el `tasks.md` de cada especificación, duran máximo `1.50 h` (≤ 4 h) y ya tienen sus `assignees` sincronizados en GitHub Projects `#4`.

| Tarea | Issue | Tareas de la spec | Responsable | Estimación |
|---|---|---|---|---:|
| `[CU-01-T01]` Definir entidades e invariantes de dominio para eventos en borrador | `#46` | `001` T01 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T02]` Crear puertos y caso de uso RegistrarEvento en el núcleo | `#49` | `001` T02 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T03]` Configurar entorno Docker PostgreSQL, migración inicial y herramientas del backend | `#50` | `001` T03 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T04]` Implementar adaptador de persistencia RepositorioEventosPostgres | `#60` | `001` T04 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T05]` Implementar adaptador HTTP AdaptadorWebOrganizador y DTOs OpenAPI | `#68` | `001` T05 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T06]` Implementar Composition Root, script de datos demo y guía de arranque | `#69` | `001` T06 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T07]` Crear andamiaje base de Frontend Vue 3, enrutador y cliente OpenAPI | `#70` | `001` T07 | `@victormanuelvalencia` | 0.75 h |
| `[CU-01-T08]` Implementar Módulo Web Organizador para eventos y localidades | `#71` | `001` T08 | `@victormanuelvalencia` | 1.25 h |
| `[CU-01-T09]` Ejecutar validación funcional y arquitectónica de CU-01 | `#72` | `001` T09 | `@victormanuelvalencia` | 0.50 h |
| `[CU-02-T01]` Implementar método publicar() e invariantes de publicación en el dominio | `#73` | `002` T01 | `@MaritaCostilla` | 0.50 h |
| `[CU-02-T02]` Definir PublicarEventoPort e implementar caso de uso PublicarEvento | `#74` | `002` T02 | `@MaritaCostilla` | 0.50 h |
| `[CU-02-T03]` Soportar persistencia transaccional de publicación en RepositorioEventosPostgres | `#75` | `002` T03 | `@MaritaCostilla` | 0.50 h |
| `[CU-02-T04]` Exponer endpoint de publicación en AdaptadorWebOrganizador, composición y datos demo | `#76` | `002` T04 | `@MaritaCostilla` | 0.50 h |
| `[CU-02-T05]` Integrar acción de publicar evento y bloqueo visual en Módulo Web Organizador | `#77` | `002` T05 | `@MaritaCostilla` | 0.50 h |
| `[CU-02-T06]` Ejecutar validación funcional y arquitectónica de CU-02 | `#78` | `002` T06 | `@MaritaCostilla` | 0.50 h |
| `[CU-03-T01]` Implementar reglas de cartelera y cálculo de cupo disponible en el dominio | `#79` | `003` T01 | `@JuaanJoH` | 0.50 h |
| `[CU-03-T02]` Definir puertos de cartelera/reloj e implementar caso de uso ConsultarCartelera | `#80` | `003` T02 | `@JuaanJoH` | 0.50 h |
| `[CU-03-T03]` Crear migración de reservas/pagos/boletas e implementar repositorios PostgreSQL de lectura | `#81` | `003` T03 | `@JuaanJoH` | 0.75 h |
| `[CU-03-T04]` Implementar adaptadores de tiempo (RelojSistema, RelojControlable) y AdaptadorDemoReloj | `#82` | `003` T04 | `@JuaanJoH` | 0.50 h |
| `[CU-03-T05]` Implementar AdaptadorWebComprador, composición en bootstrap.py y datos demo de cartelera | `#83` | `003` T05 | `@JuaanJoH` | 0.50 h |
| `[CU-03-T06]` Implementar Módulo Web Comprador (cartelera, filtros, detalle y panel reloj demo) | `#84` | `003` T06 | `@JuaanJoH` | 0.75 h |
| `[CU-03-T07]` Ejecutar validación funcional y arquitectónica de CU-03 | `#85` | `003` T07 | `@JuaanJoH` | 0.50 h |
| `[CU-04-T01]` Implementar entidades e invariantes de comprador y reserva temporal en el dominio | `#47` | `004` T01 | `@JuaanJoH` | 1.00 h |
| `[CU-04-T02]` Definir puertos de reserva/transacciones e implementar caso de uso CrearReserva | `#48` | `004` T02 | `@JuaanJoH` | 1.00 h |
| `[CU-04-T03]` Crear migración de restricciones e implementar GestorTransaccionesPostgres y repositorios transaccionales | `#51` | `004` T03 | `@JuaanJoH` | 1.50 h |
| `[CU-04-T04]` Exponer creación de reservas en AdaptadorWebComprador, ensamblar bootstrap.py y ampliar datos demo | `#52` | `004` T04 | `@JuaanJoH` | 0.75 h |
| `[CU-04-T05]` Implementar flujo de reserva sin contraseña en el Módulo Web Comprador | `#53` | `004` T05 | `@JuaanJoH` | 1.00 h |
| `[CU-04-T06]` Ejecutar validación funcional, de concurrencia (EAC-01) y temporal (EAC-03) de CU-04 | `#54` | `004` T06 | `@JuaanJoH` | 0.75 h |
| `[CU-05-T01]` Implementar objeto de valor EstadoVinculacionSIA y redondeo bancario del descuento en el dominio | `#55` | `005` T01 | `@MaritaCostilla` | 0.50 h |
| `[CU-05-T02]` Definir ServicioSIA y ConsultarDescuentoSIAPort, implementar ConsultarDescuentoSIA e integrarlo en CrearReserva | `#56` | `005` T02 | `@MaritaCostilla` | 1.00 h |
| `[CU-05-T03]` Implementar SIASimulado, consultas SQL de ocupación SIA, composición y datos demo SIA | `#57` | `005` T03 | `@MaritaCostilla` | 0.50 h |
| `[CU-05-T04]` Exponer detalle de descuento y advertencia SIA en AdaptadorWebComprador y Módulo Web Comprador | `#58` | `005` T04 | `@MaritaCostilla` | 0.50 h |
| `[CU-05-T05]` Ejecutar validación funcional, de concurrencia (EAC-01) y arquitectónica de CU-05 | `#59` | `005` T05 | `@MaritaCostilla` | 0.50 h |
| `[CU-06-T01]` Implementar máquina de estados de Pago, confirmación en Reserva y excepciones de pago en el dominio | `#61` | `006` T01 | `@Kippie01PW` | 1.00 h |
| `[CU-06-T02]` Definir puertos puros de pago/pasarela/emisión e implementar caso de uso ProcesarPago con emisión post-commit | `#62` | `006` T02 | `@Kippie01PW` | 1.50 h |
| `[CU-06-T03]` Crear migración de índices de pagos e implementar RepositorioPagosPostgres y actualización transaccional de reservas | `#63` | `006` T03 | `@Kippie01PW` | 1.00 h |
| `[CU-06-T04]` Implementar dos adaptadores intercambiables de PasarelaPago (PasarelaSimuladaA y PasarelaSimuladaB) | `#64` | `006` T04 | `@Kippie01PW` | 1.00 h |
| `[CU-06-T05]` Exponer endpoints de pago en AdaptadorWebComprador, ensamblar bootstrap.py y ampliar datos demo | `#65` | `006` T05 | `@Kippie01PW` | 0.75 h |
| `[CU-06-T06]` Implementar flujo de pago, confirmación gratuita, reintento y consulta de estado en el Módulo Web Comprador | `#66` | `006` T06 | `@Kippie01PW` | 1.00 h |
| `[CU-06-T07]` Ejecutar validación funcional, de concurrencia (EAC-04), modificabilidad (EAC-02) y temporal (EAC-03) de CU-06 | `#67` | `006` T07 | `@Kippie01PW` | 0.75 h |

## Riesgos identificados

| Riesgo | Acción | Responsable |
|---|---|---|
| Violación de la regla de dependencia hexagonal (`RI-01`) | Ejecutar `lint-imports` y `ruff` en cada tarea y validar todos los PRs | `@Kippie01PW` |
| Condiciones de carrera en reservas o pagos (`RI-02`) | Aplicar `pg_advisory_xact_lock` + `SELECT ... FOR UPDATE` (`ADR-002`) y scripts de concurrencia | `@JuaanJoH` / `@Kippie01PW` |
| Concentración de carga en `@JuaanJoH` (`10.00 h` + liderazgo) y ruta crítica `CU-01` (`RI-04`) | Priorizar `CU-01-T01`..`T03`; si hay riesgo de retraso (aviso ≥ 24 h), redistribuir *sub-issues* y usar reserva de `6.00 h` | `@MaritaCostilla` / `@JuaanJoH` |
| Ajuste estructural al consolidar `ADR-001` a `Aceptado` (`RI-05`) | Mantener `core/` aislado detrás de puertos para acotar cambios a adaptadores | `@victormanuelvalencia` |
| Desfase documental en `specs/`, ADRs y vistas pendientes (`RI-03 / DT-04`) | Actualizar `spec.md` en el mismo commit; consolidar ADRs y vistas pendientes según hitos de Iteración 1 | `@victormanuelvalencia` |
| Dependencia temporal de `CU-06` hacia `EmitirYEntregarBoletasPort` (`DT-03`) | Inyectar adaptador puente temporal en `bootstrap.py` post-*commit* hasta implementar `CU-08` en Iteración 2 | `@Kippie01PW` |

> La deuda técnica restante (`DT-01`, `DT-02`, `DT-05`) permanece aceptada y trazada en [`docs/arquitectura.md`](../../arquitectura.md#9-riesgos-y-deuda-técnica).

## Compromiso

Todos los integrantes revisaron el plan, los roles TSPi vigentes (con doble asignación de Gerente de soporte en `@victormanuelvalencia` y rotación prevista el 05/12/2026) y están de acuerdo con él.

---

## Seguimiento de cierre: Planeación vs. Real (Iteración 1)

Consolidado auditado por la Gerencia de planeación al cierre de la Iteración 1 (`04/12/2026`, integrado en `PR #159`), cruzando [`revision.md`](revision.md), [`retrospectiva.md`](retrospectiva.md) y el historial de commits en `main`:

### 1. Horas estimadas vs. horas reales por ítem

| Issue | Ítem / Bloque | Cuadrante matriz (`drivers.md`) | Sub-issues (Cerrados / Planeados) | Horas estimadas | Horas reales | Variación | Estado al cierre It. 1 |
|---|---|---|---:|---:|---:|---:|---|
| `#18` | `CU-01` Registrar y editar evento en borrador | Hacer ya | `9 / 9` (`#46`, `#49`, `#50`, `#60`, `#68`–`#72`) | 7.00 h | 7.00 h | 0.00 h | `Done` (`PR #87`–`#89`, `#91`, `#93`, `#94`, `#97`, `#99`, `#101`) |
| `#19` | `CU-02` Publicar evento en cartelera | Hacer ya | `6 / 6` (`#73`–`#78`) | 3.00 h | 3.00 h | 0.00 h | `Done` (`PR #96`, `#98`, `#100`, `#104`–`#106`) |
| `#20` | `CU-03` Consultar cartelera pública y disponibilidad | Hacer ya | `7 / 7` (`#79`–`#85`) | 4.00 h | 4.00 h | 0.00 h | `Done` (`PR #90`, `#92`, `#102`, `#103`, `#108`–`#110`) |
| `#21` | `CU-04` Crear reserva temporal de boletas *(Primario)* | Atender primero | `6 / 6` (`#47`, `#48`, `#51`–`#54`) | 6.00 h | 6.00 h | 0.00 h | `Done` (`PR #107`, `#111`–`#113`, `#146`, `#147`) |
| `#22` | `CU-05` Consultar SIA y aplicar descuento institucional | Hacer ya | `5 / 5` (`#55`–`#59`) | 3.00 h | 3.00 h | 0.00 h | `Done` (`PR #149`–`#153`) |
| `#41` | `CU-06` Procesar y reintentar pago de reserva *(Primario)* | Atender primero | `0 / 7` (`#61`–`#67`) | 7.00 h | 0.00 h | -7.00 h | **Arrastre a Iteración 2** (re-planificado en `#187`–`#193`) |
| | **Subtotal casos de uso** | | **`33 / 40`** | **30.00 h** | **23.00 h** | **-7.00 h** | **`5 / 6` CUs terminados** |
| `#115`–`#129` | Bloque arquitectónico emergente `RP-01` a `RP-15` (contexto C4, vistas 4+1, 6 secuencias `+1`, ADRs, `USO_IA.md`) + reorganización `src/` | Restricciones `RT-01`..`RT-07` / `RN-02` | `15 / 15` (`RP-01`–`RP-15`) | 6.00 h *(reserva)* | 13.00 h | +7.00 h | `Done` (`PR #130`–`#145`, `PR #148`) |
| | **Total global Iteración 1 (capacidad total `36.00 h`)** | | **`48` tareas cerradas** | **36.00 h** | **36.00 h** | **0.00 h** | **Milestone `Iteracion 1` / `v0.1`** |

### 2. Capacidad planeada vs. esfuerzo real por integrante

| Integrante | Rol TSPi en Iteración 1 | Horas est. CUs | Horas reales CUs | Horas reserva / `RP-01`–`RP-15` | Total real | Ejecución real verificada en Git |
|---|---|---:|---:|---:|---:|---|
| `@victormanuelvalencia` | Gerente de desarrollo y Gerente de soporte *(doble asignación)* | 7.00 h | 7.00 h | 2.00 h | 9.00 h | `CU-01-T01`..`T09` (`9` tareas), consolidación de ADRs (`59770fd`), alineación de vistas (`PR #137`) y migración modular a `src/` (`PR #148`) |
| `@JuaanJoH` | Líder de equipo | 10.00 h | 7.25 h | 3.25 h | 10.50 h | `CU-03-T01`..`T07` (`7` tareas), `CU-04-T02`..`T04` (`3` tareas), vistas `RP-01` a `RP-04` (`PR #130`–`#133`) y actas de iteración |
| `@MaritaCostilla` | Gerente de planeación | 6.00 h | 5.75 h | 3.75 h | 9.50 h | `CU-02-T01`..`T06` (`6` tareas), redistribución de `CU-04-T01`, `T05`, `T06` (`3` tareas) y tareas `RP-05`, `RP-07`, `RP-09`, `RP-11`, `RP-13`, `RP-15` |
| `@Kippie01PW` | Gerente de calidad y proceso | 7.00 h | 3.00 h | 4.00 h | 7.00 h | Redistribución completa de `CU-05-T01`..`T05` (`5` tareas), secuencias/trazabilidad `RP-06`, `RP-08`, `RP-10`, `RP-12`, `RP-14` y revisión de PRs |
| **Total** | — | **30.00 h** | **23.00 h** | **13.00 h** | **36.00 h** | **`33` sub-issues de CUs + `15` tareas `RP`** |

### 3. Desviaciones ocurridas

1. **Desplazamiento de `CU-06` (`#41`, `7.00 h`) a la Iteración 2:** La atención prioritaria de la retroalimentación arquitectónica del docente (`RP-01` a `RP-15`, `13.00 h`) consumió las `6.00 h` de reserva más las `7.00 h` presupuestadas para `CU-06`. Sus artefactos SDD (`spec.md`, `plan.md`, `tasks.md`) quedaron listos desde Semana 0 y sus 7 subtareas se re-planificaron en paralelo en la Iteración 2 (`#187`–`#193`).
2. **Redistribución interna de subtareas en `CU-04` y `CU-05`:** Aplicando la medida preventiva prevista en esta acta para descongestionar las `10.00 h` de `@JuaanJoH` mientras ejecutaba `RP-01`–`RP-04`, `@MaritaCostilla` implementó `CU-04-T01`, `CU-04-T05` y `CU-04-T06` (`2.75 h`), y `@Kippie01PW` implementó `CU-05-T01` a `CU-05-T05` (`3.00 h`).
3. **Desviaciones de proceso TSPi corregidas para Iteración 2:** Administración inicial del backlog asumida por Líder/Desarrollo en lugar de Planeación (acción `#155`), asignación monolítica de 1 CU por persona (acción `#155`), falta de `.github/pull_request_template.md` y espera de `~46 h` en `PR #113` (acción `#156`), y ausencia de *Daily* escrito en GitHub Discussions (acción `#157`).


