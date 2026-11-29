# language: es
# Traza: CU-03, OB-02, OB-05, RT-05, RT-06, RN-01, SUP-03, EAC-03, EAC-06, ADR-001, ADR-002, ADR-003, ADR-007
Característica: Consultar cartelera pública y disponibilidad
  Como Comprador
  Quiero consultar los eventos culturales publicados que aún no han iniciado, filtrarlos por búsqueda y fecha en orden cronológico y ver sus localidades, precios en COP y cupos disponibles
  Para conocer la oferta vigente y elegir el evento y la localidad antes de reservar boletas

  Escenario: Consultar la cartelera pública con eventos publicados no iniciados de distintos organizadores en orden cronológico
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el organizador "Bienestar Universitario" tiene publicado el evento "Conferencia Arquitectura Cultural" para el "2026-12-16" a las "10:00" en "Auditorio Tulio Gómez Estrada" con la localidad "Entrada libre" (aforo 200, precio 0 COP, 0 ocupados)
    Y el organizador "Oficina de Cultura UCaldas" tiene publicado el evento "Festival de Música Andina" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con las localidades "Platea" (aforo 120, precio 45000 COP, 0 ocupados) y "Balcón" (aforo 80, precio 25000 COP, 0 ocupados)
    Cuando el comprador consulta la cartelera pública sin iniciar sesión ni ingresar datos personales
    Entonces el sistema muestra primero "Festival de Música Andina" ("2026-12-15", "19:00", "Teatro 8 de Junio") y después "Conferencia Arquitectura Cultural" ("2026-12-16", "10:00", "Auditorio Tulio Gómez Estrada")
    Y muestra únicamente nombre, fecha, hora de inicio y lugar de cada evento, sin exponer datos del organizador
    Y para "Festival de Música Andina" muestra únicamente de cada localidad el nombre "Platea" con precio 45000 COP y 120 cupos disponibles, y "Balcón" con precio 25000 COP y 80 cupos disponibles, sin exponer el aforo total
    Y para "Conferencia Arquitectura Cultural" muestra la localidad "Entrada libre" con precio 0 COP y 200 cupos disponibles

  Escenario: Ordenar la cartelera pública cronológicamente mostrando primero los eventos más próximos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existen publicados los eventos "Concierto de Cierre" para el "2026-12-20" a las "20:00", "Obra Matinal" para el "2026-12-15" a las "10:00" y "Recital Vespertino" para el "2026-12-15" a las "17:00"
    Cuando el comprador consulta la cartelera pública
    Entonces el sistema entrega los eventos en el orden "Obra Matinal", "Recital Vespertino" y "Concierto de Cierre"

  Escenario: Filtrar la cartelera pública por texto de búsqueda sin distinguir mayúsculas ni minúsculas
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existen publicados los eventos "Festival de Música Andina" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" y "Conferencia Arquitectura Cultural" para el "2026-12-16" a las "10:00" en "Auditorio Tulio Gómez Estrada"
    Cuando el comprador consulta la cartelera pública filtrando por el texto de búsqueda "andina"
    Entonces el sistema muestra únicamente el evento "Festival de Música Andina" con sus localidades, precios en COP y cupos disponibles
    Y no muestra el evento "Conferencia Arquitectura Cultural"

  Escenario: Filtrar la cartelera pública por fecha conservando el orden cronológico
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existen publicados los eventos "Obra Vespertina" para el "2026-12-15" a las "16:00", "Festival de Música Andina" para el "2026-12-15" a las "19:00" y "Conferencia Arquitectura Cultural" para el "2026-12-16" a las "10:00"
    Cuando el comprador consulta la cartelera pública filtrando por la fecha "2026-12-15"
    Entonces el sistema muestra primero "Obra Vespertina" y después "Festival de Música Andina"
    Y no muestra el evento "Conferencia Arquitectura Cultural"

  Escenario: Filtrar la cartelera pública por búsqueda y fecha sin coincidencias
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe publicado el evento "Festival de Música Andina" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio"
    Cuando el comprador consulta la cartelera pública filtrando por texto "sinfónico" y fecha "2026-12-15"
    Entonces el sistema retorna 0 eventos disponibles sin generar error

  Escenario: Consultar el detalle y la disponibilidad actualizada de un evento publicado no iniciado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con las localidades "Platea" (aforo 120, precio 45000 COP) y "Balcón" (aforo 80, precio 25000 COP)
    Y para "Platea" existen 20 boletas emitidas y 4 cupos en una reserva vigente
    Cuando el comprador consulta la disponibilidad detallada del evento "Festival de Música Andina"
    Entonces el sistema muestra únicamente el nombre "Festival de Música Andina", fecha "2026-12-15", hora de inicio "19:00" y lugar "Teatro 8 de Junio"
    Y muestra únicamente de cada localidad el nombre "Platea" con precio 45000 COP y 96 cupos disponibles, y "Balcón" con precio 25000 COP y 80 cupos disponibles

  Escenario: Calcular cupo disponible descontando boletas emitidas y reservas vigentes incluso con pago pendiente o rechazado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Concierto Sinfónico" está en estado "publicado" para el "2026-12-20" a las "19:30" en "Teatro 8 de Junio" con la localidad "General" de aforo 100 y precio 30000 COP
    Y para la localidad "General" existen 35 boletas emitidas
    Y existen una reserva vigente de 4 boletas que vence a las "2026-12-10 14:08" con pago en estado "pendiente", una reserva vigente de 2 boletas que vence a las "2026-12-10 14:09" con pago en estado "rechazado" y una reserva vigente de 3 boletas que vence a las "2026-12-10 14:06" sin intento de pago
    Cuando el comprador consulta la cartelera pública o la disponibilidad de "Concierto Sinfónico"
    Entonces el sistema muestra la localidad "General" con precio 30000 COP y 56 cupos disponibles

  Escenario: No descontar del cupo disponible las reservas cuyo plazo de 10 minutos expiró ni las reservas anuladas
    Dado que la fecha y hora actual es "2026-12-10 14:10"
    Y el evento "Concierto Sinfónico" está en estado "publicado" para el "2026-12-20" a las "19:30" en "Teatro 8 de Junio" con la localidad "General" de aforo 50 y precio 30000 COP
    Y para la localidad "General" existen 10 boletas emitidas
    Y existe una reserva de 4 boletas cuya vigencia terminó a las "2026-12-10 14:10" que aún conserva un pago en estado "pendiente"
    Y existe una reserva en estado "anulada" de 3 boletas y una reserva en estado "vencida" de 2 boletas
    Cuando el comprador consulta la disponibilidad de "Concierto Sinfónico"
    Entonces el sistema muestra la localidad "General" con 40 cupos disponibles sin descontar las reservas cuyo plazo de 10 minutos expiró ni las reservas anuladas

  Escenario: Mostrar localidad agotada con cero cupos disponibles mientras otra localidad del evento conserva cupos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Festival de Música Andina" está en estado "publicado" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con las localidades "Platea" (aforo 20, precio 45000 COP) y "Balcón" (aforo 30, precio 25000 COP)
    Y para "Platea" existen 16 boletas emitidas y 4 cupos en una reserva vigente
    Y para "Balcón" existen 5 boletas emitidas
    Cuando el comprador consulta la cartelera pública y la disponibilidad de "Festival de Música Andina"
    Entonces el sistema muestra la localidad "Platea" con precio 45000 COP y 0 cupos disponibles
    Y muestra la localidad "Balcón" con precio 25000 COP y 25 cupos disponibles

  Escenario: Mostrar evento publicado no iniciado cuando todas sus localidades tienen cero cupos disponibles
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y el evento "Obra de Teatro Universitario" está en estado "publicado" para el "2026-12-18" a las "18:00" en "Sala Carlos Náder" únicamente con la localidad "Única" (aforo 40, precio 15000 COP)
    Y para "Única" existen 40 boletas emitidas
    Cuando el comprador consulta la cartelera pública
    Entonces el sistema mantiene visible el evento "Obra de Teatro Universitario" en la cartelera pública
    Y muestra la localidad "Única" con precio 15000 COP y 0 cupos disponibles

  Escenario: Excluir de la cartelera pública los eventos en estado borrador
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe el evento "Recital en Preparación" en estado "borrador" para el "2026-12-22" a las "19:00" en "Teatro 8 de Junio" con la localidad "General" (aforo 100, precio 20000 COP)
    Y existe el evento "Festival de Música Andina" en estado "publicado" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el comprador consulta la cartelera pública
    Entonces el sistema muestra únicamente el evento "Festival de Música Andina"
    Y no muestra el evento "Recital en Preparación"

  Escenario: Excluir de la cartelera pública los eventos en estado cancelado
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe el evento "Obra de Teatro Clásico" en estado "cancelado" para el "2026-12-25" a las "19:00" en "Teatro 8 de Junio" con la localidad "General" (aforo 150, precio 25000 COP)
    Y existe el evento "Festival de Música Andina" en estado "publicado" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el comprador consulta la cartelera pública
    Entonces el sistema muestra únicamente el evento "Festival de Música Andina"
    Y no muestra el evento "Obra de Teatro Clásico"

  Escenario: Ocultar evento publicado de la cartelera pública desde la hora exacta de inicio y después de iniciar
    Dado que existe el evento "Festival de Música Andina" en estado "publicado" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Y existe el evento "Conferencia Arquitectura Cultural" en estado "publicado" para el "2026-12-16" a las "10:00" en "Auditorio Tulio Gómez Estrada" con la localidad "Entrada libre" (aforo 200, precio 0 COP)
    Cuando la fecha y hora actual alcanza exactamente "2026-12-15 19:00" y el comprador consulta la cartelera pública
    Entonces el sistema no muestra el evento "Festival de Música Andina"
    Y muestra únicamente el evento "Conferencia Arquitectura Cultural"

  Escenario: Mostrar cartelera pública vacía cuando no hay eventos publicados no iniciados
    Dado que la fecha y hora actual es "2026-12-20 20:00"
    Y únicamente existen un evento en estado "borrador" para el "2026-12-28" a las "18:00", un evento en estado "cancelado" para el "2026-12-29" a las "19:00" y un evento en estado "publicado" que inició el "2026-12-20" a las "19:00"
    Cuando el comprador consulta la cartelera pública
    Entonces el sistema retorna 0 eventos disponibles sin generar error

  Escenario: Rechazar la consulta directa de detalle de un evento inexistente con mensaje uniforme
    Dado que no existe ningún evento registrado con el identificador consultado por el comprador
    Cuando el comprador solicita el detalle y la disponibilidad de ese evento
    Entonces el sistema rechaza la consulta con el mensaje uniforme de que el evento no está disponible en la cartelera pública

  Escenario: Impedir la consulta directa de disponibilidad de un evento en estado borrador con mensaje uniforme
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe el evento "Recital en Preparación" en estado "borrador" para el "2026-12-22" a las "19:00" en "Teatro 8 de Junio" con la localidad "General" (aforo 100, precio 20000 COP)
    Cuando el comprador solicita directamente el detalle y la disponibilidad de "Recital en Preparación"
    Entonces el sistema rechaza la consulta con el mismo mensaje uniforme de que el evento no está disponible en la cartelera pública sin revelar su estado interno ni sus localidades

  Escenario: Impedir la consulta directa de disponibilidad de un evento en estado cancelado con mensaje uniforme
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existe el evento "Obra de Teatro Clásico" en estado "cancelado" para el "2026-12-25" a las "19:00" en "Teatro 8 de Junio" con la localidad "General" (aforo 150, precio 25000 COP)
    Cuando el comprador solicita directamente el detalle y la disponibilidad de "Obra de Teatro Clásico"
    Entonces el sistema rechaza la consulta con el mismo mensaje uniforme de que el evento no está disponible en la cartelera pública sin revelar su estado interno ni sus localidades

  Escenario: Impedir la consulta directa de disponibilidad de un evento que ya alcanzó su hora de inicio con mensaje uniforme
    Dado que la fecha y hora actual es "2026-12-15 19:00"
    Y existe el evento "Festival de Música Andina" en estado "publicado" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el comprador solicita directamente el detalle y la disponibilidad de "Festival de Música Andina"
    Entonces el sistema rechaza la consulta con el mismo mensaje uniforme de que el evento no está disponible en la cartelera pública

  Escenario: EAC-06 - Consultar la cartelera y la disponibilidad sin cuenta ni contraseña en menos de 2 segundos
    Dado que la fecha y hora actual es "2026-12-10 14:00"
    Y existen eventos publicados no iniciados en el entorno local con datos de demostración cargados
    Cuando un comprador sin cuenta, sin contraseña y sin haber ingresado documento, correo ni celular consulta la cartelera pública, aplica filtros por búsqueda o fecha y abre el detalle de un evento publicado
    Entonces el sistema entrega los eventos publicados vigentes ordenados cronológicamente con sus localidades, precios enteros en COP y cupos disponibles
    Y el tiempo de respuesta del servidor en entorno local es menor a 2 segundos por cada operación

  Escenario: EAC-03 - Verificar de forma determinista el vencimiento de reservas y el ocultamiento por hora de inicio sin esperas reales
    Dado que el reloj controlable está fijado a las "2026-12-15 18:50"
    Y el evento "Festival de Música Andina" está en estado "publicado" para el "2026-12-15" a las "19:00" con la localidad "Platea" (aforo 10, precio 45000 COP)
    Y existe una reserva vigente de 3 boletas que expira a las "2026-12-15 18:59"
    Cuando el tiempo simulado avanza a las "2026-12-15 18:59" y luego a las "2026-12-15 19:00" consultando la cartelera pública en cada instante
    Entonces a las "2026-12-15 18:59" el evento permanece en cartelera con 10 cupos disponibles en "Platea"
    Y a las "2026-12-15 19:00" el evento desaparece de la cartelera pública
    Y la verificación completa se ejecuta en menos de 2 minutos con 0 esperas de reloj físico
