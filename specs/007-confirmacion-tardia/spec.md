# language: es
# Traza: CU-07, CU-08, OB-01, OB-04, RT-02, RT-03, RT-05, RN-01, SUP-02, SUP-04, EAC-01, EAC-02, EAC-03, EAC-04, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007
# Nota de glosario: Términos de dominio alineados con AGENTS.md, docs/arquitectura.md, docs/vision.md, docs/drivers.md, docs/adr/ y docs/vistas/01-logica.md.
Característica: Procesar confirmación tardía de pago
  Como Pasarela de pago o Sistema
  Quiero procesar de forma atómica e idempotente una confirmación aprobada que llega cuando la reserva asociada ya superó su plazo de 10 minutos
  Para confirmar la compra y emitir boletas con código QR si aún se cumplen todas las reglas de cupo, inicio y tope, o ejecutar reembolso automático y notificar al comprador en caso contrario

  Escenario: Confirmar compra tardía y emitir boletas QR cuando la reserva venció pero aún hay cupo y todas las reglas se cumplen
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene aforo 10 y 4 cupos disponibles
    Y el comprador "1053800001" con correo "carlos@correo.com" y celular "3001234567" tiene una reserva por 2 boletas en "Platea" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" (ya vencida), monto total de 90000 COP, 0% de descuento del SIA y 0 boletas pagadas o reservas vigentes adicionales en ese evento
    Y existe un pago en estado "pendiente" con proveedor "simulada_a" y referencia externa "REF-A-701" asociado a esa reserva
    Cuando la pasarela de pago envía la confirmación tardía aprobada para proveedor "simulada_a" y referencia externa "REF-A-701"
    Entonces el sistema verifica atómicamente que el evento está "publicado" sin iniciar, que hay al menos 2 cupos disponibles y que el comprador no supera el tope de 4 boletas en el evento
    Y reactiva y cambia la reserva a estado "confirmada", transiciona el pago "REF-A-701" a estado "aprobado" y reduce los cupos disponibles de "Platea" de 4 a 2
    Y tras confirmar la transacción ordena emitir y entregar por el servicio de mensajería las 2 boletas individuales con código único aleatorio e imagen de código QR

  Escenario: Confirmar compra tardía con descuento SIA cuando el comprador no ha consumido el beneficio en el evento
    Dado que la fecha y hora actual es "2026-12-10 14:16"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 5 cupos disponibles
    Y el comprador estudiante "1053800101" tiene una reserva vencida por 2 boletas en "Platea" con expiración "2026-12-10 14:10", descuento del SIA del 50% en 1 boleta, monto total de 67500 COP y un pago en estado "pendiente" ("simulada_a", "REF-A-702")
    Y el comprador "1053800101" no posee ninguna otra boleta pagada ni reserva vigente con descuento del SIA en "Festival de Música Andina"
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-702")
    Entonces el sistema confirma la reserva, marca el pago "REF-A-702" como "aprobado" conservando el monto de 67500 COP y emite y envía las 2 boletas con código QR aplicando el beneficio del SIA en 1 boleta

  Escenario: Reembolsar automáticamente y notificar cuando la confirmación tardía llega sin cupo suficiente en la localidad
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene únicamente 1 cupo disponible porque otros compradores reservaron los lugares liberados al vencer el plazo
    Y el comprador "1053800001" tiene una reserva vencida por 2 boletas en "Platea" con pago en estado "pendiente" ("simulada_a", "REF-A-703", monto 90000 COP)
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-703")
    Entonces el sistema rechaza la emisión de boletas manteniendo el cupo disponible de "Platea" intacto en 1 (0% sobreventa) y la reserva sin confirmar
    Y solicita el reembolso automático de 90000 COP a la misma pasarela "simulada_a" con referencia "REF-A-703", transiciona el pago a estado terminal "reembolsado"
    Y notifica al comprador "1053800001" por el servicio de mensajería informando la falta de cupo y el reembolso automático ejecutado

  Escenario: Reembolsar automáticamente y notificar cuando la confirmación tardía llega después de la hora de inicio del evento
    Dado que la fecha y hora actual es "2026-12-15 19:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio exacto el "2026-12-15 19:00" y la localidad "Platea" aún tiene 20 cupos disponibles
    Y el comprador "1053800001" tiene una reserva vencida por 2 boletas con pago en estado "pendiente" ("simulada_a", "REF-A-704", monto 90000 COP)
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-704") a las "2026-12-15 19:00"
    Entonces el sistema no confirma la reserva ni emite boletas por haberse alcanzado la hora de inicio del evento
    Y solicita el reembolso automático por la misma pasarela "simulada_a", marca el pago como "reembolsado" y notifica al comprador por el servicio de mensajería

  Escenario: Reembolsar automáticamente y notificar cuando el evento fue cancelado antes de la confirmación tardía
    Dado que la fecha y hora actual es "2026-12-10 14:18"
    Y el evento "Obra de Teatro Clásico" pasó a estado "cancelado"
    Y el comprador "1053800001" tiene una reserva por 2 boletas con pago en estado "pendiente" ("simulada_b", "REF-B-705", monto 50000 COP)
    Cuando llega la confirmación tardía aprobada para ("simulada_b", "REF-B-705")
    Entonces el sistema no emite boletas, solicita el reembolso automático de 50000 COP específicamente a la pasarela "simulada_b", actualiza el pago a estado "reembolsado" y notifica al comprador

  Escenario: Reembolsar automáticamente cuando confirmar la reserva tardía excedería el tope acumulado de 4 boletas por comprador y evento
    Dado que la fecha y hora actual es "2026-12-10 14:20"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 10 cupos disponibles
    Y el comprador "1053800001" tiene una reserva vencida por 2 boletas con pago en estado "pendiente" ("simulada_a", "REF-A-706", monto 90000 COP)
    Y tras vencer esa reserva el comprador "1053800001" adquirió 3 boletas adicionales (sumando reservas vigentes y boletas pagadas) en el mismo evento
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-706")
    Entonces el sistema detecta que 3 + 2 supera el tope máximo de 4 boletas por comprador y evento
    Y rechaza la confirmación sin emitir boletas, ejecuta reembolso automático por la pasarela "simulada_a", marca el pago como "reembolsado" y notifica al comprador

  Escenario: Reembolsar automáticamente cuando la reserva tardía incluía descuento SIA y el comprador ya ocupó el beneficio en el mismo evento
    Dado que la fecha y hora actual es "2026-12-10 14:22"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 10 cupos disponibles
    Y el comprador estudiante "1053800101" tiene una reserva vencida por 1 boleta con descuento SIA del 50% y pago en estado "pendiente" ("simulada_a", "REF-A-707", monto 22500 COP)
    Y tras vencer esa reserva el comprador "1053800101" creó y confirmó otra reserva de 1 boleta usando su descuento SIA del 50% en el mismo evento
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-707")
    Entonces el sistema detecta duplicación del beneficio institucional SIA en el mismo evento
    Y no confirma ni emite boletas, solicita reembolso automático de 22500 COP por "simulada_a", marca el pago como "reembolsado" y notifica al comprador

  Escenario: Procesar de forma idempotente una confirmación tardía duplicada cuando el pago ya está aprobado con boletas emitidas
    Dado que la fecha y hora actual es "2026-12-10 14:25"
    Y el pago ("simulada_a", "REF-A-701") ya se encuentra en estado "aprobado" con su reserva "confirmada" y sus 2 boletas emitidas en la base de datos
    Cuando la pasarela de pago reenvía exactamente la misma notificación de confirmación tardía para ("simulada_a", "REF-A-701")
    Entonces el sistema responde éxito idempotente sin emitir boletas duplicadas, sin descontar cupos adicionales y sin solicitar reembolso

  Escenario: Procesar de forma idempotente una confirmación tardía duplicada cuando el pago ya está reembolsado
    Dado que la fecha y hora actual es "2026-12-10 14:26"
    Y el pago ("simulada_a", "REF-A-703") ya se encuentra en estado terminal "reembolsado"
    Cuando la pasarela de pago reenvía la notificación de confirmación tardía para ("simulada_a", "REF-A-703")
    Entonces el sistema responde éxito idempotente sin repetir la orden de reembolso en la pasarela ni enviar notificaciones duplicadas

  Escenario: Completar emisión de boletas de forma idempotente si el pago tardío ya estaba aprobado pero sin boletas por falla post-commit previa
    Dado que la fecha y hora actual es "2026-12-10 14:27"
    Y el pago ("simulada_a", "REF-A-708") ya está en estado "aprobado" y su reserva está en estado "confirmada", pero aún tiene 0 boletas persistidas debido a una falla post-commit anterior
    Cuando la pasarela de pago reenvía la confirmación tardía para ("simulada_a", "REF-A-708")
    Entonces el sistema no repite el cobro ni altera el pago aprobado y delega la emisión y entrega de las boletas faltantes por el servicio de mensajería

  Escenario: Rechazar confirmación tardía para un proveedor y referencia externa inexistentes
    Dado que no existe ningún pago registrado para el par ("simulada_a", "REF-INEXISTENTE-999")
    Cuando se recibe una confirmación tardía para ("simulada_a", "REF-INEXISTENTE-999")
    Entonces el sistema rechaza la notificación informando que el pago no existe, sin alterar reservas ni invocar reembolso o mensajería

  Escenario: Preservar compra aprobada ante falla externa del servicio de mensajería en fase post-commit
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y el pago tardío ("simulada_a", "REF-A-709") cumple todas las condiciones de revalidación y el servicio de mensajería configurado falla técnicamente al enviar las boletas
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-709")
    Entonces el sistema mantiene el pago en estado "aprobado", la reserva en estado "confirmada" y las boletas persistidas sin revertir la transacción financiera
    Y registra una advertencia controlada de entrega en bitácora para seguimiento

  Escenario: Registrar en bitácora de compensación cuando falla técnicamente la solicitud de reembolso automático en la pasarela
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y la confirmación tardía para ("simulada_a", "REF-A-710") no puede confirmarse por falta de cupo en la localidad
    Y la pasarela "simulada_a" presenta una falla técnica o tiempo de espera agotado al recibir la solicitud de reembolso
    Cuando llega la confirmación tardía aprobada para ("simulada_a", "REF-A-710")
    Entonces el sistema no emite boletas ni consume cupos de la localidad
    Y registra el intento fallido de compensación en la bitácora de compensación manteniendo trazabilidad del pago ("simulada_a", "REF-A-710") para reintento controlado

  Escenario: EAC-01 - Garantizar 0% de sobreventa ante confirmación tardía concurrente con nuevas reservas sobre los últimos cupos
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y la localidad "Platea" del evento "Festival de Música Andina" tiene exactamente 2 cupos disponibles
    Y existe una reserva vencida por 2 boletas con pago pendiente ("simulada_a", "REF-A-711")
    Cuando llegan simultáneamente la confirmación tardía de ("simulada_a", "REF-A-711") por 2 boletas y 5 solicitudes concurrentes de nueva reserva por 2 boletas cada una sobre "Platea"
    Entonces el sistema serializa las operaciones mediante bloqueo transaccional en orden determinista y confirma únicamente las solicitudes que caben en los 2 cupos reales (0% de sobreventa)
    Y si la confirmación tardía queda sin cupo, ejecuta el reembolso automático y la notificación al comprador correspondiente

  Escenario: EAC-04 - Evitar emisión o reembolso duplicado ante notificaciones simultáneas idénticas de la pasarela
    Dado que el pago ("simulada_a", "REF-A-712") se encuentra en estado "pendiente" asociado a una reserva vencida
    Cuando la pasarela de pago envía simultáneamente 2 notificaciones idénticas de confirmación tardía para ("simulada_a", "REF-A-712")
    Entonces el sistema procesa la confirmación exactamente 1 vez (re-verificando el estado del pago tras adquirir bloqueos) y responde éxito idempotente a la notificación duplicada con 0% de boletas o reembolsos duplicados

  Escenario: EAC-02 - Ejecutar reembolso por la pasarela original y notificar por el servicio de mensajería configurado sin modificar el núcleo
    Dado que existen un pago pendiente originado en "simulada_a" ("REF-A-713") y otro originado en "simulada_b" ("REF-B-714") cuyas reservas vencidas ya no tienen cupo
    Y el servicio de mensajería activo se cambia de "consola" a "archivo" editando únicamente variables de entorno
    Cuando llegan las confirmaciones tardías para ("simulada_a", "REF-A-713") y ("simulada_b", "REF-B-714")
    Entonces cada reembolso automático se ejecuta exactamente contra la misma pasarela que originó el cobro y las notificaciones quedan registradas en el nuevo proveedor de mensajería con 0 cambios en el núcleo

  Escenario: EAC-03 - Validar determinísticamente la confirmación tardía tras el vencimiento de 10 minutos y cierre por hora de inicio con reloj controlable
    Dado que el reloj controlable está configurado en modo "controlable"
    Y una reserva de 2 boletas con pago pendiente ("simulada_a", "REF-A-715") se creó a las "2026-12-15 18:45" con expiración "2026-12-15 18:55" para un evento que inicia a las "2026-12-15 19:00"
    Cuando el evaluador adelanta el reloj controlable a las "2026-12-15 18:56" y procesa la confirmación tardía con cupo disponible, y en otro caso adelanta a las "2026-12-15 19:00"
    Entonces a las "2026-12-15 18:56" la confirmación tardía se aprueba y emite boletas, y a las "2026-12-15 19:00" se compensa con reembolso automático y notificación, validando todo en menos de 2 minutos sin esperas reales
