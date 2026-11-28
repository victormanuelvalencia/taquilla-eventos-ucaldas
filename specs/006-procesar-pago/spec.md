# language: es
# Traza: CU-06, CU-08, OB-02, OB-03, OB-04, RT-02, RT-05, RT-06, RN-01, SUP-02, SUP-03, EAC-02, EAC-03, EAC-04, EAC-06, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007
# Nota de glosario: docs/arquitectura.md está pendiente en Semana 0; se usan los términos de dominio de AGENTS.md, docs/vision.md, docs/drivers.md, docs/adr/ y docs/vistas/01-logica.puml.
Característica: Procesar y reintentar pago de reserva
  Como Comprador
  Quiero pagar una reserva temporal vigente o reintentar un pago rechazado mediante la pasarela de pago configurada sin crear cuenta ni contraseña
  Para confirmar mi compra dentro del plazo de 10 minutos antes del inicio del evento y recibir mis boletas con código QR sin riesgo de doble cobro

  Escenario: Procesar pago aprobado en el primer intento y emitir boletas con código QR
    Dado que la fecha y hora actual es "2026-12-10 14:03"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP
    Y el comprador "1053800001" con correo "carlos@correo.com" y celular "3001234567" tiene una reserva en estado "vigente" por 2 boletas en "Platea" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10", monto total de 90000 COP, 0% de descuento del SIA y sin intentos de pago previos
    Y la pasarela de pago configurada responderá con estado "aprobado" y referencia externa "REF-A-001"
    Cuando el comprador procesa el pago de esa reserva sin cuenta ni contraseña
    Entonces el sistema solicita el cobro de 90000 COP a la pasarela de pago configurada y registra el pago en estado "aprobado" asociado al proveedor configurado y la referencia "REF-A-001"
    Y cambia el estado de la reserva a "confirmada" manteniendo ocupados los 2 cupos en "Platea"
    Y ordena emitir 2 boletas individuales con código único aleatorio no consecutivo e imagen de código QR, mostrándolas de inmediato al comprador y enviándolas por el servicio de mensajería

  Escenario: Cobrar exactamente el monto fijado con descuento del SIA en la reserva sin recalcularlo al pagar
    Dado que la fecha y hora actual es "2026-12-10 14:04"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP
    Y el comprador "1053800101" tiene una reserva en estado "vigente" por 2 boletas en "Platea" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10", descuento del SIA del 50% en 1 boleta y monto total fijado en 67500 COP, sin pagos previos
    Y la vinculación del documento "1053800101" en el SIA cambió posteriormente y la pasarela de pago configurada responderá con estado "aprobado" y referencia "REF-A-002"
    Cuando el comprador procesa el pago de esa reserva
    Entonces el sistema solicita el cobro exacto de 67500 COP sin consultar nuevamente el SIA ni modificar el descuento ni el monto total de la reserva
    Y registra el pago en estado "aprobado" por 67500 COP, confirma la reserva y ordena la emisión y entrega de las 2 boletas con código QR

  Escenario: Confirmar reserva de una localidad gratuita de precio cero en COP sin invocar la pasarela de pago
    Dado que la fecha y hora actual es "2026-12-10 14:03"
    Y el evento "Conferencia Arquitectura Cultural" está en estado "publicado" con inicio el "2026-12-16 10:00" y tiene la localidad "Entrada libre" con precio 0 COP
    Y el comprador "1053800001" tiene una reserva en estado "vigente" por 2 boletas en "Entrada libre" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y monto total de 0 COP
    Cuando el comprador confirma la reserva gratuita de 0 COP sin cuenta ni contraseña
    Entonces el sistema cambia la reserva a estado "confirmada" por 0 COP sin invocar la pasarela de pago
    Y ordena emitir 2 boletas individuales con código único aleatorio no consecutivo e imagen de código QR, mostrándolas de inmediato al comprador y enviándolas por el servicio de mensajería

  Escenario: Registrar pago rechazado manteniendo la reserva vigente con su plazo original de 10 minutos
    Dado que la fecha y hora actual es "2026-12-10 14:04"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" por 2 boletas en "Platea" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y monto total de 90000 COP, sin pagos previos
    Y la pasarela de pago configurada responderá con estado "rechazado" y referencia "REF-A-003"
    Cuando el comprador procesa el pago de la reserva
    Entonces el sistema registra ese intento de pago en estado "rechazado" con referencia "REF-A-003" como estado terminal
    Y mantiene la reserva en estado "vigente" conservando intacta su hora límite de expiración "2026-12-10 14:10" sin reiniciar ni extender los 10 minutos
    Y mantiene apartados los 2 cupos en "Platea", no emite boletas ni envía boletas por mensajería e informa al comprador que el pago fue rechazado y puede reintentar antes de las "2026-12-10 14:10"

  Escenario: Reintentar pago después de un intento rechazado y aprobar dentro del plazo vigente
    Dado que la fecha y hora actual es "2026-12-10 14:07"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y monto total de 90000 COP
    Y esa reserva tiene 1 intento previo de pago en estado "rechazado" ("REF-A-003") y ningún pago en estado "pendiente" ni "aprobado"
    Y la pasarela de pago configurada responderá con estado "aprobado" y referencia "REF-A-004"
    Cuando el comprador reintenta el pago de la reserva a las "2026-12-10 14:07"
    Entonces el sistema conserva el pago previo en estado "rechazado" ("REF-A-003") y registra un nuevo pago en estado "aprobado" con referencia "REF-A-004"
    Y cambia la reserva a estado "confirmada" y ordena emitir y entregar las 2 boletas con código QR

  Escenario: Permitir múltiples reintentos mientras la reserva siga vigente y los intentos previos hayan sido rechazados
    Dado que la fecha y hora actual es "2026-12-10 14:08"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" con expiración el "2026-12-10 14:10", monto total de 90000 COP y 2 intentos previos de pago en estado "rechazado" ("REF-A-005" y "REF-A-006")
    Y la pasarela de pago configurada responderá con estado "aprobado" y referencia "REF-A-007"
    Cuando el comprador realiza un tercer intento de pago sobre la reserva a las "2026-12-10 14:08"
    Entonces el sistema acepta el reintento, registra el nuevo pago en estado "aprobado" ("REF-A-007") conservando los 2 pagos rechazados anteriores, confirma la reserva y ordena la emisión y entrega de las boletas con código QR

  Escenario: Registrar pago pendiente manteniendo vigente el plazo original de 10 minutos sin emitir boletas
    Dado que la fecha y hora actual es "2026-12-10 14:02"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" por 2 boletas creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y monto total de 90000 COP, sin pagos previos
    Y la pasarela de pago configurada responderá con estado "pendiente" y referencia "REF-A-008"
    Cuando el comprador procesa el pago de la reserva
    Entonces el sistema registra el pago en estado "pendiente" con referencia "REF-A-008"
    Y mantiene la reserva en estado "vigente" conservando exactamente la fecha de expiración original "2026-12-10 14:10" (el plazo de 10 minutos sigue corriendo aunque el pago esté pendiente)
    Y no emite boletas todavía e informa al comprador que el pago está pendiente de confirmación y que no puede reintentar sobre esa reserva mientras continúe pendiente

  Escenario: Reintentar tras pago rechazado y quedar en estado pendiente conservando el plazo original y bloqueando futuros reintentos
    Dado que la fecha y hora actual es "2026-12-10 14:06"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y 1 pago previo en estado "rechazado" ("REF-A-003")
    Y la pasarela de pago configurada responderá con estado "pendiente" y referencia "REF-A-009"
    Cuando el comprador reintenta el pago a las "2026-12-10 14:06" y luego intenta pagar nuevamente a las "2026-12-10 14:07"
    Entonces el primer reintento registra un nuevo pago en estado "pendiente" ("REF-A-009") conservando la expiración "2026-12-10 14:10"
    Y el intento posterior de las "2026-12-10 14:07" es rechazado por existir un pago en estado "pendiente" sin invocar la pasarela de pago

  Escenario: Consultar un pago pendiente que continúa pendiente mientras la reserva sigue vigente
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y un pago en estado "pendiente" con referencia "REF-A-008"
    Y al consultar la referencia "REF-A-008" la pasarela de pago configurada responde que el pago continúa en estado "pendiente"
    Cuando el comprador consulta o refresca el estado del pago de esa reserva a las "2026-12-10 14:05"
    Entonces el sistema mantiene el pago "REF-A-008" en estado "pendiente" y conserva la reserva en estado "vigente" con expiración "2026-12-10 14:10"
    Y no emite boletas y mantiene bloqueado cualquier nuevo intento de cobro sobre esa reserva

  Escenario: Consultar un pago pendiente que pasó a rechazado y habilitar reintento dentro del plazo vigente
    Dado que la fecha y hora actual es "2026-12-10 14:06"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y un pago en estado "pendiente" con referencia "REF-A-008"
    Y al consultar la referencia "REF-A-008" la pasarela de pago configurada reporta que el pago pasó a estado "rechazado"
    Cuando el comprador consulta o refresca el estado del pago a las "2026-12-10 14:06"
    Entonces el sistema transiciona el pago "REF-A-008" a estado "rechazado" y mantiene la reserva en estado "vigente" conservando la expiración "2026-12-10 14:10"
    Y habilita al comprador para reintentar el pago dentro del tiempo restante hasta las "2026-12-10 14:10" sin emitir boletas todavía

  Escenario: Consultar un pago pendiente que pasó a aprobado dentro del plazo vigente y emitir boletas con código QR
    Dado que la fecha y hora actual es "2026-12-10 14:06"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" por 2 boletas con expiración el "2026-12-10 14:10", monto total de 90000 COP y un pago en estado "pendiente" con referencia "REF-A-008"
    Y al consultar la referencia "REF-A-008" la pasarela de pago configurada reporta que el pago pasó a estado "aprobado"
    Cuando el comprador consulta o refresca el estado del pago a las "2026-12-10 14:06"
    Entonces el sistema transiciona el pago "REF-A-008" a estado "aprobado" sin generar ningún cobro adicional
    Y cambia la reserva a estado "confirmada" y ordena emitir y entregar las 2 boletas individuales con código único aleatorio e imagen de código QR

  Escenario: No confirmar compra al consultar un pago pendiente cuando la reserva ya venció
    Dado que la fecha y hora actual es "2026-12-10 14:10"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tuvo una reserva creada el "2026-12-10 14:00" con expiración exacta a las "2026-12-10 14:10" y un pago registrado en estado "pendiente" con referencia "REF-A-008"
    Cuando se consulta el estado del pago de esa reserva a las "2026-12-10 14:10"
    Entonces el sistema no confirma la reserva ni ordena emitir boletas por haber vencido el plazo de 10 minutos
    Y delega cualquier aprobación posterior al vencimiento al flujo de confirmación tardía sin habilitar nuevos intentos de pago

  Escenario: No confirmar compra al consultar un pago pendiente cuando el evento ya alcanzó su hora de inicio
    Dado que la fecha y hora actual es "2026-12-15 19:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio exacto el "2026-12-15 19:00"
    Y el comprador "1053800001" creó a las "2026-12-15 18:54" una reserva con expiración el "2026-12-15 19:04" y un pago registrado en estado "pendiente" con referencia "REF-A-011"
    Cuando se consulta el estado del pago de esa reserva a las "2026-12-15 19:00"
    Entonces el sistema no confirma la reserva ni ordena emitir boletas por haber llegado la hora de inicio del evento
    Y delega cualquier aprobación posterior al inicio del evento al flujo de confirmación tardía sin habilitar nuevos intentos de pago

  Escenario: EAC-04 - Bloquear reintento de pago sobre una reserva con pago en estado pendiente evitando doble cobro
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" con expiración el "2026-12-10 14:10" que ya posee un pago en estado "pendiente" con referencia "REF-A-008"
    Cuando el comprador intenta procesar o reintentar un nuevo pago sobre esa misma reserva
    Entonces el sistema bloquea el nuevo intento indicando que la reserva tiene un pago en estado "pendiente" en curso
    Y no invoca la pasarela de pago ni crea otro pago ni emite boletas, garantizando 0% de cobros duplicados sobre reservas con pago pendiente

  Escenario: EAC-04 - Evitar cobros duplicados ante solicitudes concurrentes de pago sobre la misma reserva
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" con expiración el "2026-12-10 14:10", monto total de 90000 COP y sin pagos en estado "pendiente" ni "aprobado"
    Cuando el comprador envía simultáneamente 2 solicitudes concurrentes de pago para esa misma reserva
    Entonces el sistema ejecuta exactamente 1 intento de cobro ante la pasarela de pago configurada y rechaza de forma controlada la solicitud concurrente duplicada
    Y registra como máximo 1 pago en estado "pendiente" o "aprobado" sobre la reserva, garantizando 0% de cobros duplicados

  Escenario: Bloquear nuevo intento de pago cuando la reserva ya está confirmada con un pago aprobado
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "confirmada" con 1 pago en estado "aprobado" ("REF-A-001") y sus 2 boletas emitidas
    Cuando el comprador intenta iniciar o reintentar un pago sobre esa misma reserva
    Entonces el sistema rechaza la operación indicando que la reserva ya fue pagada y confirmada
    Y no invoca la pasarela de pago, no registra nuevos pagos ni emite boletas duplicadas, garantizando 0% de cobros duplicados

  Escenario: Rechazar pago de una reserva inexistente
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y no existe ninguna reserva registrada con el identificador solicitado
    Cuando el comprador intenta procesar un pago para ese identificador de reserva inexistente
    Entonces el sistema rechaza la operación indicando que la reserva solicitada no existe
    Y no invoca la pasarela de pago ni registra ningún pago

  Escenario: Rechazar pago cuando la reserva alcanzó o superó su plazo de vigencia de 10 minutos
    Dado que la fecha y hora actual es "2026-12-10 14:10"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tuvo una reserva creada el "2026-12-10 14:00" cuya vigencia expiró exactamente a las "2026-12-10 14:10" sin pagos en estado "pendiente" ni "aprobado"
    Cuando el comprador intenta procesar el pago de esa reserva a las "2026-12-10 14:10"
    Entonces el sistema rechaza el pago indicando que la reserva expiró al cumplirse su plazo de 10 minutos
    Y no invoca la pasarela de pago, no registra ningún pago y no emite boletas

  Escenario: Rechazar reintento tras un pago rechazado cuando ya venció el plazo de 10 minutos
    Dado que la fecha y hora actual es "2026-12-10 14:11"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tuvo una reserva creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y 1 pago previo en estado "rechazado" registrado a las "2026-12-10 14:04"
    Cuando el comprador intenta reintentar el pago de esa reserva a las "2026-12-10 14:11"
    Entonces el sistema rechaza el reintento indicando que la reserva ya venció y no puede pagarse
    Y no invoca la pasarela de pago, conserva sin nuevos intentos el historial de pagos y no emite boletas

  Escenario: Rechazar pago de una reserva en estado anulada
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el comprador "1053800001" tuvo una reserva que se encuentra en estado "anulada"
    Cuando el comprador intenta procesar el pago sobre esa reserva anulada
    Entonces el sistema rechaza la operación indicando que la reserva está anulada y no admite pagos
    Y no invoca la pasarela de pago ni registra ningún pago

  Escenario: Rechazar pago de una reserva cuyo pago previo está en estado reembolsado
    Dado que la fecha y hora actual es "2026-12-10 14:20"
    Y el comprador "1053800001" tuvo una reserva cuyo pago previo quedó en estado terminal "reembolsado"
    Cuando el comprador intenta iniciar o reintentar un pago sobre esa misma reserva
    Entonces el sistema rechaza la operación indicando que la reserva no se encuentra vigente y su pago ya fue reembolsado
    Y no invoca la pasarela de pago ni registra nuevos pagos

  Escenario: Rechazar pago desde la hora de inicio del evento aunque no hayan transcurrido los 10 minutos de la reserva
    Dado que la fecha y hora actual es "2026-12-15 19:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio exacto el "2026-12-15 19:00"
    Y el comprador "1053800001" creó a las "2026-12-15 18:54" una reserva en estado "vigente" con expiración el "2026-12-15 19:04" y sin pagos en estado "pendiente" ni "aprobado"
    Cuando el comprador intenta procesar o reintentar el pago de esa reserva a las "2026-12-15 19:00"
    Entonces el sistema rechaza el pago indicando que los pagos y las ventas cerraron al iniciar el evento
    Y no invoca la pasarela de pago, no registra ningún pago y no emite boletas

  Escenario: Rechazar pago cuando el evento asociado se encuentra en estado cancelado
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Obra de Teatro Clásico" pasó a estado "cancelado"
    Y existía una reserva creada a las "2026-12-10 14:00" para ese evento
    Cuando el comprador intenta procesar o reintentar el pago de esa reserva
    Entonces el sistema rechaza el pago indicando que el evento fue cancelado y no admite pagos
    Y no invoca la pasarela de pago ni emite boletas

  Escenario: Manejar falla técnica o tiempo de espera agotado de la pasarela de pago sin bloquear el reintento inmediato
    Dado que la fecha y hora actual es "2026-12-10 14:03"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" creada el "2026-12-10 14:00" con expiración el "2026-12-10 14:10" y monto total de 90000 COP, sin pagos previos
    Y la pasarela de pago configurada presenta una falla técnica o agota su tiempo de espera sin devolver respuesta válida ni referencia externa
    Cuando el comprador intenta procesar el pago de la reserva a las "2026-12-10 14:03"
    Entonces el sistema no registra ningún pago en estado "pendiente" ni emite boletas
    Y mantiene la reserva en estado "vigente" conservando su expiración original "2026-12-10 14:10"
    Y retorna un error controlado informando que no fue posible comunicarse con la pasarela de pago para que el comprador pueda reintentar de inmediato dentro del plazo vigente

  Escenario: Permitir reintentar de inmediato tras una falla técnica de la pasarela y aprobar al restablecerse la comunicación
    Dado que la fecha y hora actual es "2026-12-10 14:04"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" con expiración el "2026-12-10 14:10" y monto total de 90000 COP tras un intento previo fallido por indisponibilidad técnica de la pasarela sin registro de pago "pendiente"
    Y la pasarela de pago configurada responde ahora con estado "aprobado" y referencia "REF-A-012"
    Cuando el comprador reintenta el pago de la reserva a las "2026-12-10 14:04"
    Entonces el sistema acepta el reintento sin bloqueo, registra el pago en estado "aprobado" ("REF-A-012"), confirma la reserva y ordena emitir y entregar las boletas con código QR

  Escenario: EAC-02 - Sustituir la pasarela de pago por configuración sin modificar el núcleo
    Dado que los casos de uso del núcleo están implementados con dos implementaciones intercambiables de pasarela de pago configurables ("pasarela A" y "pasarela B")
    Y la fecha y hora actual es "2026-12-10 14:03" con una reserva vigente por 2 boletas y monto total de 90000 COP en "Festival de Música Andina" ("2026-12-15 19:00") procesada inicialmente con "pasarela A"
    Cuando el equipo de desarrollo sustituye la pasarela activa de "pasarela A" a "pasarela B" cambiando únicamente archivos de configuración o variables de entorno y un comprador procesa un pago aprobado para una segunda reserva vigente de 90000 COP
    Entonces el sistema procesa el cobro a través de "pasarela B", registra el pago en estado "aprobado" con el identificador de proveedor de "pasarela B", confirma la reserva y ordena emitir las 2 boletas con código QR
    Y la sustitución completa se verifica en menos de 1 día hábil con 0 archivos modificados y 0 commits dentro del núcleo (dominio y casos de uso) en el historial de Git

  Escenario: EAC-03 - Verificar de forma determinista el vencimiento de 10 minutos y el cierre de pagos al inicio del evento con reloj controlable
    Dado que el reloj controlable está fijado a las "2026-12-15 18:45"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y localidad "Platea" (precio 45000 COP)
    Y la reserva 1 se creó a las "2026-12-15 18:45" con expiración "2026-12-15 18:55" y tiene 1 pago previo en estado "rechazado", y la reserva 2 se creó a las "2026-12-15 18:52" con expiración "2026-12-15 19:02" sin pagos previos
    Cuando el reloj controlable avanza a las "2026-12-15 18:55" y se intenta reintentar el pago de la reserva 1, y luego avanza a las "2026-12-15 19:00" y se intenta pagar la reserva 2
    Entonces a las "2026-12-15 18:55" el sistema rechaza el reintento sobre la reserva 1 por cumplimiento exacto de los 10 minutos de vigencia
    Y a las "2026-12-15 19:00" el sistema rechaza el pago sobre la reserva 2 por cierre automático al llegar la hora de inicio del evento aun sin haber vencido sus 10 minutos
    Y el 100% de los escenarios temporales se validan de forma reproducible en menos de 2 minutos de ejecución real, con 0 esperas de reloj físico y 0 modificaciones en el núcleo

  Escenario: EAC-06 - Completar pago aprobado sin contraseña y entregar boletas con código QR en menos de 2 segundos
    Dado que la fecha y hora actual es "2026-12-10 14:02"
    Y en el entorno local con datos de demostración cargados el comprador "1053800101" sin cuenta ni contraseña tiene una reserva vigente de 2 boletas por 67500 COP (con descuento SIA aplicado) para el evento "Festival de Música Andina" ("2026-12-15 19:00")
    Y la pasarela de pago configurada responderá con estado "aprobado"
    Cuando el comprador procesa el pago de la reserva sin iniciar sesión ni ingresar contraseñas
    Entonces el sistema aprueba el pago, confirma la reserva y entrega inmediatamente las 2 boletas con código único e imagen de código QR además del envío por el servicio de mensajería
    Y el tiempo de respuesta del servidor en entorno local para procesar el pago es menor a 2 segundos dentro de un flujo completo de consulta, reserva, pago y entrega de código QR menor a 2 minutos
