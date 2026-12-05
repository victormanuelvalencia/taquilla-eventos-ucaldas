# language: es
# Traza: CU-09, CU-03, CU-04, CU-06, CU-07, OB-01, OB-04, RT-05, RN-01, SUP-05, EAC-01, EAC-03, ADR-001, ADR-002, ADR-003, ADR-005, ADR-007
# Nota de glosario: Términos de dominio alineados con AGENTS.md, docs/arquitectura.md, docs/vision.md, docs/drivers.md, docs/adr/ y docs/vistas/01-logica.md.
Característica: Liberar reservas vencidas y cerrar ventas
  Como Sistema (mediante el puerto Reloj)
  Quiero expirar automáticamente las reservas que alcancen su plazo de 10 minutos (aun con pago pendiente) liberando su cupo y beneficio SIA, y cerrar la cartelera, reservas y pagos al llegar la hora de inicio del evento
  Para mantener el aforo real disponible y demostrar determinísticamente las reglas temporales sin esperas físicas

  Escenario: Expirar reservas vigentes que alcanzaron los 10 minutos y liberar su cupo en la localidad
    Dado que la fecha y hora actual del reloj es "2026-12-10 14:10"
    Y el evento "Festival de Música Andina" está en estado "publicado" con inicio el "2026-12-15 19:00" y la localidad "Platea" tiene aforo 10 y 2 reservas vigentes: reserva A de 3 boletas con expiración "2026-12-10 14:10" y reserva B de 2 boletas con expiración "2026-12-10 14:12"
    Cuando el sistema ejecuta la liberación de reservas vencidas a las "2026-12-10 14:10"
    Entonces cambia únicamente la reserva A de estado "vigente" a estado "vencida" y mantiene la reserva B en estado "vigente"
    Y libera los 3 cupos de la reserva A aumentando la disponibilidad de "Platea" de 5 a 8 cupos disponibles

  Escenario: Expirar reserva vencida aunque tenga un pago en estado pendiente sin eliminar ni revertir el pago
    Dado que la fecha y hora actual del reloj es "2026-12-10 14:10"
    Y el comprador "1053800001" tiene una reserva en estado "vigente" por 2 boletas en "Platea" con expiración "2026-12-10 14:10" asociada a un pago en estado "pendiente" ("simulada_a", "REF-A-901")
    Cuando el sistema ejecuta la liberación de reservas vencidas a las "2026-12-10 14:10"
    Entonces cambia la reserva a estado "vencida" liberando los 2 cupos en "Platea" para otros compradores
    Y conserva el registro del pago "REF-A-901" intacto en estado "pendiente" para que cualquier aprobación posterior sea procesada por el flujo de confirmación tardía

  Escenario: Liberar el derecho al descuento SIA y el tope acumulado de 4 boletas cuando vence una reserva
    Dado que la fecha y hora actual del reloj es "2026-12-10 14:11"
    Y el comprador estudiante "1053800101" tenía una reserva vigente por 4 boletas con descuento SIA del 50% en "Festival de Música Andina" con expiración "2026-12-10 14:10"
    Cuando el sistema ejecuta la liberación de reservas vencidas a las "2026-12-10 14:11"
    Entonces la reserva pasa a estado "vencida", el comprador vuelve a tener 0 boletas ocupadas respecto al tope de 4 en ese evento y recupera su derecho al descuento institucional SIA para una nueva reserva

  Escenario: No alterar reservas en estado confirmada ni anulada al ejecutar la liberación periódica
    Dado que la fecha y hora actual del reloj es "2026-12-10 14:30"
    Y existen una reserva en estado "confirmada" con expiración "2026-12-10 14:10" y una reserva en estado "anulada" con expiración "2026-12-10 14:10"
    Cuando el sistema ejecuta la liberación de reservas vencidas a las "2026-12-10 14:30"
    Entonces mantiene intactas ambas reservas en sus estados "confirmada" y "anulada" y reporta 0 reservas expiradas

  Escenario: Ejecutar la liberación de forma idempotente cuando no hay reservas vencidas
    Dado que la fecha y hora actual del reloj es "2026-12-10 14:05"
    Y todas las reservas vigentes del sistema tienen fecha de expiración posterior a "2026-12-10 14:05"
    Cuando el sistema ejecuta la liberación de reservas vencidas
    Entonces finaliza sin errores reportando 0 reservas vencidas y sin modificar ningún registro de la base de datos

  Escenario: Disparar automáticamente la liberación de reservas vencidas al avanzar o fijar el reloj controlable
    Dado que el sistema está configurado con reloj en modo "controlable" fijado en "2026-12-15 18:49"
    Y la localidad "Platea" de "Gala Folclórica UCaldas" (inicio "2026-12-15 19:00", aforo 10) tiene una reserva vigente de 3 boletas con expiración "2026-12-15 18:59" (7 cupos disponibles)
    Cuando el evaluador avanza el reloj controlable en 10 minutos hasta las "2026-12-15 18:59" desde la barra de control temporal
    Entonces el sistema actualiza el reloj controlable, ejecuta automáticamente la liberación marcando la reserva como "vencida" en base de datos y refleja de inmediato 10 cupos disponibles en la cartelera

  Escenario: Cerrar cartelera pública, nuevas reservas y pagos al alcanzar exactamente la hora de inicio del evento
    Dado que el sistema está configurado con reloj en modo "controlable"
    Y el evento "Gala Folclórica UCaldas" está en estado "publicado" con inicio exacto el "2026-12-15 19:00" y una reserva vigente creada a las "2026-12-15 18:55" con expiración "2026-12-15 19:05"
    Cuando el evaluador avanza el reloj controlable hasta exactamente las "2026-12-15 19:00"
    Entonces el evento "Gala Folclórica UCaldas" deja de mostrarse en la cartelera pública
    Y cualquier intento de crear una nueva reserva o procesar el pago de la reserva vigente para ese evento es rechazado por cierre automático de ventas al iniciar el evento

  Escenario: Rechazar parámetros inválidos al intentar manipular el reloj controlable
    Dado que el sistema está configurado con reloj en modo "controlable" fijado en "2026-12-15 18:49"
    Cuando el evaluador intenta avanzar 0 o -5 minutos o fijar una fecha sin zona horaria válida
    Entonces el sistema rechaza la petición con error de validación sin alterar la hora simulada ni ejecutar expiraciones

  Escenario: Operar con el planificador periódico y deshabilitar el control manual cuando el reloj está en modo sistema
    Dado que el sistema arranca configurado con reloj en modo "sistema"
    Cuando un cliente intenta consultar o modificar la ruta de control del reloj de demostración y el planificador periódico ejecuta un ciclo de verificación
    Entonces la ruta de control del reloj demo permanece deshabilitada y el planificador periódico ejecuta la liberación de reservas vencidas usando la hora real UTC del reloj del sistema

  Escenario: EAC-03 - Demostrar el 100% de los escenarios temporales en menos de 2 minutos sin esperas físicas ni cambios en el núcleo
    Dado que el entorno de demostración tiene los datos semilla cargados y el reloj configurado en modo "controlable"
    Cuando el evaluador fija y adelanta el reloj controlable para comprobar el vencimiento exacto de 10 minutos (sin pago y con pago pendiente), la liberación inmediata de cupos en cartelera y el cierre de ventas y pagos a la hora exacta de inicio del evento
    Entonces el 100% de los escenarios temporales se verifican de forma determinista y reproducible en menos de 2 minutos de ejecución real, con 0 esperas de reloj físico y 0 modificaciones en el núcleo
