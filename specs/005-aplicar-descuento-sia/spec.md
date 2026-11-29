# language: es
# Traza: CU-05, CU-04, OB-01, OB-02, OB-04, RN-01, SUP-01, SUP-03, SUP-04, EAC-01, EAC-06, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-007
# Nota de glosario: docs/arquitectura.md está pendiente en Semana 0; se usan los términos de dominio de AGENTS.md, docs/vision.md, docs/drivers.md y docs/vistas/01-logica.puml.
Característica: Consultar SIA y aplicar descuento institucional
  Como Comprador
  Quiero que el sistema consulte automáticamente mi documento en el SIA al reservar boletas para un evento
  Para obtener el descuento institucional que me corresponda como estudiante o egresado en una boleta por evento sin trámites manuales

  Escenario: Aplicar 50% de descuento del SIA al reservar una boleta para un comprador estudiante
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 120 cupos disponibles
    Y el documento "1053800101" figura en el SIA únicamente como estudiante y no tiene reservas vigentes, confirmadas ni boletas pagadas con descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 1 boleta en "Platea" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema consulta la vinculación del documento "1053800101" en el SIA y reconoce su condición de estudiante
    Y aplica el 50% de descuento institucional (22500 COP de descuento) a esa boleta fijando un monto total de 22500 COP
    Y marca aplicado el descuento institucional del 50% para ese comprador en el evento

  Escenario: Aplicar 50% de descuento del SIA únicamente a una boleta y precio completo a las demás para un comprador estudiante
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 120 cupos disponibles
    Y el documento "1053800101" figura en el SIA únicamente como estudiante y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 3 boletas en "Platea" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema aplica el 50% de descuento institucional únicamente a 1 boleta por valor de 22500 COP y cobra el precio completo de 45000 COP por cada una de las 2 boletas restantes
    Y fija un monto total de 112500 COP registrando el descuento institucional aplicado del 50%

  Escenario: Aplicar 30% de descuento del SIA únicamente a una boleta y precio completo a las demás para un comprador egresado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 120 cupos disponibles
    Y el documento "1053800102" figura en el SIA únicamente como egresado y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 2 boletas en "Platea" indicando documento "1053800102", correo "egresado@ucaldas.edu.co" y celular "3112223344"
    Entonces el sistema consulta la vinculación del documento "1053800102" en el SIA y reconoce su condición de egresado
    Y aplica el 30% de descuento institucional (13500 COP de descuento) únicamente a 1 boleta por valor de 31500 COP y cobra el precio completo de 45000 COP por la segunda boleta
    Y fija un monto total de 76500 COP registrando el descuento institucional aplicado del 30%

  Escenario: Aplicar 50% de descuento del SIA sin acumular porcentajes cuando el comprador es estudiante y egresado simultáneamente
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 120 cupos disponibles
    Y el documento "1053800103" figura en el SIA como estudiante y egresado al mismo tiempo y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 2 boletas en "Platea" indicando documento "1053800103", correo "doble@ucaldas.edu.co" y celular "3123334455"
    Entonces el sistema aplica exactamente el 50% de descuento institucional a 1 boleta por valor de 22500 COP sin acumular el 30% adicional ni duplicar boletas con descuento
    Y cobra el precio completo de 45000 COP por la segunda boleta fijando un monto total de 67500 COP con descuento institucional aplicado del 50%

  Escenario: Aplicar tarifa completa de público general cuando el documento no figura como estudiante ni egresado en el SIA
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 120 cupos disponibles
    Y el documento "1053800001" no figura como estudiante ni como egresado en el SIA
    Cuando el comprador solicita crear una reserva de 3 boletas en "Platea" indicando documento "1053800001", correo "carlos@correo.com" y celular "3001234567"
    Entonces el sistema aplica 0% de descuento institucional (0 COP de descuento) y cobra el precio completo de 45000 COP por cada boleta
    Y fija un monto total de 135000 COP registrando que no se aplicó descuento institucional del SIA

  Escenario: Redondear al entero en COP más cercano cuando el cálculo del descuento SIA produce decimales
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 10002 COP y 100 cupos disponibles
    Y el documento "1053800102" figura en el SIA únicamente como egresado y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 2 boletas en "Platea" indicando documento "1053800102", correo "egresado@ucaldas.edu.co" y celular "3112223344"
    Entonces el sistema calcula el 30% de descuento sobre 10002 COP redondeando al entero en COP más cercano (3001 COP de descuento, 7001 COP por la boleta con descuento) y cobra 10002 COP por la segunda boleta
    Y fija un monto total entero de 17003 COP registrando el descuento institucional aplicado del 30%

  Escenario: Aplicar redondeo bancario al entero par inferior cuando el descuento SIA en COP termina en .5 tras un número par
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 10001 COP y 100 cupos disponibles
    Y el documento "1053800101" figura en el SIA únicamente como estudiante y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 1 boleta en "Platea" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema calcula el 50% de descuento sobre 10001 COP (5000.5 COP) aplicando redondeo bancario al entero par más cercano (5000 COP de descuento)
    Y fija un monto total entero de 5001 COP con descuento institucional aplicado del 50%

  Escenario: Aplicar redondeo bancario al entero par superior cuando el descuento SIA en COP termina en .5 tras un número impar
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Balcón" con precio 10003 COP y 100 cupos disponibles
    Y el documento "1053800101" figura en el SIA únicamente como estudiante y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 1 boleta en "Balcón" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema calcula el 50% de descuento sobre 10003 COP (5001.5 COP) aplicando redondeo bancario al entero par más cercano (5002 COP de descuento)
    Y fija un monto total entero de 5001 COP con descuento institucional aplicado del 50%

  Escenario: No aplicar ni consumir el beneficio de descuento SIA en una localidad gratuita de precio cero en COP
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Conferencia Arquitectura Cultural" está en estado "publicado" con inicio el "2026-12-16 10:00" y tiene la localidad "Entrada libre" con precio 0 COP y 200 cupos disponibles
    Y el documento "1053800101" figura en el SIA como estudiante y no ha consumido su beneficio de descuento SIA en ese evento
    Cuando el comprador solicita crear una reserva de 2 boletas en "Entrada libre" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema fija un monto total de 0 COP con 0% de descuento aplicado
    Y no marca como consumido el beneficio de descuento SIA del comprador para ese evento por tratarse de una localidad con precio 0 COP

  Escenario: Conservar el derecho al descuento SIA en una localidad pagada tras reservar en una localidad gratuita del mismo evento
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Conferencia Arquitectura Cultural" está en estado "publicado" con inicio el "2026-12-16 10:00" y tiene las localidades "Entrada libre" (precio 0 COP, 198 cupos disponibles) y "Preferencial" (precio 40000 COP, 50 cupos disponibles)
    Y el comprador "1053800101" figura en el SIA como estudiante y ya tiene una reserva vigente de 2 boletas en "Entrada libre" (0 COP) sin haber consumido el descuento SIA
    Cuando el comprador solicita crear una nueva reserva de 2 boletas en "Preferencial" del mismo evento indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema aplica el 50% de descuento del SIA a 1 boleta de "Preferencial" (20000 COP de descuento, 20000 COP por esa boleta) y cobra 40000 COP por la segunda boleta
    Y fija un monto total de 60000 COP marcando aplicado el descuento institucional del 50% para ese evento

  Escenario: No repetir el descuento SIA cuando el comprador ya tiene una boleta pagada o reserva confirmada con descuento en el mismo evento
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene las localidades "Platea" (precio 45000 COP, 50 cupos disponibles) y "Balcón" (precio 25000 COP, 80 cupos disponibles)
    Y el comprador "1053800101" figura en el SIA como estudiante y ya tiene 1 boleta pagada proveniente de una reserva confirmada con descuento SIA en "Platea"
    Cuando el comprador solicita crear una nueva reserva de 2 boletas en "Balcón" del mismo evento indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema detecta que el comprador ya utilizó su descuento institucional en ese evento y aplica 0% de descuento SIA
    Y cobra el precio completo de 25000 COP por cada boleta fijando un monto total de 50000 COP sin marcar nuevo descuento SIA

  Escenario: No repetir el descuento SIA mientras exista una reserva vigente con descuento en el mismo evento
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene las localidades "Platea" (precio 45000 COP, 50 cupos disponibles) y "Balcón" (precio 25000 COP, 80 cupos disponibles)
    Y el comprador "1053800101" figura en el SIA como estudiante y tiene una reserva vigente de 1 boleta en "Platea" con descuento SIA aplicado que expira a las "2026-12-10 14:12" y cuyo pago se encuentra en estado "pendiente" o "rechazado"
    Cuando el comprador solicita crear una nueva reserva de 2 boletas en "Balcón" del mismo evento indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema mantiene ocupado el beneficio institucional por la reserva vigente y aplica 0% de descuento SIA a la nueva reserva
    Y cobra el precio completo de 25000 COP por cada boleta fijando un monto total de 50000 COP

  Escenario: Liberar el derecho al descuento SIA cuando una reserva previa del mismo evento venció por plazo de 10 minutos
    Dado que la fecha y hora actual es "2026-12-10 14:15"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 50 cupos disponibles
    Y el comprador "1053800101" figura en el SIA como estudiante, tuvo una reserva de 2 boletas con descuento SIA cuya vigencia expiró a las "2026-12-10 14:10" aun conservando un pago en estado "pendiente", y no tiene otras reservas vigentes ni boletas pagadas con descuento SIA en ese evento
    Cuando el comprador solicita crear una nueva reserva de 2 boletas en "Platea" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema excluye la reserva vencida de la ocupación del beneficio institucional
    Y vuelve a aplicar el 50% de descuento SIA a 1 boleta por valor de 22500 COP y cobra 45000 COP por la segunda boleta fijando un monto total de 67500 COP

  Escenario: Liberar el derecho al descuento SIA cuando una reserva previa del mismo evento fue anulada
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 50 cupos disponibles
    Y el comprador "1053800102" figura en el SIA como egresado, tuvo una reserva de 1 boleta con descuento SIA en estado "anulada" y no tiene reservas vigentes ni boletas pagadas con descuento SIA en ese evento
    Cuando el comprador solicita crear una nueva reserva de 2 boletas en "Platea" indicando documento "1053800102", correo "egresado@ucaldas.edu.co" y celular "3112223344"
    Entonces el sistema excluye la reserva anulada de la ocupación del beneficio institucional
    Y aplica el 30% de descuento SIA a 1 boleta por valor de 31500 COP y cobra 45000 COP por la segunda boleta fijando un monto total de 76500 COP

  Escenario: Aplicar el descuento del SIA de forma independiente en otro evento publicado distinto
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el comprador "1053800101" figura en el SIA como estudiante y ya utilizó su descuento institucional en el evento "Festival de Música Andina"
    Y existe otro evento "Concierto Sinfónico" en estado "publicado" con inicio el "2026-12-20 19:30" y localidad "General" con precio 30000 COP y 100 cupos disponibles
    Cuando el comprador solicita crear una reserva de 1 boleta en "General" de "Concierto Sinfónico" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema aplica el 50% de descuento SIA en "Concierto Sinfónico" fijando un monto total de 15000 COP sin bloquear el beneficio por haberlo usado en otro evento

  Escenario: Mantener fijo el descuento SIA aplicado a una reserva vigente aunque cambie la vinculación en el SIA antes del pago
    Dado que a las "2026-12-10 14:00" el comprador "1053800101" figuraba como estudiante en el SIA y creó una reserva vigente hasta las "2026-12-10 14:10" por 2 boletas en "Platea" (45000 COP) con 50% de descuento SIA y monto total fijado en 67500 COP
    Y a las "2026-12-10 14:05" el documento "1053800101" deja de figurar como estudiante en el SIA
    Cuando la reserva vigente continúa hacia el proceso de pago a las "2026-12-10 14:05"
    Entonces el sistema conserva intactos el porcentaje de descuento del 50% y el monto total de 67500 COP fijados al momento de crear la reserva sin recalcular la tarifa ante el SIA

  Escenario: Aplicar tarifa de público general con advertencia explícita ante indisponibilidad técnica del servicio SIA
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene la localidad "Platea" con precio 45000 COP y 120 cupos disponibles
    Y el servicio SIA presenta una falla o indisponibilidad técnica al consultar el documento "1053800101"
    Cuando el comprador solicita crear una reserva de 2 boletas en "Platea" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema no bloquea la reserva y aplica 0% de descuento con tarifa de público general fijando un monto total de 90000 COP
    Y entrega al comprador una advertencia explícita informando que no fue posible validar su descuento en el SIA y que se aplicó tarifa completa
    Y no marca como consumido el beneficio de descuento SIA del comprador para ese evento

  Escenario: Conservar el derecho al descuento SIA en una nueva reserva tras recuperarse el servicio SIA sin modificar la reserva previa
    Dado que a las "2026-12-10 14:00" el comprador "1053800101" creó una reserva vigente de 2 boletas en "Platea" (45000 COP) con monto total de 90000 COP por indisponibilidad técnica del SIA y sin consumir el beneficio institucional
    Y a las "2026-12-10 14:05" el servicio SIA se recupera y el documento "1053800101" figura como estudiante en el SIA
    Cuando el comprador solicita crear una nueva reserva de 1 boleta en "Platea" del mismo evento a las "2026-12-10 14:05" indicando documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122"
    Entonces el sistema aplica el 50% de descuento institucional a esa boleta fijando un monto total de 22500 COP para la nueva reserva y marca aplicado el descuento SIA del 50%
    Y mantiene sin cambios el monto total de 90000 COP y el 0% de descuento de la primera reserva creada durante la indisponibilidad del SIA

  Escenario: Rechazar la consulta de descuento SIA cuando el documento del comprador está vacío o tiene formato inválido
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene 120 cupos disponibles
    Cuando el comprador intenta solicitar el cálculo de reserva con documento "", con documento "10538A001", con documento "1234" o con documento "1234567890123"
    Entonces el sistema rechaza la solicitud indicando que el documento es obligatorio y debe contener únicamente entre 5 y 12 dígitos numéricos
    Y no consulta ni aplica descuento institucional del SIA

  Escenario: EAC-01 - Garantizar aplicación única del descuento del SIA ante solicitudes concurrentes del mismo comprador
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y tiene las localidades "Platea" (45000 COP, 50 cupos disponibles) y "Balcón" (25000 COP, 50 cupos disponibles)
    Y el comprador "1053800101" es estudiante en el SIA y tiene 0 reservas vigentes y 0 boletas pagadas en ese evento
    Cuando el comprador "1053800101" envía simultáneamente 2 solicitudes concurrentes de reserva de 2 boletas cada una, una en "Platea" y otra en "Balcón"
    Entonces el sistema procesa ambas dentro del tope de 4 boletas aplicando el descuento SIA del 50% únicamente a 1 boleta en una de las dos reservas y tarifa completa (0% de descuento) en la otra reserva
    Y garantiza que el comprador obtenga como máximo 1 boleta con descuento institucional del SIA por evento bajo concurrencia

  Escenario: EAC-06 - Consultar el SIA y aplicar el descuento institucional automáticamente sin contraseña en menos de 2 segundos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y en el entorno local con datos de demostración cargados existe el evento "Festival de Música Andina" en estado "publicado" con inicio el "2026-12-15 19:00" y localidad "Platea" (precio 45000 COP, 120 cupos disponibles)
    Y el documento "1053800101" figura como estudiante en el SIA y no tiene reservas ni boletas previas en ese evento
    Cuando el comprador sin crear cuenta ni contraseña ingresa únicamente documento "1053800101", correo "est@ucaldas.edu.co" y celular "3005551122" y solicita reservar 2 boletas en "Platea"
    Entonces el sistema consulta automáticamente el SIA, aplica 50% de descuento institucional a 1 boleta fijando un monto total de 67500 COP y deja la reserva lista para continuar hacia el pago
    Y el tiempo de respuesta del servidor en entorno local es menor a 2 segundos por operación dentro de un recorrido completo de compra menor a 2 minutos
