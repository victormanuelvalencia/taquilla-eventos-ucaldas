# ADR-005: Máquina de estados de Pago, idempotencia y compensación automática

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** OB-01, OB-04, RN-01, PA-04, EAC-01, EAC-04, SUP-02, SUP-04, CU-06, CU-07, CU-10

## Contexto

Los pagos electrónicos pueden responder `aprobado`, `rechazado` o `pendiente` (`RN-01`). El comprador puede reintentar un pago `rechazado` mientras la reserva siga vigente y el evento no haya iniciado, pero no puede reintentar si hay un pago `pendiente` (`EAC-04`). Además, el plazo de 10 minutos corre incluso con pago `pendiente`, y una confirmación tardía `aprobado` que llegue tras el vencimiento solo puede emitir boletas si aún hay cupo, el evento no ha iniciado y no se viola el tope de 4 boletas; de lo contrario, debe ejecutarse reembolso automático y notificación (`CU-07`). Al cancelar un evento (`CU-10`), todas las compras pagadas deben reembolsarse por la misma pasarela y notificarse.

## Opciones consideradas

| Criterio (Driver) | Opción 1: Máquina de estados en dominio + clave de idempotencia + compensación automática | Opción 2: Confiar el estado únicamente a la pasarela externa | Opción 3: Extender indefinidamente la reserva mientras el pago esté `pendiente` |
|---|---|---|---|
| **0% doble cobro (`EAC-04`)** | Alto: el dominio bloquea nuevos intentos si existe un `Pago` `pendiente` o `aprobado`, reforzado por índice único parcial en BD. | Bajo: una segunda petición simultánea podría generar doble cobro antes de sincronizar. | Alto, pero incumple explícitamente `RN-01` (el plazo de 10 minutos debe correr aun con pago `pendiente`). |
| **Consistencia ante confirmación tardía (`CU-07`, `EAC-01`)** | Alto: procesa eventos duplicados de forma idempotente y revalida atómicamente cupo, hora y tope de 4 boletas antes de emitir o reembolsar. | Riesgo de emitir boletas sin cupo o duplicar reembolsos ante *webhooks* repetidos. | No aplica al incumplir la regla de expiración. |
| **Cobertura de descuento SIA (`RN-01`, `SUP-04`)** | Reserva el beneficio SIA al crear la reserva (`CU-04`) y lo libera si la reserva vence o el evento se cancela, evitando doble descuento en reservas paralelas. | Propenso a inconsistencias si el descuento se valida solo al final. | Bloquea injustamente el descuento y el cupo de forma indefinida. |

## Decisión

1. **Máquina de estados explícita en la entidad `Pago` (dentro del núcleo):**
   - Estados válidos: `pendiente`, `rechazado`, `aprobado`, `reembolsado`.
   - Transiciones permitidas:
     - `pendiente` -> `aprobado` | `rechazado` | `reembolsado` (cuando una confirmación tardía llega aprobada pero no puede confirmarse).
     - `aprobado` -> `reembolsado` (únicamente en cancelación de evento `CU-10`).
     - `rechazado` y `reembolsado` son estados terminales.
   - Regla de reintento, consulta y confirmación (`CU-06`): solo se permite crear un nuevo `Pago` sobre una `Reserva` si está `vigente`, el evento está `publicado` y no ha iniciado (`reloj.ahora() < evento.fecha_hora_inicio`), y no existe ningún `Pago` en estado `pendiente` ni `aprobado`. También se permite consultar/refrescar un `Pago` `pendiente` dentro de la vigencia (`ahora < expira_en` y `ahora < evento.fecha_hora_inicio`); si ya venció o inició/canceló, `CU-06` no confirma y delega cualquier aprobación posterior a `CU-07`. El cobro usa el `monto_total_cop` ya fijado en la reserva (sin reconsultar `ServicioSIA`), las reservas gratuitas de `0 COP` se confirman directamente sin invocar `PasarelaPago`, las fallas técnicas o *timeouts* (`PasarelaPagoError`) no registran un `Pago` `pendiente` para habilitar reintento inmediato dentro del plazo, y el `COMMIT` financiero se cierra antes de invocar `EmitirYEntregarBoletasPort` (`CU-08`) en fase post-*commit* para no revertir cobros aprobados ante fallas externas de emisión o mensajería.
2. **Idempotencia en `CU-07`:** Cada confirmación asíncrona se identifica por `(proveedor_pasarela, referencia_externa)`. Si el `Pago` ya está `aprobado` (con boletas emitidas) o `reembolsado`, el caso de uso responde éxito sin repetir emisión ni reembolso.
3. **Revalidación atómica y compensación en `CU-07`:** Cuando un pago `pendiente` recibe aprobación tras vencer la reserva, el caso de uso abre la transacción descrita en `ADR-002` y valida: (a) `evento.estado == 'publicado'`, (b) `reloj.ahora() < evento.fecha_hora_inicio`, (c) `cupo_disponible >= reserva.cantidad`, (d) `boletas_pagadas_comprador + cupos_reservas_vigentes_otros + reserva.cantidad <= 4` (sumando reservas vigentes y boletas pagadas conforme a `vision.md`, excluyendo la propia reserva vencida), y (e) si la reserva aplicó descuento SIA, que el comprador no tenga ya otra boleta pagada o reserva vigente con descuento SIA en el mismo evento.
   - Si todas se cumplen: reactiva y marca la reserva como `confirmada`, cambia el pago a `aprobado` y, tras confirmar la transacción, emite boletas (`CU-08`).
   - Si alguna falla: solicita `pasarela_pago.solicitar_reembolso(pago)` por la misma pasarela, marca el pago como `reembolsado` y notifica al comprador por `ServicioMensajeria`.
4. **Reserva y cálculo del beneficio SIA (`SUP-04`, `CU-05`):** El derecho al descuento en 1 boleta por evento (50% estudiante o ambos, 30% egresado, redondeado con `ROUND_HALF_EVEN` en `Decimal`) queda fijado en la `Reserva` al crearse sin recálculo posterior en `CU-06`, y se marca ocupado mientras exista una reserva `vigente` no expirada (`expira_en > ahora`) o `confirmada` con descuento aplicado, o una boleta pagada con descuento SIA del mismo documento en ese evento. No se consume ni aplica en localidades de `0 COP` ni ante falla técnica del SIA (`ServicioSIAError`, aplicando 0% con advertencia explícita y preservando el derecho), y se libera automáticamente si la reserva vence (`CU-09`) o el evento se cancela (`CU-10`).

## Consecuencias

- **Positivas:** Garantiza 0% de dobles cobros, 100% de compensaciones automáticas ante conflictos tardíos o cancelaciones y evita abuso concurrente del descuento SIA y del tope de 4 boletas (`EAC-01`, `EAC-04`).
- **Negativas / Trade-offs:** Si una pasarela externa falla temporalmente al procesar un reembolso en `CU-07` o `CU-10`, el adaptador/caso de uso debe registrar el intento fallido en una bitácora de error de compensación (manteniendo los cuatro estados de dominio definidos en el punto 1) para reintento controlado sin perder trazabilidad.
- **Verificación:** Validación escenario por escenario en `validacion.md` (con pasarelas simuladas y `RelojControlable`) cubriendo reintento tras `rechazado`, reintento bloqueado en `pendiente`, confirmación tardía con cupo, confirmación tardía sin cupo o excediendo el tope de 4 boletas, confirmación tardía tras inicio del evento y cancelación de evento.

## Vistas arquitectónicas afectadas

- **Contexto del Sistema:** [`../contexto.md`](../contexto.md) ([`../diagramas/contexto.puml`](../diagramas/contexto.puml)) — Enmarca las interacciones de cobro, notificación asíncrona (`Webhook / HTTPS`), reembolso automático con `Pasarela de pago` y aviso al `Comprador` vía `Servicio de mensajería`.
- **Vista Lógica:** [`../vistas/01-logica.md`](../vistas/01-logica.md) ([`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)) — Formaliza la máquina de estados de `Pago` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`), las transiciones de `Reserva` y la reserva/liberación del beneficio `VinculacionSIA`.
- **Vista de Procesos / Contenedores:** [`../vistas/02-procesos.md`](../vistas/02-procesos.md) ([`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)) — Define la frontera financiera `COMMIT` previa a la emisión post-*commit* sin broker (`DT-03`), el flujo de webhook tardío y la compensación trazable en `API de taquilla` y `PostgreSQL`.
- **Vista de Desarrollo:** [`../vistas/03-desarrollo.md`](../vistas/03-desarrollo.md) ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) — Detalla `Pago` (`EstadoPago`), `EstadoVinculacionSIA`, `ProcesarPago`, `ProcesarConfirmacionTardia`, `CancelarEvento`, `ReceptorConfirmacionPago`, `RepositorioPagosPostgres` y la delegación post-*commit* hacia `EmitirYEntregarBoletasPort`.
- **Vista Física / Despliegue:** [`../vistas/04-fisica.md`](../vistas/04-fisica.md) ([`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)) — Ubica en `taquilla-ucaldas-postgres` los índices de `004_cu06_pagos_indices.sql` (`uq_pago_pendiente_reserva`, `uq_pago_aprobado_reserva`, `uq_pagos_proveedor_referencia`) y la configuración de pasarela/mensajería en `.env`.
- **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1)):**
  - **Principales (`EAC-04`):** [`ESC-02`](../diagramas/secuencias/cu06-procesar-pago.puml) (`CU-06`: máquina de estados, bloqueo de doble cobro en `pendiente`, confirmación `0 COP` y fase post-*commit*), [`ESC-03`](../diagramas/secuencias/cu07-confirmacion-tardia.puml) (`CU-07`: idempotencia por `(proveedor_pasarela, referencia_externa)`, revalidación de las 5 condiciones y reembolso automático) y [`ESC-06`](../diagramas/secuencias/cu10-cancelar-evento.puml) (`CU-10`: transición `aprobado -> reembolsado` y compensación sin revertir la cancelación).
  - **Relacionados:** [`ESC-04`](../diagramas/secuencias/cu08-emitir-entregar-boletas.puml) (`CU-08`: resiliencia post-*commit* sin *rollback* del pago aprobado) y [`ESC-05`](../diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) (`CU-09`: expiración de reservas aun con pago `pendiente` y liberación del beneficio SIA).
