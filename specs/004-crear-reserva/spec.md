# language: es
# Traza: CU-04, OB-01, OB-02, OB-04, RT-03, RT-05, RT-06, RN-01, SUP-03, SUP-04, EAC-01, EAC-03, EAC-06, ADR-001, ADR-002, ADR-003, ADR-006, ADR-007
# Nota de glosario: docs/arquitectura.md está pendiente en Semana 0; se usan los términos de dominio de AGENTS.md, docs/vision.md, docs/drivers.md y docs/vistas/01-logica.puml.
Característica: Crear reserva temporal de boletas
  Como Comprador
  Quiero identificarme sin contraseña con mi documento, correo y celular para apartar entre 1 y 4 boletas de una sola localidad de un evento publicado que no ha iniciado
  Para asegurar temporalmente mis cupos durante 10 minutos respetando el aforo disponible y el tope de 4 boletas por evento antes de efectuar el pago

  Escenario: Crear una reserva temporal sin cuenta ni contraseña dentro del plazo de 10 minutos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" en "Teatro 8 de Junio" y tiene la localidad "Platea" con aforo 120, precio 45000 COP, 0 boletas emitidas y 0 reservas vigentes
    Cuando el comprador solicita una reserva de 3 boletas en la localidad "Platea" del evento "Festival de Música Andina" sin cuenta ni contraseña indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema crea una reserva en estado "vigente" por 3 boletas de "Platea" asociada al comprador "1053800001"
    Y asigna fecha de creación "2026-12-10 14:00" y fecha de expiración "2026-12-10 14:10"
    Y registra el monto total base de 135000 COP
    Y reduce el cupo disponible de la localidad "Platea" a 117 cupos
    Y entrega al comprador el identificador de la reserva, el detalle del evento y localidad, la cantidad de boletas, el monto total en COP y la hora límite de expiración

  Escenario: Crear una reserva temporal en una localidad gratuita de precio cero en COP dentro del tope acumulado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Conferencia Arquitectura Cultural" está en estado "publicado" con inicio el "2026-12-16 10:00" y tiene la localidad "Entrada libre" con aforo 200, precio 0 COP y 200 cupos disponibles
    Y el comprador "1053800001" tiene 0 reservas vigentes y 0 boletas pagadas en ese evento
    Cuando el comprador solicita una reserva de 2 boletas en "Entrada libre" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema crea la reserva en estado "vigente" con monto total de 0 COP y expiración "2026-12-10 14:10"
    Y reduce el cupo disponible de "Entrada libre" a 198 cupos
    Y contabiliza esas 2 boletas dentro del tope máximo de 4 boletas del comprador para ese evento

  Escenario: Permitir múltiples reservas al mismo comprador en distintas localidades dentro del tope acumulado de 4 boletas
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene las localidades "Platea" (precio 45000 COP, 50 cupos disponibles) y "Balcón" (precio 25000 COP, 80 cupos disponibles)
    Y el comprador "1053800001" ya tiene 1 boleta pagada en "Platea" y 1 boleta en una reserva vigente en "Platea" que expira a las "2026-12-10 14:12"
    Cuando el comprador solicita una nueva reserva de 2 boletas en la localidad "Balcón" del mismo evento indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema acepta la reserva porque el total acumulado para el comprador en ese evento alcanza exactamente 4 boletas
    Y crea la reserva en estado "vigente" por 2 boletas con expiración "2026-12-10 14:15" y monto total de 50000 COP
    Y reduce el cupo disponible de "Balcón" a 78 cupos

  Escenario: Contabilizar el tope acumulado de 4 boletas de forma independiente en cada evento publicado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el comprador "1053800001" ya alcanzó 4 boletas entre reservas vigentes y boletas pagadas en el evento "Festival de Música Andina"
    Y existe otro evento "Concierto Sinfónico" en estado "publicado" con inicio el "2026-12-20 19:30" y localidad "General" con precio 30000 COP y 100 cupos disponibles
    Cuando el comprador solicita una reserva de 2 boletas en "General" de "Concierto Sinfónico" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema acepta la reserva porque el tope de 4 boletas aplica por cada evento de forma independiente
    Y crea la reserva en estado "vigente" por 2 boletas con monto total de 60000 COP y reduce el cupo disponible de "General" a 98 cupos

  Escenario: Rechazar reserva cuando un comprador ya registrado ingresa un correo o celular distinto al asociado a su documento
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Balcón" tiene 80 cupos disponibles
    Y el comprador con documento "1053800001" ya se encuentra registrado en el sistema con correo "carlos@correo.com" y celular "3001234567"
    Cuando el comprador intenta crear una reserva de 1 boleta en "Balcón" indicando documento "1053800001", correo "otro@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva por inconsistencia entre el documento y los datos de contacto registrados
    Y no crea la reserva ni modifica los datos registrados del comprador ni los 80 cupos disponibles de "Balcón"

  Escenario: Liberar cupos y el tope acumulado de 4 boletas cuando una reserva previa venció o fue anulada
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con aforo 10, precio 45000 COP y 0 boletas emitidas
    Y el comprador "1053800001" tuvo una reserva de 4 boletas cuya vigencia terminó a las "2026-12-10 14:10" aun conservando un pago en estado "pendiente", además de una reserva en estado "anulada" de 1 boleta
    Cuando el comprador solicita una nueva reserva de 3 boletas en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema excluye la reserva vencida y la reserva anulada del cupo ocupado y del conteo del tope acumulado de 4 boletas
    Y crea la reserva en estado "vigente" por 3 boletas con expiración "2026-12-10 14:25" y monto total de 135000 COP
    Y deja 7 cupos disponibles en la localidad "Platea"

  Escenario: Rechazar reserva cuando la cantidad solicitada es menor a una boleta
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta reservar 0 boletas en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que la cantidad debe estar entre 1 y 4 boletas
    Y no crea ninguna reserva ni modifica los 120 cupos disponibles de "Platea"

  Escenario: Rechazar reserva cuando la cantidad solicitada en una reserva supera 4 boletas
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Y el comprador "1053800001" tiene 0 reservas vigentes y 0 boletas pagadas en ese evento
    Cuando el comprador intenta reservar 5 boletas en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que cada reserva permite entre 1 y 4 boletas
    Y no crea ninguna reserva ni modifica los 120 cupos disponibles de "Platea"

  Escenario: Rechazar reserva cuando supera el tope acumulado de 4 boletas por comprador y evento
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene las localidades "Platea" (50 cupos disponibles) y "Balcón" (80 cupos disponibles)
    Y el comprador "1053800001" ya tiene 2 boletas pagadas en "Platea" y una reserva vigente de 1 boleta en "Balcón" que expira a las "2026-12-10 14:12" con pago en estado "pendiente"
    Cuando el comprador intenta reservar 2 boletas adicionales en "Balcón" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que supera el límite máximo de 4 boletas por comprador para ese evento
    Y no crea la nueva reserva y mantiene intactos los 80 cupos disponibles de "Balcón"

  Escenario: Rechazar reserva cuando la cantidad solicitada supera el cupo disponible de la localidad
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con aforo 20, 16 boletas emitidas y una reserva vigente de 2 boletas que expira a las "2026-12-10 14:08"
    Cuando el comprador "1053800001" intenta reservar 3 boletas en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que no hay cupo suficiente en la localidad "Platea"
    Y no crea ninguna reserva y mantiene exactamente 2 cupos disponibles en "Platea"

  Escenario: Rechazar reserva cuando la localidad está agotada con cero cupos disponibles
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con aforo 20, 16 boletas emitidas y una reserva vigente de 4 boletas que expira a las "2026-12-10 14:08"
    Cuando el comprador "1053800001" intenta reservar 1 boleta en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que la localidad no tiene cupos disponibles
    Y no crea ninguna reserva

  Escenario: Rechazar reserva si la localidad indicada no pertenece al evento o no existe
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" únicamente con la localidad "Platea"
    Y el evento "Concierto Sinfónico" está en estado "publicado" con la localidad "VIP"
    Cuando el comprador "1053800001" intenta crear una reserva de 1 boleta indicando el evento "Festival de Música Andina" y la localidad "VIP" de "Concierto Sinfónico"
    Entonces el sistema rechaza la reserva indicando que la localidad no pertenece al evento seleccionado
    Y no crea ninguna reserva

  Escenario: Rechazar reserva sobre un evento inexistente
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y no existe ningún evento registrado con el identificador solicitado
    Cuando el comprador "1053800001" intenta crear una reserva de 1 boleta para ese evento inexistente
    Entonces el sistema rechaza la reserva indicando que el evento no está disponible para reservar
    Y no crea ninguna reserva

  Escenario: Rechazar reserva sobre un evento en estado borrador
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe el evento "Recital en Preparación" en estado "borrador" con inicio el "2026-12-22 19:00" y localidad "General" de aforo 100
    Cuando el comprador "1053800001" intenta reservar 1 boleta en "General" de "Recital en Preparación"
    Entonces el sistema rechaza la reserva indicando que el evento no está disponible para reservar
    Y no crea ninguna reserva

  Escenario: Rechazar reserva sobre un evento en estado cancelado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe el evento "Obra de Teatro Clásico" en estado "cancelado" con inicio el "2026-12-25 19:00" y localidad "General" de aforo 150
    Cuando el comprador "1053800001" intenta reservar 1 boleta en "General" de "Obra de Teatro Clásico"
    Entonces el sistema rechaza la reserva indicando que el evento no está disponible para reservar
    Y no crea ninguna reserva

  Escenario: Rechazar reserva cuando el evento alcanzó o superó su hora de inicio
    Dado que la fecha y hora actual es "2026-12-15 19:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 50 cupos disponibles
    Cuando el comprador "1053800001" intenta reservar 1 boleta en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que la venta y las reservas cerraron al iniciar el evento
    Y no crea ninguna reserva y mantiene intactos los 50 cupos disponibles

  Escenario: Rechazar reserva cuando faltan datos obligatorios de identificación sin contraseña del comprador
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta reservar 2 boletas en "Platea" ingresando documento "", correo "carlos@correo.com" y celular ""
    Entonces el sistema rechaza la reserva indicando que documento, correo y celular son obligatorios sin requerir contraseña
    Y no crea ninguna reserva

  Escenario: Rechazar reserva cuando el documento contiene caracteres no numéricos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta reservar 1 boleta en "Platea" indicando documento "10538A001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que el documento debe contener únicamente dígitos numéricos entre 5 y 12 caracteres
    Y no crea ninguna reserva ni modifica los 120 cupos disponibles de "Platea"

  Escenario: Rechazar reserva cuando el documento tiene menos de 5 dígitos o más de 12 dígitos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta reservar 1 boleta en "Platea" con documento "1234" y luego con documento "1234567890123", indicando correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema rechaza ambos intentos indicando que el documento debe tener entre 5 y 12 dígitos numéricos
    Y no crea ninguna reserva ni modifica los 120 cupos disponibles de "Platea"

  Escenario: Rechazar reserva cuando el correo electrónico no tiene un formato válido
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta reservar 1 boleta en "Platea" indicando documento "1053800001", correo "carlos-sin-arroba" y celular "3001234567"
    Entonces el sistema rechaza la reserva indicando que el correo debe tener un formato válido de correo electrónico
    Y no crea ninguna reserva ni modifica los 120 cupos disponibles de "Platea"

  Escenario: Rechazar reserva cuando el celular contiene caracteres no numéricos o longitud fuera de 7 a 15 dígitos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta reservar 1 boleta en "Platea" con celular "300-123", luego con "123456" y luego con "1234567890123456", indicando documento "1053800001" y correo "carlos@correo.com"
    Entonces el sistema rechaza los tres intentos indicando que el celular debe contener únicamente dígitos numéricos entre 7 y 15 caracteres
    Y no crea ninguna reserva ni modifica los 120 cupos disponibles de "Platea"

  Escenario: EAC-01 - Garantizar cero sobreventa ante solicitudes concurrentes sobre los últimos cupos disponibles
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con aforo 10, 8 boletas emitidas y 2 cupos disponibles
    Cuando 10 compradores distintos envían simultáneamente 10 solicitudes concurrentes de reserva de 2 boletas cada una para la localidad "Platea"
    Entonces el sistema acepta exactamente 1 solicitud creando una reserva en estado "vigente" por 2 boletas y rechaza las 9 solicitudes excedentes con mensaje claro de cupo insuficiente
    Y garantiza 0% de sobreventa con la suma de boletas emitidas (8) más boletas en reservas vigentes (2) igual al aforo de 10 y 0 cupos disponibles
    Y conserva consistencia íntegra en los registros de reservas y boletas sin exceder el aforo en el 100% de las ejecuciones concurrentes

  Escenario: EAC-01 - Garantizar el tope acumulado de 4 boletas ante solicitudes concurrentes del mismo comprador
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene las localidades "Platea" (45000 COP, 50 cupos disponibles) y "Balcón" (25000 COP, 50 cupos disponibles)
    Y el comprador "1053800001" tiene 0 reservas vigentes y 0 boletas pagadas en ese evento
    Cuando el comprador "1053800001" envía simultáneamente 2 solicitudes concurrentes de reserva de 3 boletas cada una, una en "Platea" y otra en "Balcón"
    Entonces el sistema acepta únicamente 1 de las 2 solicitudes creando una reserva vigente por 3 boletas y rechaza la otra solicitud por superar el tope máximo de 4 boletas para ese evento
    Y garantiza 0% de exceso sobre el límite acumulado de 4 boletas por comprador y evento

  Escenario: EAC-03 - Verificar de forma determinista el vencimiento de 10 minutos y el cierre de reservas al inicio del evento sin esperas reales
    Dado que el reloj controlable está fijado a las "2026-12-15 18:45"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene aforo 4, precio 45000 COP y 4 cupos disponibles
    Y el comprador "1053800001" crea a las "2026-12-15 18:45" una reserva vigente de 4 boletas en "Platea" que expira a las "2026-12-15 18:55"
    Cuando el tiempo simulado avanza con el reloj controlable a las "2026-12-15 18:55" donde el comprador "1053800002" solicita 2 boletas en "Platea", y luego avanza a las "2026-12-15 19:00" donde el comprador "1053800003" solicita 2 boletas en "Platea"
    Entonces a las "2026-12-15 18:55" los 4 cupos de la reserva vencida ya se encuentran liberados y el sistema crea la reserva vigente de 2 boletas para "1053800002" con expiración "2026-12-15 19:05"
    Y a las "2026-12-15 19:00" el sistema rechaza la reserva para "1053800003" por haber alcanzado la hora de inicio del evento
    Y toda la validación temporal se completa de forma determinista en menos de 2 minutos de ejecución real con 0 esperas de reloj físico y 0 modificaciones en la lógica de negocio

  Escenario: EAC-06 - Crear reserva sin cuenta ni contraseña en menos de 2 segundos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" (45000 COP) tiene 120 cupos disponibles en el entorno local con datos de demostración cargados
    Cuando el comprador ingresa sin crear cuenta ni contraseña, ingresa únicamente documento "1053800001", correo "carlos@correo.com" y celular "3001234567" y solicita reservar 2 boletas en "Platea"
    Entonces el sistema crea la reserva vigente por 10 minutos por 2 boletas con monto total de 90000 COP y habilita el paso inmediato al pago
    Y el tiempo de respuesta del servidor en entorno local es menor a 2 segundos para la creación de la reserva dentro de un flujo completo de compra menor a 2 minutos
