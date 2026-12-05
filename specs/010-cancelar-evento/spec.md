# language: es
# Traza: CU-10, OB-03, OB-04, OB-05, RT-02, RT-03, RT-06, RN-01, SUP-02, EAC-02, EAC-04, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-007
# Nota de glosario: Términos de dominio alineados con AGENTS.md, docs/arquitectura.md, docs/vision.md, docs/drivers.md, docs/adr/ y docs/vistas/01-logica.md.
Característica: Cancelar evento cultural
  Como Organizador de eventos culturales
  Quiero cancelar un evento en estado borrador o publicado para retirarlo de cartelera, anular sus reservas activas, reembolsar automáticamente las boletas pagadas por la misma pasarela y notificar a todos los compradores afectados
  Para gestionar la cancelación de forma íntegra, transparente y sin depender de un proveedor fijo

  Escenario: Cancelar un evento publicado con reservas vigentes y boletas pagadas ejecutando reembolsos y notificaciones
    Dado que la fecha y hora actual es "2026-12-10 15:00"
    Y el organizador "Oficina de Cultura UCaldas" es titular del evento "Concierto Sinfónico" en estado "publicado" con inicio el "2026-12-22 19:30"
    Y el evento tiene 1 reserva en estado "vigente" del comprador "1053800001" sin pago aprobado y 2 reservas en estado "confirmada" respaldadas por pagos en estado "aprobado": pago 1 ("simulada_a", "REF-A-1001", 60000 COP) del comprador "1053800101" y pago 2 ("simulada_b", "REF-B-1002", 90000 COP) del comprador "1053800102"
    Cuando el organizador "Oficina de Cultura UCaldas" cancela el evento "Concierto Sinfónico"
    Entonces el sistema cambia el estado del evento a "cancelado" y lo retira inmediatamente de la cartelera pública bloqueando nuevas reservas y pagos
    Y anula las 3 reservas cambiando sus estados de "vigente" y "confirmada" a estado terminal "anulada"
    Y solicita el reembolso automático de 60000 COP a "simulada_a" ("REF-A-1001") y de 90000 COP a "simulada_b" ("REF-B-1002"), actualizando ambos pagos a estado terminal "reembolsado"
    Y envía notificación de cancelación a los 3 compradores afectados ("1053800001", "1053800101" y "1053800102") mediante el servicio de mensajería configurado

  Escenario: Cancelar un evento en estado borrador sin reservas ni pagos
    Dado que el organizador "Oficina de Cultura UCaldas" es titular del evento "Festival de Música Andina" en estado "borrador" sin reservas ni pagos asociados
    Cuando el organizador cancela el evento "Festival de Música Andina"
    Entonces el sistema cambia el estado del evento a "cancelado" (estado terminal) sin invocar la pasarela de pago ni el servicio de mensajería y reporta 0 reservas anuladas, 0 reembolsos y 0 notificaciones

  Escenario: Cancelar un evento publicado con reservas confirmadas en localidad gratuita de 0 COP sin invocar pasarela de pago
    Dado que el organizador "Bienestar Universitario" es titular del evento "Charla Historia Cultural UCaldas" en estado "publicado" con localidad gratuita "Entrada libre" (0 COP)
    Y existe 1 reserva en estado "confirmada" por 2 boletas gratuitas (0 COP, sin pago asociado) del comprador "1053800101"
    Cuando el organizador "Bienestar Universitario" cancela el evento "Charla Historia Cultural UCaldas"
    Entonces el sistema cambia el evento a estado "cancelado" y anula la reserva gratuita a estado "anulada"
    Y no invoca ninguna solicitud de reembolso en la pasarela de pago por tratarse de 0 COP
    Y notifica igualmente al comprador "1053800101" sobre la cancelación del evento mediante el servicio de mensajería

  Escenario: Cancelar un evento publicado que tiene reservas vigentes con pago pendiente sin reembolsar pagos no aprobados
    Dado que el organizador "Oficina de Cultura UCaldas" es titular de un evento en estado "publicado" con 1 reserva "vigente" cuyo pago ("simulada_a", "REF-A-1003") está en estado "pendiente"
    Cuando el organizador cancela el evento
    Entonces el sistema marca el evento como "cancelado" y la reserva como "anulada"
    Y no reembolsa el pago "pendiente" durante la cancelación (si la pasarela aprueba tardíamente después, el flujo de confirmación tardía ejecutará el reembolso automático al encontrar el evento cancelado)
    Y notifica al comprador afectado sobre la cancelación del evento

  Escenario: Rechazar cancelación cuando el evento solicitado no existe
    Dado que no existe ningún evento registrado con el identificador solicitado
    Cuando un organizador intenta cancelar ese evento inexistente
    Entonces el sistema rechaza la operación indicando que el evento no existe, sin alterar datos ni invocar pasarela o mensajería

  Escenario: Rechazar cancelación cuando el evento pertenece a otro organizador
    Dado que el evento "Concierto Sinfónico" pertenece a "Oficina de Cultura UCaldas"
    Cuando el organizador "Bienestar Universitario" intenta cancelar "Concierto Sinfónico"
    Entonces el sistema rechaza la operación por falta de titularidad manteniendo el evento intacto en estado "publicado"

  Escenario: Rechazar cancelación cuando el evento ya se encuentra en estado cancelado
    Dado que el evento "Obra de Teatro Clásico" perteneciente a "Oficina de Cultura UCaldas" ya se encuentra en estado terminal "cancelado"
    Cuando el organizador "Oficina de Cultura UCaldas" intenta cancelar nuevamente "Obra de Teatro Clásico"
    Entonces el sistema rechaza la operación indicando que el evento ya está cancelado, sin repetir reembolsos ni enviar notificaciones duplicadas

  Escenario: Conservar la cancelación del evento y registrar en bitácora si falla técnicamente el reembolso en la pasarela
    Dado que el evento "Concierto Sinfónico" tiene 2 pagos en estado "aprobado": pago 1 en "simulada_a" (operativa) y pago 2 en "simulada_b" (con falla técnica simulada en reembolso)
    Cuando el organizador cancela el evento "Concierto Sinfónico"
    Entonces el sistema consolida el evento en estado "cancelado" y anula todas las reservas sin revertir la cancelación
    Y marca el pago 1 como "reembolsado", registra el fallo del pago 2 en la bitácora de compensación para reintento controlado y continúa enviando notificaciones a los compradores afectados

  Escenario: Conservar la cancelación y los reembolsos ejecutados ante falla externa del servicio de mensajería
    Dado que el evento "Concierto Sinfónico" tiene 1 reserva confirmada con pago aprobado en "simulada_a"
    Y el servicio de mensajería configurado falla técnicamente al intentar enviar la notificación de cancelación
    Cuando el organizador cancela el evento "Concierto Sinfónico"
    Entonces el evento permanece en estado "cancelado", la reserva permanece "anulada" y el pago permanece "reembolsado" sin reversión
    Y registra una advertencia de notificación en bitácora informando el resultado al organizador

  Escenario: EAC-04 - Garantizar 100% de reembolsos automáticos por la misma pasarela sin duplicaciones y retiro inmediato de cartelera
    Dado que el evento "Concierto Sinfónico" tiene 3 pagos aprobados distribuidos entre "simulada_a" y "simulada_b"
    Cuando el organizador cancela el evento y se intenta crear una reserva o procesar un pago posteriormente sobre ese evento
    Entonces el 100% de los pagos aprobados queda en estado terminal "reembolsado" ejecutado sobre la misma pasarela que originó cada cobro
    Y el evento desaparece de la cartelera pública rechazando cualquier nueva reserva o pago posterior

  Escenario: EAC-02 - Ejecutar reembolsos y notificaciones tras cambiar el servicio de mensajería por configuración sin tocar el núcleo
    Dado que el equipo cambia únicamente la variable de entorno del servicio de mensajería de "consola" a "archivo" y reinicia el backend
    Cuando el organizador cancela un evento publicado con reservas pagadas y gratuitas
    Entonces los reembolsos se ejecutan por cada pasarela original y las notificaciones de cancelación se escriben en el archivo de salida configurado con 0 archivos modificados en el núcleo en Git
