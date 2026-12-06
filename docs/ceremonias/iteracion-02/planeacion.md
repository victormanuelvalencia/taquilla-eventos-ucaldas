# Planeación de la iteración 2

Fecha: 05/12/2026  Duración de la iteración: 05/12/2026 a 11/12/2026

Asistentes: Andrei Carro Flores (@Kippie01PW), Juan José Hernández Velásquez (@JuaanJoH), Marita Costilla (@MaritaCostilla), Víctor Manuel Valencia Álvarez (@victormanuelvalencia)

Modera: Marita Costilla (@MaritaCostilla, gerente de planeación)  Revisión técnica SDD/Hexagonal: @JuaanJoH (gerente de desarrollo)

## Objetivo de la iteración

Completar de principio a fin el MVP de **Taquilla Eventos UCaldas** sobre la Arquitectura Hexagonal establecida en la Iteración 1 (`v0.1`), entregando los cinco casos de uso primarios pendientes (`CU-06` a `CU-10`): procesar y reintentar pagos de reservas vigentes (y confirmar localidades gratuitas de `0 COP`) sobre dos pasarelas intercambiables por configuración (`PasarelaSimuladaA` y `PasarelaSimuladaB`) sin riesgo de doble cobro (`CU-06`, `EAC-02`, `EAC-04`); emitir y entregar boletas individuales con código único criptográficamente aleatorio no consecutivo (CSPRNG ≥ 128 bits) e imagen `CodigoQR` en pantalla y vía `ServicioMensajeria` intercambiable (`MensajeriaConsola` / `MensajeriaArchivo`), eliminando el puente temporal `DT-03` (`CU-08`, `EAC-02`, `EAC-05`, `EAC-06`); procesar confirmaciones tardías aprobadas con revalidación atómica e idempotente para confirmar y emitir boletas o ejecutar reembolso automático y notificación (`CU-07`, `EAC-01`, `EAC-04`); liberar automáticamente reservas vencidas a los 10 minutos (incluso con pago `pendiente`) y cerrar ventas exactamente a la hora de inicio mediante `PlanificadorExpiracion` y `RelojControlable` (`CU-09`, `EAC-03`); y cancelar eventos culturales retirándolos de cartelera, anulando reservas activas, reembolsando por la misma pasarela y notificando a los compradores afectados (`CU-10`, `EAC-02`, `EAC-04`). Al cierre (11/12/2026), cada caso de uso contará con su `validacion.md`, se habrán cumplido las mejoras de proceso `#155`–`#158`, la verificación estática estará limpia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), `README.md` y `docs/USO_IA.md` quedarán actualizados y se publicará el tag/release **`v1.0`** en Git.

## Capacidad del equipo

El proyecto se organiza en Semana 0 más 2 iteraciones de 1 semana. Sobre la base de [`docs/equipo/normas.md`](../../equipo/normas.md) (`36.00 h` proyectadas y `6.00 h` de reserva por iteración), para la Iteración 2 el equipo amplía en `2.00 h` totales su dedicación proyectada (`+0.50 h` por integrante aprovechando el arranque técnico del sábado 05/12 a las 7:30 p. m.) con el fin de absorber el arrastre de `CU-06` junto con `CU-07` a `CU-10` (~`32.00 h` planificadas) conservando intacta la reserva de `6.00 h` para imprevistos:

| Concepto | Proyecto (2 iteraciones) | Iteración 2 (1 semana) |
|---|---:|---:|
| Horas totales proyectadas | 74.00 h | 38.00 h |
| Reserva para imprevistos (~16%) | 12.00 h | 6.00 h |
| **Capacidad efectiva de desarrollo** | **62.00 h** | **32.00 h** |

Distribución de carga comprometida en GitHub Projects `#4` tras la rotación de roles TSPi del 05/12/2026 (según [`docs/equipo/roles.md`](../../equipo/roles.md)) y el acuerdo de reparto paralelo por capas de la Retrospectiva 1 (`#155`):

| Integrante | Rol TSPi en Iteración 2 | Enfoque paralelo por capas | Sub-issues | Carga |
|---|---|---|---:|---:|
| `@Kippie01PW` | Líder de equipo | Dominio, puertos y casos de uso núcleo (`CU-06`–`CU-10`) | 8 | 7.50 h |
| `@JuaanJoH` | Gerente de desarrollo | Orquestación de aplicación, persistencia PostgreSQL y HTTP (`CU-06`–`CU-10`) | 8 | 8.00 h |
| `@MaritaCostilla` | Gerente de planeación y Gerente de soporte *(doble asignación)* | Adaptadores externos/simulados y Frontend Vue 3 (`CU-06`, `CU-07`, `CU-08`, `CU-10`) | 6 | 7.50 h |
| `@victormanuelvalencia` | Gerente de calidad y proceso | Composición `bootstrap.py`, scripts demo/concurrencia y `validacion.md` (`CU-06`–`CU-10`) | 8 | 8.50 h |
| **Total** | — | **5 CUs en paralelo** | **30** | **31.50 h (~32 h)** |

> La carga individual queda equilibrada entre `7.50 h` y `8.50 h` con `0.50 h` de holgura dentro de las `32.00 h` efectivas, más las `6.00 h` de reserva para imprevistos. Ningún caso de uso depende de una sola persona: el avance paralelo por capas se coordina diariamente por escrito en GitHub Discussions (`Daily`, `#157`) y se reequilibra desde la Gerencia de planeación (`#155`) con aviso mínimo de 24 horas ante cualquier bloqueo.

## Ítems seleccionados

El alcance integra el caso de uso arrastrado de la Iteración 1 (`#41` `CU-06`) junto con los cuatro casos de uso restantes del catálogo en [`docs/drivers.md`](../../drivers.md) (`CU-07` a `CU-10`), todos clasificados como casos de uso **primarios**, regidos por `RT-01`–`RT-07`, `RN-01`–`RN-02`, `PA-01`–`PA-06` y los seis escenarios de atributos de calidad (`EAC-01` a `EAC-06`). Cada ítem cuenta con `spec.md`, `plan.md` y `tasks.md` revisados por Desarrollo antes de iniciar codificación (`#158`).

| Issue | Ítem | Origen | Prioridad | Estimación |
|---|---|---|---|---:|
| `#41` | `CU-06` Procesar y reintentar pago de reserva *(arrastre It. 1)* | `specs/006-procesar-pago` | Atender primero *(Primario)* | 7.00 h |
| `#24` | `CU-07` Procesar confirmación tardía de pago | `specs/007-confirmacion-tardia` | Atender primero *(Primario)* | 8.50 h |
| `#31` | `CU-08` Emitir y entregar boletas con código QR | `specs/008-emitir-boletas-qr` | Hacer ya *(Primario)* | 5.50 h |
| `#26` | `CU-09` Liberar reservas vencidas y cerrar ventas | `specs/009-liberar-reservas-cerrar-ventas` | Atender primero *(Primario)* | 4.00 h |
| `#27` | `CU-10` Cancelar evento cultural | `specs/010-cancelar-evento` | Atender primero *(Primario)* | 6.50 h |
| | **Total planeado** | | | **31.50 h (~32 h) de 32.00 h efectivas** |

> *Nota sobre estimaciones:* En el desglose de tareas las fracciones `0.50 h` equivalen a 30 min, `1.20 h` a 1 h 20 min, `1.30 h` a 1 h 30 min y `1.40 h` a 1 h 40 min, totalizando exactamente **31 h 30 min (`31.50 h`, ~`32 h`)** en las 30 tareas planificadas.

No entran en esta iteración (quedan fuera del alcance del MVP según la matriz de [`docs/drivers.md`](../../drivers.md#5-matriz-de-priorización) y [`docs/arquitectura.md`](../../arquitectura.md#9-riesgos-y-deuda-técnica)): funcionalidades excluidas en *Cuestionar o reevaluar* (`RN-02` / `RI-04`) como cuentas con contraseña para compradores, lector físico de códigos QR en puerta, reservas multi-localidad, integraciones productivas reales con SIA/bancos/mensajería (`DT-01`) y cola asíncrona de reintento automático de compensaciones (`DT-03` parcial / `DT-05`). Las mejoras estéticas menores (*Hacer si sobra tiempo*) solo se evaluarán si existe holgura una vez validado el 100% de `CU-06` a `CU-10`.

**Hitos de mejora, documentación y entrega (sin duplicar las ~`32 h` de *sub-issues* técnicos):** ejecutar y verificar las acciones de la Retrospectiva 1 — gestión directa del tablero GitHub Projects `#4` con reparto paralelo (`#155`, `@MaritaCostilla`), auditoría del 100% de PRs con `.github/pull_request_template.md` y análisis estático (`#156`, `@victormanuelvalencia`), registro diario escrito en GitHub Discussions categoría `Daily` (`#157`, `@Kippie01PW`) e integración conjunta `CU-06` + `CU-08` sin puente temporal `DT-03` (`#158`, `@JuaanJoH`) —; sincronizar `README.md`, `.env.example`, `docs/arquitectura.md`, `docs/drivers.md` y `docs/USO_IA.md`; y publicar el tag/release **`v1.0`** al cierre del 11/12/2026 junto con las actas `revision.md` y `retrospectiva.md`.

## Tareas

Las 30 tareas corresponden 1:1 en orden secuencial con el `tasks.md` de cada especificación (`specs/006` a `specs/010`), duran todas ≤ 1 h 40 min (≤ 4 h) y se distribuyen en paralelo por capas en GitHub Projects `#4`. Las 7 tareas de `CU-06` conservan sus *sub-issues* existentes (`#61`–`#67`), mientras que las 23 tareas de `CU-07` a `CU-10` se vinculan a sus issues padre (`#24`, `#31`, `#26`, `#27`) en el Milestone `Iteracion 2`.

| Tarea | Issue | Tareas de la spec | Responsable | Estimación |
|---|---|---|---|---:|
| `[CU-06-T01]` Implementar máquina de estados de `Pago`, confirmación en `Reserva` y excepciones de pago en el dominio | `#61` | `006` T01 | `@Kippie01PW` | 1.00 h |
| `[CU-06-T02]` Definir puertos puros de pago/pasarela/emisión e implementar caso de uso `ProcesarPago` con emisión post-*commit* | `#62` | `006` T02 | `@Kippie01PW` | 1.00 h |
| `[CU-06-T03]` Crear migración de índices de pagos e implementar `RepositorioPagosPostgres` y actualización transaccional de reservas | `#63` | `006` T03 | `@JuaanJoH` | 1.00 h |
| `[CU-06-T04]` Implementar dos adaptadores intercambiables de `PasarelaPago` (`PasarelaSimuladaA` y `PasarelaSimuladaB`) | `#64` | `006` T04 | `@MaritaCostilla` | 1.00 h |
| `[CU-06-T05]` Exponer endpoints de pago en `AdaptadorWebComprador`, ensamblar `bootstrap.py` y ampliar datos demo | `#65` | `006` T05 | `@JuaanJoH` | 1.00 h |
| `[CU-06-T06]` Implementar flujo de pago, confirmación gratuita, reintento y consulta de estado en el `Módulo Web Comprador` | `#66` | `006` T06 | `@MaritaCostilla` | 1.00 h |
| `[CU-06-T07]` Ejecutar validación funcional, de concurrencia (`EAC-04`), modificabilidad (`EAC-02`) y temporal (`EAC-03`) de `CU-06` | `#67` | `006` T07 | `@victormanuelvalencia` | 1.00 h |
| `[CU-07-T01]` Reutilizar transiciones de `Reserva`, verificar `Pago` y agregar excepciones para confirmación tardía en el dominio | `Padre #24` | `007` T01 | `@Kippie01PW` | 1.00 h |
| `[CU-07-T02]` Definir puertos e implementar caso de uso `ProcesarConfirmacionTardia` con idempotencia y compensación | `Padre #24` | `007` T02 | `@Kippie01PW` | 1.30 h |
| `[CU-07-T03]` Crear migración `005_cu07_bitacora_compensaciones.sql` e implementar bloqueos deterministas y persistencia tardía | `Padre #24` | `007` T03 | `@JuaanJoH` | 1.30 h |
| `[CU-07-T04]` Implementar `ReceptorConfirmacionPago`, reembolso idempotente en pasarelas simuladas, composición y scripts demo | `Padre #24` | `007` T04 | `@victormanuelvalencia` | 1.40 h |
| `[CU-07-T05]` Integrar reflejo de estado tardío y panel de demostración de compensación en el `Módulo Web Comprador` | `Padre #24` | `007` T05 | `@MaritaCostilla` | 1.30 h |
| `[CU-07-T06]` Ejecutar validación funcional, de concurrencia (`EAC-01`), idempotencia/compensación (`EAC-04`) y temporal (`EAC-03`) de `CU-07` | `Padre #24` | `007` T06 | `@victormanuelvalencia` | 1.20 h |
| `[CU-08-T01]` Implementar entidad `Boleta`, objeto de valor `CodigoQR` y excepciones de emisión en el dominio | `Padre #31` | `008` T01 | `@Kippie01PW` | 0.50 h |
| `[CU-08-T02]` Definir puertos de seguridad/QR/mensajería e implementar caso de uso `EmitirYEntregarBoletas` | `Padre #31` | `008` T02 | `@Kippie01PW` | 1.00 h |
| `[CU-08-T03]` Implementar `GeneradorCodigoCSPRNG`, `GeneradorQRLibreria` y persistencia de emisión en `RepositorioBoletasPostgres` | `Padre #31` | `008` T03 | `@JuaanJoH` | 0.50 h |
| `[CU-08-T04]` Implementar `MensajeriaConsola` y `MensajeriaArchivo` intercambiables por `.env` y reemplazar puente en `bootstrap.py` | `Padre #31` | `008` T04 | `@MaritaCostilla` | 1.30 h |
| `[CU-08-T05]` Implementar visualización y descarga inmediata de boletas con código QR en el `Módulo Web Comprador` | `Padre #31` | `008` T05 | `@MaritaCostilla` | 1.30 h |
| `[CU-08-T06]` Ejecutar validación funcional, de seguridad QR (`EAC-05`), modificabilidad (`EAC-02`) y desempeño (`EAC-06`) de `CU-08` | `Padre #31` | `008` T06 | `@victormanuelvalencia` | 0.50 h |
| `[CU-09-T01]` Actualizar firma de `Reserva.marcar_vencida(ahora: datetime)` y consolidar cierre de ventas en el dominio | `Padre #26` | `009` T01 | `@Kippie01PW` | 0.50 h |
| `[CU-09-T02]` Definir `LiberarReservasYCerrarVentasPort`, extender `RepositorioReservas` e implementar caso de uso `LiberarReservasYCerrarVentas` | `Padre #26` | `009` T02 | `@JuaanJoH` | 1.00 h |
| `[CU-09-T03]` Implementar expiración atómica con `FOR UPDATE SKIP LOCKED` en `RepositorioReservasPostgres` | `Padre #26` | `009` T03 | `@JuaanJoH` | 1.00 h |
| `[CU-09-T04]` Implementar `PlanificadorExpiracion`, enlazar `al_cambiar_tiempo` en `bootstrap.py` y sincronizar `DemoRelojBar` / datos demo | `Padre #26` | `009` T04 | `@victormanuelvalencia` | 0.50 h |
| `[CU-09-T05]` Ejecutar validación funcional y temporal determinista (`EAC-03`) de `CU-09` | `Padre #26` | `009` T05 | `@victormanuelvalencia` | 1.00 h |
| `[CU-10-T01]` Implementar `Evento.cancelar()`, reutilizar `Reserva.anular()` y agregar excepciones de cancelación en el dominio | `Padre #27` | `010` T01 | `@Kippie01PW` | 1.00 h |
| `[CU-10-T02]` Definir `CancelarEventoPort`, extender puertos de salida e implementar caso de uso `CancelarEvento` | `Padre #27` | `010` T02 | `@JuaanJoH` | 1.00 h |
| `[CU-10-T03]` Implementar persistencia transaccional de cancelación, anulación masiva y registro de compensación en PostgreSQL | `Padre #27` | `010` T03 | `@JuaanJoH` | 1.00 h |
| `[CU-10-T04]` Exponer `POST /api/organizador/eventos/{evento_id}/cancelar` en `AdaptadorWebOrganizador`, ensamblar `bootstrap.py` y ampliar datos demo | `Padre #27` | `010` T04 | `@victormanuelvalencia` | 1.30 h |
| `[CU-10-T05]` Integrar acción de cancelación y resumen de compensaciones en el `Módulo Web Organizador` | `Padre #27` | `010` T05 | `@MaritaCostilla` | 1.00 h |
| `[CU-10-T06]` Ejecutar validación funcional, de compensación (`EAC-04`) y modificabilidad (`EAC-02`) de `CU-10` | `Padre #27` | `010` T06 | `@victormanuelvalencia` | 1.00 h |

## Riesgos identificados

| Riesgo | Acción | Responsable |
|---|---|---|
| Violación de la regla de dependencia hexagonal o filtración de librerías externas (`qrcode`, reloj físico, simulación de pasarela) en `core/` (`RI-01`, `ADR-001`, `ADR-003`, `ADR-006`) | Auditar cada PR con `.github/pull_request_template.md` (`#156`) y ejecutar `lint-imports`, `ruff` (regla `TID251`), `mypy --strict`, `vue-tsc` y `npm run build` antes de fusionar | `@victormanuelvalencia` |
| Condiciones de carrera, dobles cobros o sobreventa entre reservas, pagos, confirmaciones tardías y liberación periódica (`RI-02`, `EAC-01`, `EAC-04`, `ADR-002`) | Aplicar bloqueo en orden determinista (`pg_advisory_xact_lock` → `localidades FOR UPDATE` → `reservas`/`pagos FOR UPDATE`), `FOR UPDATE SKIP LOCKED` en `CU-09`, índices únicos parciales (`004_cu06_pagos_indices.sql`) y validar con `validar_concurrencia_pagos.py` y `validar_concurrencia_confirmacion_tardia.py` | `@JuaanJoH` / `@victormanuelvalencia` |
| Cadena de dependencias críticas `CU-06` → `CU-08` → `CU-07` → `CU-10` y permanencia del adaptador puente (`DT-03`, `#158`) | Priorizar el núcleo (`T01`–`T02`) de `CU-06` y `CU-08` desde el inicio del 05/12 para reemplazar el puente temporal en `bootstrap.py` y desbloquear en paralelo `CU-07` y `CU-10` | `@JuaanJoH` / `@Kippie01PW` |
| Fallas técnicas post-*commit* en emisión QR, mensajería o reembolsos automáticos (`CU-06`, `CU-07`, `CU-08`, `CU-10`, `ADR-005`, `DT-03`) | Ejecutar `EmitirYEntregarBoletasPort`, reembolsos y notificaciones siempre fuera de la transacción de BD; ante fallas de pasarela o mensajería, preservar la transacción consolidada y registrar evidencia en `bitacora_compensaciones` (`005_cu07_bitacora_compensaciones.sql`) o devolver `advertencia_emision` | `@Kippie01PW` / `@JuaanJoH` |
| Sobrecarga por arrastre de `CU-06` en la iteración final de 1 semana y posibles cuellos de botella entre tareas paralelas (`RI-04`, `RN-02`, `#155`, `#157`) | Gestionar diariamente el tablero en GitHub Projects `#4` con seguimiento escrito en GitHub Discussions (`Daily`), activar aviso ≥ 24 h ante bloqueos y emplear la reserva de `6.00 h` para llegar al cierre interno funcional con 1–2 días de margen | `@MaritaCostilla` / `@Kippie01PW` |
| Acoplamiento al intercambiar proveedores o desfase entre código, `specs/`, `README.md` y `docs/USO_IA.md` (`RI-03`, `EAC-02`, `RT-02`, `RT-07`) | Demostrar en `validacion.md` el cambio `PASARELA_PAGO` (`simulada_a` ↔ `simulada_b`) y `MENSAJERIA_PROVEEDOR` (`consola` ↔ `archivo`) editando solo `.env` con `0` cambios en `core/` en `git log`, y sincronizar `README.md`, `.env.example`, `datos_demo.py` y `USO_IA.md` en cada cierre de CU | `@MaritaCostilla` / `@victormanuelvalencia` |

> La deuda técnica aceptada para el alcance del MVP (`DT-01`, `DT-02` y `DT-05`) permanece trazada en [`docs/arquitectura.md`](../../arquitectura.md#9-riesgos-y-deuda-técnica).

## Compromiso

Los integrantes asumen la rotación vigente de roles TSPi para la Iteración 2 (con doble asignación de Gerente de soporte en `@MaritaCostilla`), el reparto en paralelo de los 30 *sub-issues* por capas arquitectónicas, el seguimiento diario en GitHub Discussions (`Daily`) y el cumplimiento de las mejoras `#155`–`#158` para entregar el MVP `v1.0` el 11/12/2026. Todos los integrantes revisaron el plan y están de acuerdo con él.
