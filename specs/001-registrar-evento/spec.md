# language: es
# Traza: CU-01, OB-05, RT-06, RN-01, ADR-001, ADR-002, ADR-007
# Nota de trazabilidad: Ningún EAC de docs/drivers.md aplica directamente a CU-01; hereda el tiempo de respuesta local menor a 2 segundos por operación definido en ADR-007.
Característica: Registrar y editar evento en borrador
  Como Organizador
  Quiero seleccionar mi perfil de organizador registrado para crear, consultar y editar mis eventos culturales y sus localidades en estado borrador
  Para preparar la información completa del evento antes de publicarlo en cartelera

  Escenario: Registrar un evento nuevo en borrador con una o varias localidades
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Cuando el organizador registra un evento con nombre "Festival de Música Andina", fecha "2026-12-15", hora de inicio "19:00", lugar "Teatro 8 de Junio" y con las localidades "Platea" de aforo 120 y precio 45000 COP, y "Balcón" de aforo 80 y precio 25000 COP
    Entonces el sistema registra el evento "Festival de Música Andina" en estado "borrador" asociado al organizador "Oficina de Cultura UCaldas"
    Y el evento conserva fecha "2026-12-15", hora de inicio "19:00", lugar "Teatro 8 de Junio" y las localidades "Platea" (aforo 120, precio 45000 COP) y "Balcón" (aforo 80, precio 25000 COP)
    Y el evento no es visible en la cartelera pública ni permite reservas

  Escenario: Registrar un evento en borrador con localidad gratuita de precio cero en COP
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Cuando el organizador registra el evento "Conferencia Arquitectura Cultural" para el "2026-12-16" a las "10:00" en "Auditorio Tulio Gómez Estrada" con la localidad "Entrada libre" de aforo 200 y precio 0 COP
    Entonces el sistema registra el evento en estado "borrador" con la localidad "Entrada libre" de aforo 200 y precio 0 COP

  Escenario: Registrar un evento en borrador sin localidades iniciales
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Cuando el organizador registra el evento "Muestra Teatral Universitaria" para el "2026-12-20" a las "18:00" en "Sala Carlos Náder" sin localidades asociadas
    Entonces el sistema registra el evento "Muestra Teatral Universitaria" en estado "borrador" con cero localidades asociadas
    Y el evento queda disponible para agregar localidades antes de publicarse en cartelera

  Escenario: Consultar únicamente los eventos propios del organizador y el detalle de un evento con sus localidades
    Dado que el organizador "Oficina de Cultura UCaldas" tiene el evento "Festival de Música Andina" en estado "borrador" con la localidad "Platea" (aforo 120, precio 45000 COP) y el evento "Concierto Sinfónico" en estado "publicado" con la localidad "General" (aforo 300, precio 30000 COP)
    Y el organizador "Bienestar Universitario" tiene el evento "Feria del Libro" en estado "borrador"
    Cuando el organizador seleccionado "Oficina de Cultura UCaldas" consulta sus eventos registrados y solicita el detalle de "Festival de Música Andina"
    Entonces el sistema entrega únicamente los eventos "Festival de Música Andina" ("borrador") y "Concierto Sinfónico" ("publicado") con su nombre, fecha, hora de inicio, lugar y estado
    Y no incluye el evento "Feria del Libro" de "Bienestar Universitario"
    Y el detalle de "Festival de Música Andina" incluye la localidad "Platea" con aforo 120 y precio 45000 COP

  Escenario: Editar datos generales de un evento propio en borrador
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con fecha "2026-12-15", hora de inicio "19:00", lugar "Teatro 8 de Junio" y la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el organizador actualiza el nombre a "Festival Universitario de Música Andina", la fecha a "2026-12-18", la hora de inicio a "20:00" y el lugar a "Centro Cultural Rogelio Salmona"
    Entonces el evento mantiene su estado "borrador" y conserva intacta la localidad "Platea" (aforo 120, precio 45000 COP)
    Y sus datos generales quedan actualizados a nombre "Festival Universitario de Música Andina", fecha "2026-12-18", hora de inicio "20:00" y lugar "Centro Cultural Rogelio Salmona"

  Escenario: Agregar una nueva localidad a un evento propio en borrador
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el organizador agrega la localidad "VIP" con aforo 40 y precio 80000 COP al evento
    Entonces el evento continúa en estado "borrador" con las localidades "Platea" (aforo 120, precio 45000 COP) y "VIP" (aforo 40, precio 80000 COP)

  Escenario: Editar una localidad existente de un evento propio en borrador
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con la localidad "Platea" de aforo 120 y precio 45000 COP
    Cuando el organizador actualiza la localidad "Platea" con nombre "Platea Preferencial", aforo 150 y precio 50000 COP
    Entonces el evento continúa en estado "borrador" y la localidad queda registrada como "Platea Preferencial" con aforo 150 y precio 50000 COP

  Escenario: Eliminar una localidad de un evento propio en estado borrador
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con las localidades "Platea" (aforo 120, precio 45000 COP) y "Balcón" (aforo 80, precio 25000 COP)
    Cuando el organizador elimina la localidad "Balcón" del evento
    Entonces el evento permanece en estado "borrador" y conserva únicamente la localidad "Platea" (aforo 120, precio 45000 COP)

  Escenario: Permitir registrar un evento en borrador sin validar fecha futura
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Cuando el organizador registra un evento en borrador llamado "Recital Nocturno" con fecha "2020-01-10", hora de inicio "19:00", lugar "Teatro 8 de Junio" y localidad "General" (aforo 100, precio 20000 COP)
    Entonces el sistema registra el evento "Recital Nocturno" en estado "borrador" con fecha "2020-01-10" y hora de inicio "19:00" sin rechazarlo por fecha pasada

  Escenario: Rechazar localidad con aforo igual a cero
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador"
    Cuando el organizador intenta agregar una localidad "General" con aforo 0 y precio 20000 COP
    Entonces el sistema rechaza la operación indicando que el aforo debe ser mayor que cero
    Y no agrega la localidad al evento

  Escenario: Rechazar actualización de localidad con aforo negativo
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el organizador intenta actualizar la localidad "Platea" con aforo -10 y precio 45000 COP
    Entonces el sistema rechaza la operación indicando que el aforo debe ser mayor que cero
    Y la localidad "Platea" conserva su aforo 120 y precio 45000 COP

  Escenario: Rechazar localidad con precio negativo en COP
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador"
    Cuando el organizador intenta agregar una localidad "General" con aforo 100 y precio -5000 COP
    Entonces el sistema rechaza la operación indicando que el precio en COP debe ser un número entero mayor o igual a cero
    Y no agrega la localidad al evento

  Escenario: Rechazar localidad con precio decimal en COP
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador"
    Cuando el organizador intenta agregar una localidad "General" con aforo 100 y precio 25000.50 COP
    Entonces el sistema rechaza la operación indicando que el precio en COP debe ser un número entero sin decimales
    Y no agrega la localidad al evento

  Escenario: Rechazar registro inicial de evento con nombres de localidad repetidos
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Cuando el organizador intenta registrar el evento "Festival de Música Andina" para el "2026-12-15" a las "19:00" en "Teatro 8 de Junio" con las localidades "Platea" (aforo 120, precio 45000 COP) y "platea" (aforo 50, precio 60000 COP)
    Entonces el sistema rechaza la operación indicando que no se permiten nombres de localidad repetidos en el mismo evento
    Y no registra el evento

  Escenario: Rechazar agregar una localidad con nombre repetido sin distinguir mayúsculas ni minúsculas
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con la localidad "Platea" (aforo 120, precio 45000 COP)
    Cuando el organizador intenta agregar una localidad llamada "platea" con aforo 50 y precio 60000 COP
    Entonces el sistema rechaza la operación indicando que ya existe una localidad con ese nombre en el evento
    Y el evento conserva únicamente la localidad "Platea" (aforo 120, precio 45000 COP)

  Escenario: Rechazar renombrar una localidad con un nombre ya existente en el mismo evento
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" con las localidades "Platea" (aforo 120, precio 45000 COP) y "Balcón" (aforo 80, precio 25000 COP)
    Cuando el organizador intenta actualizar la localidad "Balcón" con nombre "PLATEA", aforo 80 y precio 25000 COP
    Entonces el sistema rechaza la operación indicando que ya existe una localidad con ese nombre en el evento
    Y la localidad conserva su nombre "Balcón", aforo 80 y precio 25000 COP

  Escenario: Rechazar registro de evento con campos obligatorios vacíos
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas" con correo "cultura@ucaldas.edu.co"
    Cuando el organizador intenta registrar un evento con nombre "", fecha "2026-12-15", hora de inicio "19:00", lugar "" y localidad "Platea" de aforo 120 y precio 45000 COP
    Entonces el sistema rechaza la operación indicando que los campos obligatorios del evento no pueden estar vacíos
    Y no registra el evento

  Escenario: Rechazar localidad con nombre vacío en un borrador
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador"
    Cuando el organizador intenta agregar una localidad con nombre "", aforo 50 y precio 30000 COP
    Entonces el sistema rechaza la operación indicando que el nombre de la localidad es obligatorio
    Y no modifica las localidades del evento

  Escenario: Rechazar consulta o edición de un evento o localidad inexistente
    Dado que para el organizador seleccionado "Oficina de Cultura UCaldas" existe el evento "Festival de Música Andina" en estado "borrador" únicamente con la localidad "Platea" y no existe el evento "Evento Inexistente"
    Cuando el organizador intenta consultar el evento "Evento Inexistente"
    Entonces el sistema rechaza la operación indicando que el evento solicitado no existe

  Escenario: Rechazar actualización o eliminación de una localidad inexistente en un borrador
    Dado que el evento "Festival de Música Andina" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "borrador" únicamente con la localidad "Platea"
    Cuando el organizador intenta actualizar la localidad inexistente "Palco" con aforo 30 y precio 90000 COP
    Entonces el sistema rechaza la operación indicando que la localidad solicitada no existe en el evento

  Escenario: Impedir consultar o editar eventos pertenecientes a otro organizador
    Dado que el organizador seleccionado es "Oficina de Cultura UCaldas"
    Y existe el evento "Feria del Libro" en estado "borrador" perteneciente al organizador "Bienestar Universitario" con la localidad "General" (aforo 100, precio 10000 COP)
    Cuando "Oficina de Cultura UCaldas" intenta consultar el detalle o editar el evento "Feria del Libro"
    Entonces el sistema rechaza la operación indicando que el evento no pertenece al organizador seleccionado
    Y el evento "Feria del Libro" conserva intactos sus datos y localidades

  Escenario: Impedir agregar o modificar localidades cuando el evento ya está publicado
    Dado que el evento "Concierto Sinfónico" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "publicado" con la localidad "General" (aforo 300, precio 30000 COP)
    Cuando el organizador intenta agregar la localidad "VIP" con aforo 50 y precio 70000 COP
    Entonces el sistema rechaza la operación indicando que un evento en estado "publicado" no puede editarse y sus localidades son inmutables
    Y el evento "Concierto Sinfónico" conserva únicamente la localidad "General" con aforo 300 y precio 30000 COP

  Escenario: Impedir eliminar una localidad cuando el evento ya está publicado
    Dado que el evento "Concierto Sinfónico" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "publicado" con la localidad "General" (aforo 300, precio 30000 COP)
    Cuando el organizador intenta eliminar la localidad "General" del evento
    Entonces el sistema rechaza la operación indicando que las localidades no pueden eliminarse ni modificarse después de publicar el evento
    Y el evento "Concierto Sinfónico" conserva intacta la localidad "General" (aforo 300, precio 30000 COP)

  Escenario: Impedir editar los datos generales de un evento en estado publicado
    Dado que el evento "Concierto Sinfónico" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "publicado" con nombre "Concierto Sinfónico", fecha "2026-12-22", hora de inicio "19:30" y lugar "Teatro 8 de Junio"
    Cuando el organizador intenta editar el nombre a "Gran Concierto Sinfónico", la fecha a "2026-12-23", la hora de inicio a "20:00" y el lugar a "Teatro Los Fundadores"
    Entonces el sistema rechaza la operación indicando que solo se pueden editar eventos en estado "borrador"
    Y el evento "Concierto Sinfónico" conserva intactos su nombre, fecha, hora de inicio, lugar y estado "publicado"

  Escenario: Impedir editar un evento o sus localidades cuando está en estado cancelado
    Dado que el evento "Obra de Teatro Clásico" del organizador seleccionado "Oficina de Cultura UCaldas" se encuentra en estado "cancelado" con la localidad "General" (aforo 150, precio 25000 COP)
    Cuando el organizador intenta editar el nombre a "Obra de Teatro Renovada"
    Entonces el sistema rechaza la operación indicando que un evento en estado "cancelado" no puede editarse
    Y el evento "Obra de Teatro Clásico" conserva intactos sus datos, su estado "cancelado" y sus localidades
