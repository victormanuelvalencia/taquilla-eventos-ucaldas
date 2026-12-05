# language: es
# Traza: CU-08, CU-06, CU-07, OB-02, OB-03, OB-04, RT-02, RT-06, RN-01, SUP-02, SUP-04, EAC-02, EAC-05, EAC-06, ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007
# Nota de glosario: Términos de dominio alineados con AGENTS.md, docs/arquitectura.md, docs/vision.md, docs/drivers.md, docs/adr/ y docs/vistas/01-logica.md.
Característica: Emitir y entregar boletas con código QR
  Como Sistema o Comprador
  Quiero emitir una boleta individual por cada cupo confirmado con código único criptográficamente aleatorio e imagen de código QR, mostrarla de inmediato y enviarla por el servicio de mensajería configurado
  Para entregar comprobantes digitales verificables y no predecibles sin cuentas ni contraseñas

  Escenario: Emitir y entregar boletas individuales con código único y QR tras pago aprobado
    Dado que la fecha y hora actual es "2026-12-10 14:04"
    Y el comprador "1053800001" con correo "carlos@correo.com" y celular "3001234567" tiene una reserva en estado "confirmada" por 3 boletas en la localidad "Platea" (precio 45000 COP, sin descuento SIA) respaldada por un pago en estado "aprobado" ya confirmado en base de datos
    Y el servicio de mensajería está configurado en "consola"
    Cuando el sistema ejecuta la emisión y entrega de boletas para esa reserva confirmada
    Entonces genera exactamente 3 boletas individuales asociadas a la reserva, al pago aprobado y al documento "1053800001", cada una con precio pagado de 45000 COP y sin descuento SIA
    Y cada boleta posee un código único, aleatorio criptográfico (entropía >= 128 bits) y no consecutivo junto con su imagen individual de código QR en formato PNG o SVG Base64 cuyo contenido incluye el código de boleta, el evento y la localidad
    Y persiste las 3 boletas en base de datos, las devuelve para visualización inmediata en pantalla sin contraseña y registra su envío al correo "carlos@correo.com" y celular "3001234567" en el servicio de mensajería

  Escenario: Emitir boletas aplicando el descuento SIA únicamente a 1 boleta y precio completo a las demás
    Dado que la fecha y hora actual es "2026-12-10 14:05"
    Y el comprador estudiante "1053800101" tiene una reserva en estado "confirmada" por 3 boletas en "Platea" (precio base 45000 COP) con descuento del SIA del 50% aplicado y monto total de 112500 COP respaldada por un pago en estado "aprobado"
    Cuando el sistema emite y entrega las boletas de esa reserva
    Entonces emite exactamente 1 boleta con precio pagado de 22500 COP marcada con descuento SIA verdadero y 2 boletas con precio pagado de 45000 COP marcadas con descuento SIA falso (suma total 112500 COP)
    Y cada una de las 3 boletas cuenta con su propio código único no consecutivo e imagen de código QR entregadas al comprador

  Escenario: Emitir y entregar boletas para una reserva gratuita de 0 COP sin pago asociado
    Dado que la fecha y hora actual es "2026-12-10 14:06"
    Y el comprador "1053800001" tiene una reserva en estado "confirmada" por 2 boletas en la localidad gratuita "Entrada libre" (precio 0 COP, monto total 0 COP) sin registro de pago asociado
    Cuando el sistema emite y entrega las boletas para esa reserva gratuita confirmada
    Entonces persiste exactamente 2 boletas individuales con pago asociado nulo, precio pagado de 0 COP, descuento SIA falso, código único aleatorio no consecutivo e imagen de código QR
    Y entrega ambas boletas de inmediato en pantalla y a través del servicio de mensajería configurado

  Escenario: Rechazar emisión cuando la reserva no está en estado confirmada
    Dado que una reserva por 2 boletas se encuentra en estado "vigente" (o "vencida" o "anulada") sin confirmación
    Cuando se intenta emitir boletas para esa reserva
    Entonces el sistema rechaza la operación sin generar ni persistir ninguna boleta y sin invocar el servicio de mensajería

  Escenario: Rechazar emisión cuando la reserva confirmada con monto mayor a 0 COP no tiene pago aprobado
    Dado que una reserva en estado "confirmada" tiene monto total de 90000 COP pero no cuenta con un pago en estado "aprobado"
    Cuando se intenta emitir boletas para esa reserva
    Entonces el sistema rechaza la emisión sin crear boletas ni enviar mensajes

  Escenario: Garantizar idempotencia si las boletas de la reserva confirmada ya fueron emitidas previamente
    Dado que una reserva en estado "confirmada" por 2 boletas ya tiene exactamente sus 2 boletas persistidas con código único y código QR en base de datos
    Cuando se invoca nuevamente la emisión para esa misma reserva confirmada
    Entonces el sistema retorna las 2 boletas existentes sin generar ni persistir boletas duplicadas

  Escenario: Reintentar generación ante colisión improbable de código único en base de datos
    Dado que el generador de códigos seguros devuelve en un primer intento un código que ya existe en la tabla de boletas y en el segundo intento devuelve un código único
    Cuando el sistema emite la boleta para una reserva confirmada
    Entonces detecta la colisión de unicidad, solicita un nuevo código aleatorio criptográfico, persiste la boleta con el código único y completa la entrega sin error

  Escenario: Preservar boletas emitidas y cobro aprobado ante falla técnica del servicio de mensajería en fase post-commit
    Dado que el comprador "1053800001" tiene una reserva en estado "confirmada" por 2 boletas con pago en estado "aprobado" ya confirmado en base de datos
    Y el servicio de mensajería configurado falla técnicamente al intentar despachar la notificación
    Cuando el sistema ejecuta la emisión y entrega post-commit
    Entonces las 2 boletas con sus códigos únicos e imágenes de código QR permanecen persistidas y el pago aprobado junto con la reserva confirmada no sufren reversión
    Y retorna las 2 boletas junto con una advertencia controlada de entrega informando el fallo temporal de mensajería

  Escenario: Entregar boletas únicamente por servicio de mensajería cuando la emisión proviene de una confirmación tardía asíncrona
    Dado que una confirmación tardía aprobada confirmó una reserva por 2 boletas para el comprador "1053800001" sin una sesión web activa
    Cuando el sistema ejecuta la emisión y entrega de boletas desde el flujo de confirmación tardía
    Entonces persiste las 2 boletas individuales con código único e imagen de código QR y las envía al correo "carlos@correo.com" y celular "3001234567" mediante el servicio de mensajería configurado

  Escenario: EAC-05 - Garantizar códigos únicos, aleatorios criptográficos y no consecutivos con imagen QR individual en múltiples emisiones
    Dado que se confirman 5 reservas consecutivas sumando al menos 12 boletas emitidas en la plataforma
    Cuando el sistema emite todas las boletas de esas reservas
    Entonces el 100% de las boletas emitidas posee códigos únicos generados con CSPRNG (>= 128 bits), con 0% de colisiones y 0% de secuencias consecutivas o predecibles
    Y el 100% de las boletas incluye su imagen individual de código QR válida y legible vinculada al comprador titular

  Escenario: EAC-02 - Sustituir el servicio de mensajería de consola a archivo mediante configuración sin modificar el núcleo
    Dado que una primera compra aprobada emite y entrega boletas con el servicio de mensajería configurado en "consola"
    Cuando el equipo cambia únicamente la configuración del proveedor de mensajería a "archivo", reinicia el backend y se confirma una segunda compra aprobada
    Entonces el sistema entrega y registra las boletas de la segunda compra en el archivo de salida configurado
    Y la sustitución se verifica en menos de 1 día hábil con 0 archivos modificados y 0 commits dentro del núcleo en el historial de Git

  Escenario: EAC-06 - Mostrar y permitir descargar las boletas con código QR sin cuenta ni contraseña en menos de 2 segundos
    Dado que el comprador "1053800001" completa un pago aprobado (o confirmación gratuita de 0 COP) en el módulo web sin iniciar sesión ni contraseña
    Cuando el sistema completa la emisión y entrega post-commit
    Entonces la interfaz web muestra inmediatamente las boletas individuales con su código y su imagen de código QR listas para descargar o guardar en un tiempo de respuesta local menor a 2 segundos
