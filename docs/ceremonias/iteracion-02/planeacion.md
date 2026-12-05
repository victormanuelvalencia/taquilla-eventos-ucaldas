# Planeación de la iteración 2

Fecha: 05/12/2026 · Duración de la iteración: 05/12/2026 a 11/12/2026 (1 semana, inicio de ejecución técnica 7:30 p. m.)

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)

Modera: Marita Costilla (`@MaritaCostilla`, gerente de planeación) · Revisión técnica SDD/Hexagonal: `@JuaanJoH` (gerente de desarrollo)

## Objetivo de la iteración

Completar y validar de principio a fin el ciclo transaccional y asíncrono del MVP de **Taquilla Eventos UCaldas** entregando `CU-06` (arrastrado de la Iteración 1) junto con `CU-07`, `CU-08`, `CU-09` y `CU-10`, y cumpliendo las 4 acciones de mejora (`#155`–`#158`) de la Retrospectiva 1: procesar y reintentar pagos sobre dos pasarelas intercambiables (`simulada_a` y `simulada_b`), emitir y entregar boletas individuales con códigos CSPRNG no consecutivos e imagen `CodigoQR` por `ServicioMensajeria` (`consola` y `archivo`, eliminando el puente temporal `DT-03`), resolver de forma atómica e idempotente confirmaciones tardías con reembolso automático ante conflicto, expirar reservas a los 10 minutos y cerrar ventas con `RelojControlable`/`PlanificadorExpiracion`, y cancelar eventos con anulación masiva, reembolsos y notificaciones, cerrando el 11/12/2026 con los diez `validacion.md` completos, `README.md` reproducible y release **`v1.0`**.

## Capacidad del equipo y balanceo en paralelo

Según [`docs/equipo/normas.md`](../../equipo/normas.md), se proyectan **36.00 horas en la Iteración 2** (`30.00 h` efectivas comprometibles + `6.00 h` de reserva para imprevistos):

| Concepto | Proyecto total (2 iteraciones) | Iteración 1 (real completado) | Iteración 2 (planeado) |
|---|---:|---:|---:|
| Horas totales proyectadas | 72.00 h | 36.00 h | 36.00 h |
| Reserva para imprevistos (16.7%) | 12.00 h | 6.00 h *(usada en `RP-01`–`RP-15`)* | 6.00 h |
| **Capacidad efectiva de desarrollo** | **60.00 h** | **23.00 h** *(de 30.00 h)* | **30.00 h** |

**Estrategia de reparto en paralelo y disponibilidades reales (acuerdo del 05/12/2026, `#155`):**
A diferencia de la Iteración 1, ningún caso de uso se asigna completo a una sola persona; los `30` *sub-issues* de `CU-06` a `CU-10` se reparten por capas entre los cuatro integrantes respetando disponibilidades reales (`@Kippie01PW` adelanta sus tareas de núcleo el sábado 05/12 y domingo 06/12 por no tener disponibilidad el lunes 07/12; `@JuaanJoH` inicia desde las 7:30 p. m. del 05/12; `@MaritaCostilla` tiene carga técnica acotada por su doble rol de Planeación + Soporte; `@victormanuelvalencia` cuenta con disponibilidad completa y lidera calidad/validaciones):

| Integrante | Rol TSPi en Iteración 2 (`roles.md`) | Casos de uso en los que participa | Sub-issues | Carga técnica |
|---|---|---|---:|---:|
| `@Kippie01PW` | Líder de equipo | `CU-06`, `CU-07`, `CU-08`, `CU-09`, `CU-10` *(núcleo fin de semana + UI cierre)* | 7 | 6.50 h |
| `@MaritaCostilla` | Gerente de planeación y Gerente de soporte *(doble asignación)* | `CU-06`, `CU-08`, `CU-09`, `CU-10` *(adaptadores, UI y `CU-08` validación)* | 7 | 6.50 h |
| `@JuaanJoH` | Gerente de desarrollo | `CU-06`, `CU-07`, `CU-08`, `CU-09`, `CU-10` *(puertos/aplicación y SQL transaccional)* | 7 | 7.00 h |
| `@victormanuelvalencia` | Gerente de calidad y proceso | `CU-06`, `CU-07`, `CU-08`, `CU-09`, `CU-10` *(persistencia/QR, composición y validaciones)* | 9 | 9.00 h |
| **Subtotal casos de uso** | — | **5 CUs en paralelo** | **30** | **29.00 h** |
| **Acciones de mejora (`#155`–`#158`)** | Seguimiento transversal de proceso | Plantilla PR (`#156`), Backlog (`#155`), Daily (`#157`), Alineación SDD (`#158`) | 4 | **1.00 h** |
| **Total comprometido** | — | — | **34** | **30.00 h de 30.00 h** |

## Ítems seleccionados

El orden de ejecución responde a la matriz de [`docs/drivers.md`](../../drivers.md) y al grafo acíclico de dependencias (`03-desarrollo.puml`): primero **Onda 1 (`CU-06` + `CU-08`)** en paralelo para cerrar pagos y emisión QR eliminando de raíz el puente temporal `DT-03`; en paralelo **Onda 2 (`CU-09`)** sobre el puerto `Reloj`; y enseguida **Onda 3 (`CU-07` + `CU-10`)** reutilizando `PasarelaPago.solicitar_reembolso`, `ServicioMensajeria`, `EmitirYEntregarBoletasPort` y `005_cu07_bitacora_compensaciones.sql`.

| Issue | Ítem | Origen | Prioridad | Coordinación | Estimación |
|---|---|---|---|---|---:|
| `#41` | `CU-06` Procesar y reintentar pago de reserva *(arrastre It. 1)* | `specs/006-procesar-pago` | Atender primero *(Primario)* | Equipo en paralelo | 7.00 h |
| `#31` | `CU-08` Emitir y entregar boletas con código QR | `specs/008-emitir-boletas-qr` | Hacer ya *(Primario — desbloquea `DT-03`)* | Equipo en paralelo | 5.25 h |
| `#24` | `CU-07` Procesar confirmación tardía de pago | `specs/007-confirmacion-tardia` | Atender primero *(Primario)* | Equipo en paralelo | 6.50 h |
| `#26` | `CU-09` Liberar reservas vencidas y cerrar ventas | `specs/009-liberar-reservas-cerrar-ventas` | Atender primero *(Primario)* | Equipo en paralelo | 4.00 h |
| `#27` | `CU-10` Cancelar evento cultural | `specs/010-cancelar-evento` | Atender primero *(Primario)* | Equipo en paralelo | 6.25 h |
| `#155`–`#158` | Acciones de mejora de la Retrospectiva 1 (`mejora`) | `iteracion-01/retrospectiva.md` | Mejora de proceso | 1 por rol TSPi | 1.00 h |
| | **Total planeado** | | | | **30.00 h de 30.00 h efectivas** |

No quedan casos de uso del MVP fuera de esta iteración; las mejoras estéticas no esenciales de *"Hacer si sobra tiempo"* (`drivers.md`) solo se tocarán si sobra margen tras validar los 10 casos de uso.

## Tareas

Las 30 tareas técnicas (`#61`–`#67` y `#161`–`#183`) duran máximo `1.50 h` (`<= 4.00 h`) y están vinculadas al Milestone `Iteracion 2` y a GitHub Projects `#4`:

| Tarea | Issue | Caso de uso / Spec | Responsable | Estimación |
|---|---|---|---|---:|
| `[CU-06-T01]` Implementar máquina de estados de `Pago`, confirmación en `Reserva` y excepciones en el dominio | `#61` | `006` T01 (`#41`) | `@Kippie01PW` | 1.00 h |
| `[CU-06-T02]` Definir puertos puros de pago/pasarela/emisión e implementar `ProcesarPago` post-*commit* | `#62` | `006` T02 (`#41`) | `@Kippie01PW` | 1.50 h |
| `[CU-06-T03]` Crear migración `004_cu06_pagos_indices.sql` e implementar `RepositorioPagosPostgres` | `#63` | `006` T03 (`#41`) | `@victormanuelvalencia` | 1.00 h |
| `[CU-06-T04]` Implementar dos adaptadores intercambiables `PasarelaSimuladaA` y `PasarelaSimuladaB` | `#64` | `006` T04 (`#41`) | `@MaritaCostilla` | 1.00 h |
| `[CU-06-T05]` Exponer endpoints de pago en `AdaptadorWebComprador`, ensamblar `bootstrap.py` y datos demo | `#65` | `006` T05 (`#41`) | `@JuaanJoH` | 0.75 h |
| `[CU-06-T06]` Implementar flujo de pago, confirmación `0 COP`, reintento y consulta en `Módulo Web Comprador` | `#66` | `006` T06 (`#41`) | `@MaritaCostilla` | 1.00 h |
| `[CU-06-T07]` Ejecutar validación funcional, de concurrencia (`EAC-04`), `EAC-02` y `EAC-03` de `CU-06` | `#67` | `006` T07 (`#41`) | `@victormanuelvalencia` | 0.75 h |
| `[CU-08-T01]` Implementar entidad `Boleta`, objeto de valor `CodigoQR` y excepciones de emisión en el dominio | `#161` | `008` T01 (`#31`) | `@Kippie01PW` | 0.50 h |
| `[CU-08-T02]` Definir puertos de seguridad/QR/mensajería e implementar `EmitirYEntregarBoletas` | `#162` | `008` T02 (`#31`) | `@JuaanJoH` | 1.00 h |
| `[CU-08-T03]` Implementar `GeneradorCodigoCSPRNG`, `GeneradorQRLibreria` y `RepositorioBoletasPostgres` | `#163` | `008` T03 (`#31`) | `@victormanuelvalencia` | 1.00 h |
| `[CU-08-T04]` Implementar `MensajeriaConsola` y `MensajeriaArchivo` intercambiables y reemplazar puente en `bootstrap.py` | `#164` | `008` T04 (`#31`) | `@MaritaCostilla` | 1.00 h |
| `[CU-08-T05]` Implementar visualización y descarga inmediata de boletas QR en `Módulo Web Comprador` | `#165` | `008` T05 (`#31`) | `@MaritaCostilla` | 1.00 h |
| `[CU-08-T06]` Ejecutar validación funcional, seguridad QR (`EAC-05`), `EAC-02` y `EAC-06` de `CU-08` | `#166` | `008` T06 (`#31`) | `@MaritaCostilla` | 0.75 h |
| `[CU-07-T01]` Extender entidades `Reserva`, `Pago` y excepciones para confirmación tardía en el dominio | `#167` | `007` T01 (`#24`) | `@Kippie01PW` | 1.00 h |
| `[CU-07-T02]` Definir puertos e implementar `ProcesarConfirmacionTardia` con idempotencia y compensación | `#168` | `007` T02 (`#24`) | `@JuaanJoH` | 1.25 h |
| `[CU-07-T03]` Crear migración `005_cu07_bitacora_compensaciones.sql` y bloqueos deterministas PostgreSQL | `#169` | `007` T03 (`#24`) | `@JuaanJoH` | 1.00 h |
| `[CU-07-T04]` Implementar `ReceptorConfirmacionPago`, reembolso en pasarelas, composición y script concurrente | `#170` | `007` T04 (`#24`) | `@victormanuelvalencia` | 1.25 h |
| `[CU-07-T05]` Integrar reflejo de estado tardío y compensación en `Módulo Web Comprador` | `#171` | `007` T05 (`#24`) | `@Kippie01PW` | 1.00 h |
| `[CU-07-T06]` Ejecutar validación funcional, concurrencia (`EAC-01`), `EAC-04` y `EAC-03` de `CU-07` | `#172` | `007` T06 (`#24`) | `@victormanuelvalencia` | 1.00 h |
| `[CU-09-T01]` Implementar transición `Reserva.marcar_vencida(ahora)` y consolidar cierre en el dominio | `#173` | `009` T01 (`#26`) | `@Kippie01PW` | 0.50 h |
| `[CU-09-T02]` Definir `LiberarReservasYCerrarVentasPort`, extender repositorio e implementar caso de uso | `#174` | `009` T02 (`#26`) | `@JuaanJoH` | 0.75 h |
| `[CU-09-T03]` Implementar expiración atómica con `FOR UPDATE SKIP LOCKED` en `RepositorioReservasPostgres` | `#175` | `009` T03 (`#26`) | `@victormanuelvalencia` | 1.00 h |
| `[CU-09-T04]` Implementar `PlanificadorExpiracion`, enlazar `al_cambiar_tiempo` en `bootstrap.py` y `DemoRelojBar` | `#176` | `009` T04 (`#26`) | `@MaritaCostilla` | 1.00 h |
| `[CU-09-T05]` Ejecutar validación funcional y temporal determinista (`EAC-03`) de `CU-09` | `#177` | `009` T05 (`#26`) | `@victormanuelvalencia` | 0.75 h |
| `[CU-10-T01]` Implementar `Evento.cancelar()`, `Reserva.anular()` y excepciones en el dominio | `#178` | `010` T01 (`#27`) | `@MaritaCostilla` | 0.75 h |
| `[CU-10-T02]` Definir `CancelarEventoPort`, extender puertos de salida e implementar `CancelarEvento` | `#179` | `010` T02 (`#27`) | `@JuaanJoH` | 1.25 h |
| `[CU-10-T03]` Implementar persistencia transaccional de cancelación, anulación masiva y bitácora en PostgreSQL | `#180` | `010` T03 (`#27`) | `@JuaanJoH` | 1.00 h |
| `[CU-10-T04]` Exponer `POST /api/organizador/eventos/{evento_id}/cancelar`, ensamblar `bootstrap.py` y datos demo | `#181` | `010` T04 (`#27`) | `@victormanuelvalencia` | 1.25 h |
| `[CU-10-T05]` Integrar acción de cancelación y resumen de compensaciones en `Módulo Web Organizador` | `#182` | `010` T05 (`#27`) | `@Kippie01PW` | 1.00 h |
| `[CU-10-T06]` Ejecutar validación funcional, de compensación (`EAC-04`) y modificabilidad (`EAC-02`) de `CU-10` | `#183` | `010` T06 (`#27`) | `@victormanuelvalencia` | 1.00 h |

## Riesgos identificados

| Riesgo | Acción | Responsable |
|---|---|---|
| Conflictos en archivos compartidos (`excepciones.py`, `reserva.py`, `pago.py`, `bootstrap.py`, `datos_demo.py`) al trabajar varios integrantes por CU | Respetar orden de capas (`T01` dominio → `T02` aplicación → `T03`/`T04` adaptadores → `T05` UI → `T06` validación) y hacer `rebase` contra `main` antes de abrir cada PR | `@JuaanJoH` / `@victormanuelvalencia` |
| Ausencia programada de `@Kippie01PW` el lunes 07/12 | `@Kippie01PW` adelanta sus 5 tareas de dominio inicial (`#61`, `#62`, `#161`, `#167`, `#173`) el sábado 05/12 y domingo 06/12 para dejar desbloqueado al resto del equipo el lunes | `@Kippie01PW` / `@MaritaCostilla` |
| Violación accidental de `EAC-02` (0 cambios en `core/` al cambiar `PASARELA_PAGO` o `MENSAJERIA_PROVEEDOR`) | Cerrar los puertos puros en `CU-06-T02` y `CU-08-T02` antes de implementar los adaptadores intercambiables y verificar con `git log -- src/backend/src/core/` y `lint-imports` en cada PR (`#156`) | `@victormanuelvalencia` |
| *Deadlocks* o condiciones de carrera entre `CU-04`, `CU-06`, `CU-07` y `CU-09` (`RI-02`) | Cumplir estrictamente el orden de bloqueos (`pg_advisory_xact_lock` → `localidades FOR UPDATE` → `reservas`/`pagos FOR UPDATE`) y `FOR UPDATE SKIP LOCKED` en `CU-09-T03` | `@JuaanJoH` / `@victormanuelvalencia` |
| Desfase de `README.md` o `.env.example` al agregar `PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR` y `EXPIRACION_INTERVALO_SEGUNDOS` | Revisar sincronización de `.env.example` y `README.md` desde Gerencia de soporte en cada PR de composición (`#65`, `#164`, `#176`, `#181`) | `@MaritaCostilla` |

## Compromiso

Todos los integrantes revisaron la capacidad, el reparto paralelo de tareas por caso de uso, las acciones de mejora `#155`–`#158` y la rotación de roles TSPi vigente del 05/12/2026 al 11/12/2026, y se comprometen con este plan.
