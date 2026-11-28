# language: es
# Traza: CU-02, OB-05, RT-06, RN-01, ADR-001, ADR-002, ADR-007
# Nota de trazabilidad: Ningún EAC de docs/drivers.md aplica directamente a CU-02; hereda el tiempo de respuesta local menor a 2 segundos por operación definido en ADR-007.
Característica: Publicar evento en cartelera
  Como Organizador
  Quiero publicar en cartelera uno de mis eventos propios en estado borrador con sus localidades validadas
  Para habilitarlo al público general y bloquear modificaciones posteriores sobre su configuración

  Escenario: Publicar en cartelera un evento en borrador con una o varias localidades
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Y tiene registrado el evento "Festival de Música Andina" en estado "borrador" con fecha "2026-12-15", hora de inicio "19:00", lugar "Teatro 8 de Junio" y las localidades "Platea" (aforo 120, precio 45000 COP) y "Balcón" (aforo 80, precio 25000 COP)
    Cuando el organizador publica el evento "Festival de Música Andina" en cartelera
    Entonces el sistema cambia el estado del evento "Festival de Música Andina" a "publicado"
    Y el evento conserva intactos su nombre, fecha "2026-12-15", hora de inicio "19:00", lugar "Teatro 8 de Junio" y las localidades "Platea" (aforo 120, precio 45000 COP) y "Balcón" (aforo 80, precio 25000 COP)
    Y el evento queda visible en la cartelera pública y habilitado para recibir reservas mientras no haya llegado su hora de inicio

  Escenario: Publicar en cartelera un evento en borrador con localidad gratuita de precio cero en COP
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Y tiene registrado el evento "Conferencia Arquitectura Cultural" en estado "borrador" con fecha "2026-12-16", hora de inicio "10:00", lugar "Auditorio Tulio Gómez Estrada" y la localidad "Entrada libre" con aforo 200 y precio 0 COP
    Cuando el organizador publica el evento "Conferencia Arquitectura Cultural" en cartelera
    Entonces el sistema cambia el estado del evento "Conferencia Arquitectura Cultural" a "publicado"
    Y el evento conserva la localidad "Entrada libre" con aforo 200 y precio 0 COP
    Y el evento queda visible en la cartelera pública

  Escenario: Impedir agregar, modificar o eliminar localidades después de publicar el evento
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" fue publicado en cartelera pasando a estado "publicado" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el organizador intenta agregar una localidad "VIP" (aforo 40, precio 80000 COP), modificar la localidad "Platea" o eliminar la localidad "Platea"
    Entonces el sistema rechaza la operación indicando que las localidades son inmutables una vez publicado el evento
    Y el evento "Festival de Música Andina" permanece en estado "publicado" conservando únicamente la localidad "Platea" con aforo 120 y precio 45000 COP

  Escenario: Permitir publicar un evento en borrador aunque su fecha y hora de inicio ya hayan pasado
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Recital Nocturno" en estado "borrador" con fecha "2020-01-10", hora de inicio "19:00", lugar "Teatro 8 de Junio" y la localidad "General" (aforo 100, precio 20000 COP)
    Cuando el organizador publica el evento "Recital Nocturno" en cartelera
    Entonces el sistema cambia el estado del evento "Recital Nocturno" a "publicado" sin validar fecha futura
    Y sus localidades quedan inmutables conservando únicamente "General" (aforo 100, precio 20000 COP)
    Y el evento no es visible en la cartelera pública ni admite reservas ni pagos por haber superado su hora de inicio

  Escenario: Rechazar publicación de un evento en borrador sin localidades asociadas
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Muestra Teatral Universitaria" en estado "borrador" con fecha "2026-12-20", hora de inicio "18:00", lugar "Sala Carlos Náder" y cero localidades asociadas
    Cuando el organizador intenta publicar el evento "Muestra Teatral Universitaria" en cartelera
    Entonces el sistema rechaza la operación indicando que el evento debe tener al menos una localidad para publicarse
    Y el evento "Muestra Teatral Universitaria" permanece en estado "borrador" y no es visible en la cartelera pública

  Escenario: Rechazar publicación si alguna localidad tiene aforo igual a cero
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Festival de Música Andina" en estado "borrador" con la localidad "Platea" (aforo 120, precio 45000 COP) y la localidad "Balcón" con aforo 0 y precio 25000 COP
    Cuando el organizador intenta publicar el evento "Festival de Música Andina" en cartelera
    Entonces el sistema rechaza la operación indicando que todas las localidades deben tener un aforo mayor que cero
    Y el evento "Festival de Música Andina" permanece en estado "borrador" y no es visible en la cartelera pública

  Escenario: Rechazar publicación si alguna localidad tiene aforo negativo
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Festival de Música Andina" en estado "borrador" con la localidad "Platea" de aforo -10 y precio 45000 COP
    Cuando el organizador intenta publicar el evento "Festival de Música Andina" en cartelera
    Entonces el sistema rechaza la operación indicando que todas las localidades deben tener un aforo mayor que cero
    Y el evento "Festival de Música Andina" permanece en estado "borrador"

  Escenario: Rechazar publicación si alguna localidad tiene precio negativo en COP
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Festival de Música Andina" en estado "borrador" con la localidad "General" de aforo 100 y precio -5000 COP
    Cuando el organizador intenta publicar el evento "Festival de Música Andina" en cartelera
    Entonces el sistema rechaza la operación indicando que el precio en COP de cada localidad debe ser un número entero mayor o igual a cero
    Y el evento "Festival de Música Andina" permanece en estado "borrador"

  Escenario: Rechazar publicación si alguna localidad tiene precio decimal en COP
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Festival de Música Andina" en estado "borrador" con la localidad "General" de aforo 100 y precio 25000.50 COP
    Cuando el organizador intenta publicar el evento "Festival de Música Andina" en cartelera
    Entonces el sistema rechaza la operación indicando que el precio en COP de cada localidad debe ser un número entero sin decimales
    Y el evento "Festival de Música Andina" permanece en estado "borrador"

  Escenario: Rechazar publicación si el evento o alguna localidad tiene campos obligatorios vacíos
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene un evento "Festival de Música Andina" en estado "borrador" con fecha "2026-12-15", hora de inicio "19:00", lugar "" y la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el organizador intenta publicar el evento "Festival de Música Andina" en cartelera
    Entonces el sistema rechaza la operación indicando que los campos obligatorios del evento y sus localidades no pueden estar vacíos
    Y el evento "Festival de Música Andina" permanece en estado "borrador"

  Escenario: Rechazar publicación si el evento tiene nombres de localidad repetidos
    Dado que el organizador seleccionado "Oficina de Cultura UCaldas" tiene el evento "Festival de Música Andina" en estado "borrador" con las localidades "Platea" (aforo 120, precio 45000 COP) y "platea" (aforo 50, precio 60000 COP)
    Cuando el organizador intenta publicar el evento "Festival de Música Andina" en cartelera
    Entonces el sistema rechaza la operación indicando que no se permiten nombres de localidad repetidos en el mismo evento
    Y el evento "Festival de Música Andina" permanece en estado "borrador"

  Escenario: Rechazar publicación de un evento que ya se encuentra publicado
    Dado que el evento "Concierto Sinfónico" del organizador seleccionado "Oficina de Cultura UCaldas" ya se encuentra en estado "publicado" con la localidad "General" (aforo 300, precio 30000 COP)
    Cuando el organizador intenta publicar nuevamente el evento "Concierto Sinfónico" en cartelera
    Entonces el sistema rechaza la operación indicando que el evento ya se encuentra publicado y solo pueden publicarse eventos en estado "borrador"
    Y el evento "Concierto Sinfónico" conserva su estado "publicado" y la localidad "General" (aforo 300, precio 30000 COP)

  Escenario: Rechazar publicación de un evento en estado cancelado
    Dado que el evento "Obra de Teatro Clásico" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "cancelado" con la localidad "General" (aforo 150, precio 25000 COP)
    Cuando el organizador intenta publicar el evento "Obra de Teatro Clásico" en cartelera
    Entonces el sistema rechaza la operación indicando que un evento en estado "cancelado" no puede publicarse
    Y el evento "Obra de Teatro Clásico" conserva su estado "cancelado" y la localidad "General" (aforo 150, precio 25000 COP)

  Escenario: Rechazar publicación de un evento inexistente
    Dado que para el organizador seleccionado "Oficina de Cultura UCaldas" no existe el evento "Evento Inexistente"
    Cuando el organizador intenta publicar el evento "Evento Inexistente" en cartelera
    Entonces el sistema rechaza la operación indicando que el evento solicitado no existe

  Escenario: Impedir publicar un evento perteneciente a otro organizador
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas"
    Y existe el evento "Feria del Libro" en estado "borrador" perteneciente al organizador "Bienestar Universitario" con la localidad "General" (aforo 100, precio 10000 COP)
    Cuando "Oficina de Cultura UCaldas" intenta publicar el evento "Feria del Libro" en cartelera
    Entonces el sistema rechaza la operación indicando que el evento no pertenece al organizador seleccionado
    Y el evento "Feria del Libro" permanece en estado "borrador" y no aparece en la cartelera pública
