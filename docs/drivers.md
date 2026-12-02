# Drivers arquitectónicos: Sistema de boletería para eventos culturales universitarios (Taquilla Eventos UCaldas)

> **Enunciado.** Partiendo del [Documento de visión](vision.md), se extraen los drivers que moldean la arquitectura del sistema de boletería cultural universitaria (**Taquilla Eventos UCaldas**): casos de uso primarios, escenarios de atributos de calidad, restricciones técnicas y de negocio, preocupaciones arquitectónicas, la matriz de priorización y la trazabilidad hacia las vistas del modelo 4+1.

## 1. Lista de casos de uso

| ID | Caso de uso | Actor | ¿Primario? | Se especifica en | Justificación y trazabilidad al Doc. de Visión |
|----|-------------|-------|------------|------------------|------------------------------------------------|
| **CU-01** | Registrar y editar evento en borrador | Organizador | No | [specs/001-registrar-evento/](../specs/001-registrar-evento/) | Operación CRUD administrativa para registrar un `Evento` en estado `borrador` (nombre, fecha, hora de inicio, lugar y localidades con aforo y precio en COP) antes de publicarlo (`OB-05`, `RT-06`, `RN-01`, `SUP-03`). |
| **CU-02** | Publicar evento en cartelera | Organizador | No | [specs/002-publicar-evento/](../specs/002-publicar-evento/) | Transición de estado de `borrador` a `publicado` que valida aforos y precios e impide modificar localidades tras publicar; complejidad estructural baja (`OB-05`, `RT-06`, `RN-01`). |
| **CU-03** | Consultar cartelera pública y disponibilidad | Comprador | No | [specs/003-consultar-cartelera/](../specs/003-consultar-cartelera/) | Lectura pública de eventos publicados no iniciados en orden cronológico, con filtro por búsqueda y fecha, precios en COP y cupo disponible por localidad (`OB-02`, `OB-05`, `RT-06`, `SUP-03`). |
| **CU-04** | Crear reserva temporal de boletas | Comprador | Sí | [specs/004-crear-reserva/](../specs/004-crear-reserva/) | **(2) Complejidad técnica / (4) Riesgo:** Núcleo de la garantía de cero sobreventa (`OB-01`, `RI-02`). Coordina identificación sin contraseña (`documento`, `correo`, `celular`), límite de 1 a 4 boletas (1 evento y 1 localidad), tope acumulado de 4 boletas por documento y evento (sumando reservas vigentes y boletas pagadas; `SUP-04`), aplicación de tarifa diferencial vía `ServicioSIA` (`CU-05`), plazo de 10 minutos vía `Reloj` y bloqueos transaccionales en BD relacional (`RT-03`, `RT-05`, `RN-01`, `EAC-01`, `EAC-06`). |
| **CU-05** | Consultar SIA y aplicar descuento institucional | Comprador | No | [specs/005-aplicar-descuento-sia/](../specs/005-aplicar-descuento-sia/) | Regla crítica de negocio (50% estudiante, 30% egresado, 50% ambos en máximo 1 boleta por evento; las demás y público general a precio completo), cuya integración desacoplada por puerto simulado (`ServicioSIA`) se ejerce al crear la reserva en `CU-04` para fijar el monto a cobrar en `CU-06` (`OB-04`, `RN-01`, `SUP-01`, `SUP-04`). |
| **CU-06** | Procesar y reintentar pago de reserva | Comprador | Sí | [specs/006-procesar-pago/](../specs/006-procesar-pago/) | **(2) Complejidad técnica / (5) Atado a atributo crítico:** Modificabilidad, fiabilidad y desempeño. Ejercita el puerto `PasarelaPago` intercambiable por configuración sin alterar el núcleo (`OB-03`, `RT-02`, `SUP-02`, `EAC-02`), valida vigencia y hora de inicio vía `Reloj` y aplica la máquina de estados del `Pago` bloqueando reintentos cuando está `pendiente` (`OB-04`, `RN-01`, `EAC-04`, `EAC-06`). |
| **CU-07** | Procesar confirmación tardía de pago | Pasarela de pago / Sistema | Sí | Pendiente (`specs/007-confirmacion-tardia/`) | **(4) Riesgo / (2) Complejidad técnica:** Flujo crítico de consistencia e idempotencia ante asincronía externa (`OB-01`, `OB-04`, `RI-02`, `EAC-01`, `EAC-04`). Si un pago `pendiente` se aprueba tras vencer la reserva, revalida atómicamente cupo disponible, hora de inicio (`Reloj`) y tope de 4 boletas; si procede, confirma la compra y emite boletas (`CU-08`), y ante conflicto ejecuta reembolso automático (`PasarelaPago`) y notificación (`ServicioMensajeria`). |
| **CU-08** | Emitir y entregar boletas con código QR | Sistema / Comprador | Sí | Pendiente (`specs/008-emitir-boletas-qr/`) | **(1) Importancia de negocio / (5) Atado a atributo crítico:** Seguridad, modificabilidad y desempeño. Materializa el entregable digital sin cuentas ni contraseñas (`OB-02`, `RN-01`), generando una `Boleta` por cupo pagado con código único, aleatorio y no consecutivo e imagen `CodigoQR`, mostrada al confirmar y enviada por `ServicioMensajeria` (`RT-02`, `EAC-02`, `EAC-05`, `EAC-06`). |
| **CU-09** | Liberar reservas vencidas y cerrar ventas | Sistema (`Reloj`) | Sí | Pendiente (`specs/009-liberar-reservas-cerrar-ventas/`) | **(5) Atado a atributo crítico:** Testabilidad. Ejercita el puerto `Reloj` en sus dos implementaciones (sistema y controlable) para expirar reservas a los 10 minutos —incluso con pago `pendiente`— y bloquear nuevas reservas y pagos a la hora exacta de inicio del evento (`OB-04`, `RT-05`, `RN-01`, `SUP-05`, `EAC-03`). |
| **CU-10** | Cancelar evento cultural | Organizador | Sí | Pendiente (`specs/010-cancelar-evento/`) | **(1) Importancia de negocio / (2) Complejidad técnica:** Orquesta una operación multi-puerto que retira el evento de cartelera, anula reservas vigentes, solicita reembolsos automáticos por la misma `PasarelaPago` para todas las boletas pagadas y notifica a cada comprador afectado por `ServicioMensajeria` (`OB-04`, `OB-05`, `RN-01`). |

---

## 2. Escenarios de atributos de calidad

### EAC-01: Fiabilidad (Integridad de cupos y cero sobreventa ante concurrencia)

| Parte | Pregunta | Contenido |
|-------|----------|-----------|
| **1. Fuente del estímulo** | ¿Quién o qué lo provoca? | Múltiples compradores operando simultáneamente desde la interfaz web |
| **2. Estímulo** | ¿Qué ocurre? | Envían solicitudes concurrentes de reserva (`CU-04`) o confluyen con confirmaciones tardías (`CU-07`) disputando los últimos cupos disponibles de una misma localidad (por ejemplo, 10 peticiones simultáneas de 2 boletas cuando solo quedan 2 cupos) |
| **3. Artefacto** | ¿Sobre qué parte? | Casos de uso de reserva y confirmación tardía en el núcleo junto con el adaptador de repositorio de persistencia relacional |
| **4. Entorno** | ¿En qué condiciones? | Operación normal con un evento `publicado`, previo a su hora de inicio y con inventario limitado en la localidad |
| **5. Respuesta** | ¿Qué debe hacer el sistema? | El adaptador de persistencia relacional ejecuta la lectura de cupo, validación de aforo y tope de 4 boletas por documento y evento (sumando reservas vigentes y boletas pagadas), y creación/actualización de la reserva dentro de una transacción atómica con bloqueo de registro sobre la localidad, confirmando únicamente las solicitudes que caben en el cupo real y rechazando las demás de forma controlada |
| **6. Medida de respuesta** | ¿Cómo se verifica? | **0% de sobreventa en el 100% de las pruebas concurrentes (la suma de boletas pagadas más reservas vigentes nunca excede el aforo de la localidad), 100% de las solicitudes excedentes rechazadas con mensaje claro y consistencia íntegra en la base de datos relacional** |

**Escenario redactado.** Múltiples compradores envían solicitudes concurrentes de reserva o confluyen con confirmaciones tardías sobre los últimos cupos disponibles de una localidad publicada antes de la hora de inicio del evento. El adaptador de persistencia relacional ejecuta la verificación y actualización de cupo dentro de una transacción atómica con bloqueo adecuado sobre la localidad, aceptando solo lo cubierto por el aforo real y rechazando el excedente, garantizando 0% de sobreventa, 100% de rechazos controlados para el excedente e integridad total en la base de datos relacional.

**Trazabilidad:** OB-01, RT-03, RN-01, SUP-04, RI-02, CU-04, CU-07.

---

### EAC-02: Modificabilidad (Intercambio de pasarela de pago o servicio de mensajería)

| Parte | Pregunta | Contenido |
|-------|----------|-----------|
| **1. Fuente del estímulo** | ¿Quién o qué lo provoca? | Administración cultural de la universidad / Equipo de desarrollo |
| **2. Estímulo** | ¿Qué ocurre? | Requiere sustituir la pasarela de pago activa por una segunda implementación o integrar un nuevo proveedor de pasarela de pago o de servicio de mensajería |
| **3. Artefacto** | ¿Sobre qué parte? | Puertos `PasarelaPago` y `ServicioMensajeria` en el núcleo, adaptadores externos correspondientes, punto de composición/arranque y archivos de configuración |
| **4. Entorno** | ¿En qué condiciones? | Tiempo de mantenimiento o configuración previa al despliegue del sistema, con los casos de uso del núcleo ya implementados |
| **5. Respuesta** | ¿Qué debe hacer el sistema? | El desarrollador agrega el nuevo adaptador implementando el puerto definido en el núcleo y ajusta exclusivamente los archivos de configuración o variables de entorno para que el punto de arranque inyecte la nueva implementación |
| **6. Medida de respuesta** | ¿Cómo se verifica? | **0 archivos modificados ni commits dentro del núcleo (dominio y casos de uso) en el historial de Git; sustitución funcional entre adaptadores verificada en menos de 1 día hábil cambiando únicamente configuración o variables de entorno** |

**Escenario redactado.** La administración universitaria solicita cambiar el proveedor de pasarela de pago o servicio de mensajería en tiempo de mantenimiento. El equipo agrega el adaptador concreto que implementa el puerto `PasarelaPago` o `ServicioMensajeria` y actualiza únicamente la configuración o variables de entorno en el punto de composición de la aplicación, logrando completar el cambio en menos de 1 día hábil con 0 modificaciones en los archivos del núcleo en el historial de Git.

**Trazabilidad:** OB-03, RT-01, RT-02, SUP-02, RI-01, RI-05, CU-06, CU-07, CU-08, CU-10.

---

### EAC-03: Testabilidad (Validación temporal determinista mediante reloj controlable)

| Parte | Pregunta | Contenido |
|-------|----------|-----------|
| **1. Fuente del estímulo** | ¿Quién o qué lo provoca? | Desarrollador o docente evaluador durante la validación funcional (`validacion.md`) |
| **2. Estímulo** | ¿Qué ocurre? | Necesita demostrar el vencimiento exacto de una reserva a los 10 minutos (con o sin pago pendiente), el rechazo de un pago tras el vencimiento o el cierre automático de ventas al llegar la hora de inicio del evento sin esperar en tiempo real |
| **3. Artefacto** | ¿Sobre qué parte? | Puerto `Reloj` en el núcleo, adaptador de reloj controlable y casos de uso dependientes del tiempo (`CU-04`, `CU-06`, `CU-07`, `CU-09`) |
| **4. Entorno** | ¿En qué condiciones? | Entorno de demostración o validación configurado con el adaptador de reloj controlable y datos de demostración cargados |
| **5. Respuesta** | ¿Qué debe hacer el sistema? | El adaptador de reloj controlable adelanta o fija la fecha y hora simulada consumida a través del puerto `Reloj`, haciendo que los casos de uso ejecuten la expiración de reservas, la liberación de cupos y el cierre de ventas de forma inmediata y determinista sin alterar el dominio |
| **6. Medida de respuesta** | ¿Cómo se verifica? | **100% de los escenarios temporales (límite de 10 minutos, confirmación tardía y cierre a la hora de inicio) demostrados de forma reproducible en `validacion.md` en menos de 2 minutos de ejecución real, con 0 esperas de reloj físico y 0 modificaciones al núcleo** |

**Escenario redactado.** Durante la validación funcional con datos de demostración, el evaluador necesita comprobar la expiración de una reserva a los 10 minutos y el cierre de ventas a la hora de inicio del evento sin esperar tiempo real. Utilizando el adaptador de reloj controlable inyectado en el puerto `Reloj`, los casos de uso evalúan el nuevo instante de tiempo de manera determinista, permitiendo completar y verificar el 100% de los escenarios temporales en menos de 2 minutos, con 0 esperas reales y 0 cambios en el núcleo.

**Trazabilidad:** OB-04, RT-05, RN-01, SUP-05, CU-04, CU-06, CU-07, CU-09.

---

### EAC-04: Fiabilidad (Consistencia en pagos, prevención de doble cobro y reembolso automático)

| Parte | Pregunta | Contenido |
|-------|----------|-----------|
| **1. Fuente del estímulo** | ¿Quién o qué lo provoca? | Comprador desde la interfaz web y respuesta asíncrona de la pasarela de pago externa |
| **2. Estímulo** | ¿Qué ocurre? | El comprador intenta pagar nuevamente una reserva cuyo intento previo quedó en estado `pendiente`, o la pasarela notifica una confirmación tardía `aprobado` cuando la reserva ya venció y la localidad se quedó sin cupo o el evento ya inició |
| **3. Artefacto** | ¿Sobre qué parte? | Casos de uso de pago (`CU-06`) y confirmación tardía (`CU-07`), entidad `Pago`, y puertos `PasarelaPago`, `ServicioMensajeria` y `Reloj` |
| **4. Entorno** | ¿En qué condiciones? | Operación normal con transacciones electrónicas asíncronas o latencia en la respuesta de la pasarela |
| **5. Respuesta** | ¿Qué debe hacer el sistema? | El sistema bloquea cualquier nuevo intento de cobro mientras exista un pago en estado `pendiente` sobre la reserva; si recibe una confirmación tardía aprobada cuando todavía hay cupo disponible, no ha iniciado el evento y se respeta el tope de 4 boletas, confirma la compra y emite las boletas (`CU-08`); de lo contrario, rechaza la emisión, dispara el reembolso automático por la misma pasarela y envía la notificación correspondiente al comprador |
| **6. Medida de respuesta** | ¿Cómo se verifica? | **0% de cobros duplicados sobre reservas con pago `pendiente`, 100% de confirmaciones tardías inválidas compensadas con orden de reembolso automático y registro de notificación al comprador, manteniendo intacta la capacidad real de la localidad** |

**Escenario redactado.** En operación normal con latencia de pasarela, un comprador intenta reintentar un pago `pendiente` o llega una confirmación tardía `aprobado` después de vencer la reserva sin que haya cupo o habiendo iniciado el evento. Los casos de uso `CU-06` y `CU-07` impiden el reintento sobre el estado `pendiente` y, ante la imposibilidad de confirmar la compra tardía, solicitan de inmediato el reembolso automático a la pasarela y notifican al comprador, asegurando 0% de dobles cobros y 100% de compensaciones ejecutadas sin sobreventa.

**Trazabilidad:** OB-01, OB-04, RN-01, SUP-02, CU-06, CU-07.

---

### EAC-05: Seguridad (Integridad y no predictibilidad de boletas con código QR)

| Parte | Pregunta | Contenido |
|-------|----------|-----------|
| **1. Fuente del estímulo** | ¿Quién o qué lo provoca? | Comprador legítimo y usuario tercero que intenta inferir o falsificar códigos de boletas emitidas |
| **2. Estímulo** | ¿Qué ocurre? | El sistema emite múltiples boletas tras pagos aprobados y un usuario tercero intenta predecir el código de una boleta ajena a partir de códigos previos |
| **3. Artefacto** | ¿Sobre qué parte? | Generador de `Boleta` y `CodigoQR` en el núcleo y adaptador de renderizado QR / mensajería (`CU-08`) |
| **4. Entorno** | ¿En qué condiciones? | Operación normal con compradores identificados sin cuentas ni contraseñas (`documento`, `correo`, `celular`) |
| **5. Respuesta** | ¿Qué debe hacer el sistema? | Genera para cada cupo pagado una `Boleta` con código único, criptográficamente aleatorio y no consecutivo junto con su imagen `CodigoQR` individual, vinculada al documento y reserva del comprador y entregada exclusivamente por el canal de mensajería registrado y la confirmación inmediata |
| **6. Medida de respuesta** | ¿Cómo se verifica? | **0% de colisiones o códigos consecutivos/predecibles entre todas las boletas emitidas y 100% de boletas pagadas acompañadas de su imagen `CodigoQR` individual válida y registro de entrega al comprador titular** |

**Escenario redactado.** Durante la operación normal sin cuentas ni contraseñas para compradores, el sistema emite múltiples boletas tras pagos aprobados mientras terceros intentan predecir códigos válidos. El núcleo y el adaptador de QR generan códigos únicos, criptográficamente aleatorios y no consecutivos con imagen `CodigoQR` individual entregada al titular, garantizando 0% de códigos predecibles o duplicados y 100% de emisión y entrega íntegra.

**Trazabilidad:** OB-02, OB-04, RN-01, SUP-04, CU-08.

---

### EAC-06: Desempeño y Usabilidad (Compra digital y entrega de QR sin fricción)

| Parte | Pregunta | Contenido |
|-------|----------|-----------|
| **1. Fuente del estímulo** | ¿Quién o qué lo provoca? | Comprador (estudiante, egresado o público general) desde el navegador web |
| **2. Estímulo** | ¿Qué ocurre? | Ingresa a la cartelera pública para consultar un evento, elegir localidad, identificarse sin crear cuenta ni contraseña, reservar, pagar y recibir sus boletas con código QR |
| **3. Artefacto** | ¿Sobre qué parte? | Interfaz web de comprador (`RT-06`), casos de uso del núcleo (`CU-03`, `CU-04`, `CU-05`, `CU-06`, `CU-08`) y adaptadores locales/simulados de SIA, pasarela, QR y mensajería |
| **4. Entorno** | ¿En qué condiciones? | Operación normal en entorno de despliegue local/demostración con datos de prueba cargados y pago aprobado en el primer intento |
| **5. Respuesta** | ¿Qué debe hacer el sistema? | Guía al comprador en un flujo directo sin registro ni contraseña (solicitando únicamente documento, correo y celular), aplica automáticamente el descuento institucional vía `ServicioSIA`, procesa el pago y muestra/envía las boletas con imagen `CodigoQR` |
| **6. Medida de respuesta** | ¿Cómo se verifica? | **El flujo completo de consulta, reserva, pago aprobado y entrega digital con `CodigoQR` se completa en menos de 2 minutos en el 100% de los recorridos de `validacion.md`, con tiempo de respuesta del servidor menor a 2 segundos por operación en entorno local** |

**Escenario redactado.** Un comprador ingresa a la plataforma web en operación normal para adquirir boletas de un evento publicado sin crear cuenta ni contraseña. La interfaz web y los casos de uso del núcleo guían el recorrido directo de consulta, reserva, descuento automático vía SIA, pago y emisión de QR, completando todo el proceso en menos de 2 minutos con tiempos de respuesta menores a 2 segundos por paso en el 100% de las validaciones.

**Trazabilidad:** OB-02, OB-05, RT-06, RN-01, SUP-01, SUP-02, SUP-04, CU-04, CU-06, CU-08.

---

## 3. Tabla de restricciones

| ID | Restricción | Tipo | Origen | Impacto arquitectónico esperado |
|----|-------------|------|--------|---------------------------------|
| **RT-01** | Elegir y justificar en un ADR entre arquitectura hexagonal o Clean Architecture comparando ambas opciones frente a los drivers; el núcleo (dominio y casos de uso) no puede depender de frameworks, base de datos, web ni proveedores y solo se comunica con el exterior por puertos. | Técnica | Docente (`vision.md`) | Estructura modular estricta con regla de dependencia hacia adentro verificada en cada Pull Request; mitiga `RI-01` y `RI-05`. |
| **RT-02** | Cambiar o integrar la pasarela de pago y el servicio de mensajería debe lograrse agregando adaptadores y modificando únicamente archivos de configuración o variables de entorno, sin editar ningún archivo del núcleo en el historial de Git. | Técnica | Docente (`vision.md`) | Exige puertos de salida agnósticos al proveedor (`PasarelaPago`, `ServicioMensajeria`) e inyección/composición de adaptadores en el arranque. |
| **RT-03** | Los datos del sistema deben persistirse en una base de datos relacional, elegida y justificada en un ADR de persistencia. | Técnica | Docente (`vision.md`) | Define puertos de repositorio en el núcleo y adaptadores relacionales con transacciones ACID y bloqueos para proteger el aforo (`RI-02`). |
| **RT-04** | Las tecnologías de backend, frontend y base de datos son de libre elección, pero cada una debe justificarse en un ADR frente a los drivers del proyecto (no basta con la familiaridad previa del equipo). | Técnica | Docente (`vision.md`) | Condiciona la selección del stack a criterios verificables de modificabilidad, portabilidad e integración con puertos y adaptadores. |
| **RT-05** | El tiempo debe modelarse como un puerto (`Reloj`) con dos implementaciones: un reloj del sistema y un reloj controlable. | Técnica | Docente (`vision.md`) | Aísla la noción de tiempo del núcleo y permite demostrar vencimientos de 10 minutos y cierre de ventas sin esperas reales (`SUP-05`). |
| **RT-06** | El sistema debe entregarse funcional de principio a fin con interfaz web para administración y usuario conectadas al mismo núcleo (una API sola no basta). | Técnica | Docente (`vision.md`) | Impone dos adaptadores de entrada web (organizador y comprador) consumiendo los mismos casos de uso del núcleo sin duplicar reglas en frontend. |
| **RT-07** | El código debe aplicar Clean Code y SOLID, incluir un script de datos de demostración (al menos un organizador, eventos con localidades, compradores de prueba y SIA simulado con estudiantes y egresados), un `README.md` ejecutable desde cero y documentación en `docs/` coherente con el código. | Técnica | Docente (`vision.md`) | Exige estándares de revisión de código, adaptadores simulados configurables (`SUP-01`, `SUP-02`), arranque automatizado de demo y control de coherencia documental (`RI-03`). |
| **RN-01** | El sistema debe cumplir estrictamente todas las reglas de negocio de boletería dentro del núcleo: estados `borrador`/`publicado`/`cancelado`, inmutabilidad de localidades publicadas, cero sobreventa, identificación sin contraseña, precios en COP (`SUP-03`), límite de 1 a 4 boletas por reserva y tope de 4 por documento y evento sumando reservas vigentes y boletas pagadas (`SUP-04`), vigencia de 10 minutos (corre aun con pago `pendiente`), cierre a la hora de inicio, tarifas SIA (50% estudiante, 30% egresado, 50% ambos en 1 boleta por evento), estados de pago (`aprobado`, `rechazado`, `pendiente`), confirmación tardía (confirma si hay cupo y no ha iniciado; si no, reembolso automático y notificación), boleta individual con código aleatorio no consecutivo e imagen `CodigoQR` y cancelación con reembolso y notificación. | Negocio | Docente (`vision.md`) | Concentra todas las invariantes y transiciones de estado en entidades (`Evento`, `Localidad`, `Comprador`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`) y casos de uso dentro del núcleo. |
| **RN-02** | El proyecto se desarrolla en una Semana 0 más dos iteraciones de una semana, con equipo de 4 integrantes bajo roles TSPi (doble asignación de Gerente de soporte en `roles.md`), flujo SDD (`spec.md`, `plan.md`, `tasks.md`, `validacion.md`), tablero en GitHub Projects con *sub-issues* ≤ 4 h y uso de IA documentado en `docs/USO_IA.md`. | Proceso / Negocio | Docente (`vision.md`) | Acota el alcance a un MVP priorizado sin funcionalidades fuera de alcance (`RI-04`) y exige trazabilidad por ID entre drivers, specs, issues, PRs y commits (`RI-03`). |

---

## 4. Preocupaciones arquitectónicas

| ID | Preocupación | Justificación arquitectónica |
|----|--------------|------------------------------|
| **PA-01** | Aislamiento estricto del núcleo y regla de dependencia | El núcleo (`Evento`, `Localidad`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`, `Comprador`, `Organizador` y casos de uso) debe permanecer libre de importaciones a frameworks web, ORM, SQL o SDKs externos. Todo acceso externo se declara mediante puertos dentro del núcleo y ambas interfaces web convergen en los mismos casos de uso, absorbiendo además cualquier ajuste al formalizar el estilo arquitectónico (`RT-01`, `RT-06`, `RI-01`, `RI-05`). |
| **PA-02** | Transacciones y bloqueos en persistencia relacional | Validar cupos en memoria no evita condiciones de carrera entre compradores concurrentes o confirmaciones tardías. El adaptador de persistencia relacional debe encapsular la consulta de cupo, el control del tope de 4 boletas por documento y la reserva de lugares dentro de transacciones ACID con bloqueo pesimista o nivel de aislamiento apropiado sobre la localidad (`OB-01`, `RT-03`, `RN-01`, `SUP-04`, `EAC-01`, `RI-02`). |
| **PA-03** | Abstracción del tiempo como puerto (`Reloj`) | La caducidad de 10 minutos de las reservas (incluso con pago `pendiente`) y el cierre de ventas a la hora de inicio dependen del tiempo. Encapsular la hora actual en la interfaz `Reloj` permite inyectar el reloj del sistema en ejecución normal y un reloj controlable en validación y demos sin contaminar el dominio (`RT-05`, `RN-01`, `SUP-05`, `EAC-03`). |
| **PA-04** | Idempotencia, máquina de estados de pago y compensación automática | Los pagos electrónicos involucran reintentos y respuestas asíncronas tardías. Se debe modelar explícitamente el ciclo entre `pendiente`, `rechazado` y `aprobado` junto con la compensación mediante reembolso automático (registrada como estado `reembolsado` según `ADR-005`), impidiendo reintentos sobre un pago `pendiente` y ejecutando reembolso por la misma pasarela y notificación cuando una confirmación tardía llegue sin cupo o tras iniciar el evento, o al cancelar un evento (`OB-04`, `RN-01`, `EAC-04`). |
| **PA-05** | Desacoplamiento e intercambiabilidad de proveedores externos por configuración | La universidad exige libertad para sustituir pasarelas de pago y servicios de mensajería en el futuro, además de desacoplar el SIA. Los puertos `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` deben definir contratos propios del dominio, componiendo los adaptadores concretos —incluyendo al menos dos implementaciones intercambiables de pasarela de pago y de servicio de mensajería (p. ej., consola y archivo) más el SIA simulado— únicamente mediante configuración externa en el punto de arranque (`OB-03`, `RT-02`, `RT-07`, `SUP-01`, `SUP-02`, `EAC-02`). |
| **PA-06** | Generación segura de boletas QR y flujo sin contraseñas | El comprador no crea cuentas ni perfiles persistentes (`OB-02`, `RN-01`); los códigos de boleta deben generarse de forma única, criptográficamente aleatoria y no consecutiva con su imagen `CodigoQR` individual, manteniendo un recorrido web ágil (menor a 2 minutos) y entrega verificable al comprador titular vía `ServicioMensajeria` (`EAC-05`, `EAC-06`). |

---

## 5. Matriz de priorización

> **Criterio de clasificación:** La importancia considera tanto el valor de negocio universitario (`OB-01` a `OB-05`) como las restricciones obligatorias del stakeholder Docente (`Alto` poder e interés en `vision.md`), de modo que ningún habilitante o ADR obligatorio quede relegado como opcional.

| Importancia / Dificultad | Alta Dificultad Técnica | Baja Dificultad Técnica |
|---|---|---|
| **Alta Importancia para el Negocio** | **Atender primero (Zona de riesgo):**<br>- CU-04<br>- CU-06<br>- CU-07<br>- CU-09<br>- CU-10<br>- EAC-01<br>- EAC-02<br>- EAC-03<br>- EAC-04<br>- RT-01<br>- RT-02<br>- RT-03<br>- RT-05<br>- RN-01<br>- RN-02<br>- PA-01<br>- PA-02<br>- PA-03<br>- PA-04<br>- PA-05 | **Hacer ya (Valor rápido y habilitantes):**<br>- CU-01<br>- CU-02<br>- CU-03<br>- CU-05<br>- CU-08<br>- EAC-05<br>- EAC-06<br>- RT-04<br>- RT-06<br>- RT-07<br>- PA-06 |
| **Baja Importancia para el Negocio** | **Cuestionar o reevaluar:**<br>- Extensiones fuera del MVP frente a `RN-02` / `RI-04` (p. ej. lectura QR en puerta, cuentas con contraseña o reservas multi-localidad) | **Hacer si sobra tiempo:**<br>- Pulido visual menor en pantallas web (sin diseño gráfico complejo) y mejoras cosméticas de cartelera una vez validado el MVP |

### Detalle por cuadrante

#### 1. Alta importancia, alta dificultad: Atender primero (Zona de riesgo)
- **CU-04**: Crear reserva temporal de boletas con control de concurrencia, descuento SIA y cero sobreventa.
- **CU-06**: Procesar y reintentar pago de reserva con pasarela intercambiable.
- **CU-07**: Procesar confirmación tardía de pago con revalidación atómica, emisión o reembolso automático.
- **CU-09**: Liberar reservas vencidas y cerrar ventas mediante puerto `Reloj`.
- **CU-10**: Cancelar evento cultural orquestando salida de cartelera, anulación de reservas, reembolsos en `PasarelaPago` y notificación masiva en `ServicioMensajeria`.
- **EAC-01**: Fiabilidad (Integridad de cupos y cero sobreventa ante concurrencia).
- **EAC-02**: Modificabilidad (Intercambio de pasarela de pago o mensajería con 0 cambios en el núcleo).
- **EAC-03**: Testabilidad (Validación temporal determinista en menos de 2 minutos).
- **EAC-04**: Fiabilidad (Prevención de doble cobro y compensación automática).
- **RT-01**: Arquitectura hexagonal o Clean Architecture con núcleo completamente aislado (`RI-01`, `RI-05`).
- **RT-02**: Intercambio de pasarela y mensajería solo mediante configuración/variables de entorno.
- **RT-03**: Persistencia en base de datos relacional con soporte transaccional (`RI-02`).
- **RT-05**: Modelado del tiempo como puerto `Reloj` (sistema y controlable).
- **RN-01**: Cumplimiento integral de las reglas críticas de boletería cultural dentro del núcleo.
- **RN-02**: Gestión estricta del proyecto en Semana 0 + dos iteraciones de 1 semana bajo roles TSPi, flujo SDD, *sub-issues* ≤ 4 h y trazabilidad documental (`RI-03`, `RI-04`).
- **PA-01**: Aislamiento estricto del núcleo y regla de dependencia.
- **PA-02**: Transacciones y bloqueos en persistencia relacional.
- **PA-03**: Abstracción del tiempo como puerto (`Reloj`).
- **PA-04**: Idempotencia, máquina de estados de pago y compensación automática.
- **PA-05**: Desacoplamiento e intercambiabilidad de proveedores externos por configuración.

#### 2. Alta importancia, baja dificultad: Hacer ya (Valor rápido y habilitantes)
- **CU-01**: Registrar y editar evento en borrador (prerequisito de cartelera y compras).
- **CU-02**: Publicar evento en cartelera bloqueando edición de localidades.
- **CU-03**: Consultar cartelera pública y cupo disponible por localidad.
- **CU-05**: Consultar SIA y aplicar descuento institucional (50% / 30% en 1 boleta por evento).
- **CU-08**: Emitir y entregar boletas con códigos aleatorios y `CodigoQR`.
- **EAC-05**: Seguridad (Integridad y no predictibilidad de boletas con código QR).
- **EAC-06**: Desempeño y Usabilidad (Flujo completo de compra y entrega de QR en menos de 2 minutos).
- **RT-04**: Selección y justificación formal en ADR del stack tecnológico antes de implementar dependencias (`AGENTS.md`).
- **RT-06**: Interfaz web de administración y de comprador conectadas al mismo núcleo.
- **RT-07**: Clean Code, SOLID, script de datos de demostración (requerido para validar `EAC-03` y `EAC-06`), `README.md` ejecutable y coherencia en `docs/` (`RI-03`).
- **PA-06**: Generación segura de boletas QR y flujo sin contraseñas.

#### 3. Baja importancia, baja dificultad: Hacer si sobra tiempo
- **Mejoras estéticas no esenciales en la interfaz web**: Ajustes menores de presentación visual en cartelera o formularios una vez completados y validados todos los escenarios funcionales y EAC del MVP (respetando la exclusión de diseño visual avanzado en `vision.md`).

#### 4. Baja importancia, alta dificultad: Cuestionar o reevaluar
- **Extensiones de alcance frente a `RN-02` / `RI-04`**: Cualquier funcionalidad excluida o no esencial en `vision.md` (cuentas con contraseña, lector físico QR en puerta, reservas multi-localidad, personalización gráfica compleja o integraciones reales con SIA/bancos) debe cuestionarse y descartarse de inmediato para proteger la entrega del MVP en dos iteraciones de una semana.

---

## 6. Escenarios (+1)

Inventario de escenarios que se diagraman en `docs/vistas/secuencias/` *(diagramas `.puml` pendientes de elaboración en las Iteraciones 1 y 2 según [`docs/arquitectura.md`](arquitectura.md#5-vistas-41))*. Cada escenario cubre al menos un caso de uso primario y evidencia uno o más EAC/ADR.

| ID | Escenario | Origen | Por qué es escenario | Archivo en `vistas/secuencias/` |
|----|-----------|--------|----------------------|---------------------------------|
| **ESC-01** | Crear reserva temporal de boletas bajo concurrencia | CU-04, EAC-01, EAC-03 y EAC-06 | Caso de uso primario de mayor riesgo técnico (cero sobreventa, `OB-01`, `RI-02`). Evidencia `ADR-001`, `ADR-002`, `ADR-003` y `ADR-004`: identifica al comprador sin contraseña, consulta `ServicioSIA` y `Reloj`, verifica tope de 4 boletas por documento/evento (reservas vigentes + pagadas), fija vigencia de 10 minutos y ejecuta bloqueo transaccional en BD relacional garantizando 0% de sobreventa en menos de 2 segundos. | [cu04-crear-reserva.puml](vistas/secuencias/cu04-crear-reserva.puml) |
| **ESC-02** | Procesar y reintentar pago con pasarela intercambiable | CU-06, EAC-02, EAC-04 y EAC-06 | Caso de uso primario atado a modificabilidad y consistencia (`OB-03`, `RT-02`). Evidencia `ADR-001`, `ADR-004` y `ADR-005`: invoca la implementación configurada de `PasarelaPago` sin acoplar el núcleo, valida vigencia y hora de inicio con `Reloj`, permite reintento ante `rechazado` y bloquea nuevos cobros ante `pendiente` (0% doble cobro). | [cu06-procesar-pago.puml](vistas/secuencias/cu06-procesar-pago.puml) |
| **ESC-03** | Procesar confirmación tardía de pago con emisión o reembolso automático | CU-07, EAC-01 y EAC-04 | Caso de uso primario de alto riesgo e idempotencia ante asincronía externa (`OB-04`, `RN-01`). Evidencia `ADR-002`, `ADR-003`, `ADR-004` y `ADR-005`: al aprobarse un pago `pendiente` tras vencer los 10 minutos, revalida atómicamente cupo, hora de inicio (`Reloj`) y tope de 4 boletas; si aún es válido, confirma la compra y emite boletas (`CU-08`), y si no puede confirmar, solicita reembolso automático por la misma `PasarelaPago` y notifica por `ServicioMensajeria`. | [cu07-confirmacion-tardia.puml](vistas/secuencias/cu07-confirmacion-tardia.puml) |
| **ESC-04** | Emitir y entregar boletas con código QR | CU-08, EAC-02, EAC-05 y EAC-06 | Caso de uso primario de negocio, seguridad y experiencia (`OB-02`, `RN-01`). Evidencia `ADR-004` y `ADR-006`: genera códigos criptográficamente aleatorios y no consecutivos con imagen `CodigoQR` individual, entrega la confirmación inmediata en web y dispara el envío vía puerto `ServicioMensajeria`. | [cu08-emitir-entregar-boletas.puml](vistas/secuencias/cu08-emitir-entregar-boletas.puml) |
| **ESC-05** | Liberar reservas vencidas y cerrar ventas con reloj controlable | CU-09 y EAC-03 | Caso de uso primario atado a testabilidad determinista (`RT-05`, `RN-01`, `SUP-05`). Evidencia `ADR-003`: al adelantar el tiempo mediante el adaptador de reloj controlable en el puerto `Reloj`, expira reservas de 10 minutos (incluso con pago `pendiente`) y cierra ventas al llegar la hora de inicio en menos de 2 minutos sin esperas reales. | [cu09-liberar-reservas-cerrar-ventas.puml](vistas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) |
| **ESC-06** | Cancelar evento cultural con reembolso y notificación masiva | CU-10, EAC-02 y EAC-04 | Caso de uso primario de orquestación multi-puerto (`OB-04`, `OB-05`, `RN-01`). Evidencia `ADR-001`, `ADR-004` y `ADR-005`: cambia el evento a `cancelado`, lo retira de cartelera, anula reservas vigentes, solicita reembolso automático de todas las boletas pagadas por la misma `PasarelaPago` y notifica a cada comprador mediante `ServicioMensajeria`. | [cu10-cancelar-evento.puml](vistas/secuencias/cu10-cancelar-evento.puml) |

Los seis EAC quedan cubiertos: `EAC-01` en `ESC-01` y `ESC-03`; `EAC-02` en `ESC-02`, `ESC-04` y `ESC-06`; `EAC-03` en `ESC-01` y `ESC-05`; `EAC-04` en `ESC-02`, `ESC-03` y `ESC-06`; `EAC-05` en `ESC-04`; y `EAC-06` en `ESC-01`, `ESC-02` y `ESC-04`. No queda ningún EAC huérfano.

---

## 7. Recorrido de validación por las vistas

Cada escenario recorre las 4 vistas del modelo 4+1 sin elementos faltantes:

| Escenario | Elementos tocados en Contexto | Elementos tocados en Vista Lógica | Elementos tocados en Vista de Procesos | Elementos tocados en Vista de Desarrollo | Elementos tocados en Vista Física |
|-----------|-------------------------------|-----------------------------------|----------------------------------------|------------------------------------------|-----------------------------------|
| **ESC-01** (`cu04-crear-reserva.puml`) | Comprador, Servicio SIA (simulado). | Comprador, Evento, Localidad, Reserva. | Interfaz web comprador, Servidor de aplicación (núcleo), Servicio SIA, Base de datos relacional. | Adaptador Web Comprador, Caso de uso `CrearReserva`, Dominio (`Comprador`, `Evento`, `Localidad`, `Reserva`), Puertos `ConsultarDescuentoSIAPort`, `GestorTransacciones`, `ServicioSIA`, `Reloj` y `RepositorioEventos`/`Reservas`/`Boletas`, Adaptadores de BD Relacional, SIA y Reloj. | Dispositivo del Comprador, Nodo de Aplicación Web/Backend, Nodo de Base de Datos Relacional. |
| **ESC-02** (`cu06-procesar-pago.puml`) | Comprador, Pasarela de pago externa (simulada o real). | Comprador, Evento, Reserva, Pago. | Interfaz web comprador, Servidor de aplicación (núcleo), Base de datos relacional, Proveedor de pagos. | Adaptador Web Comprador, Caso de uso `ProcesarPago`, Dominio (`Evento`, `Reserva`, `Pago`), Puertos `Reloj` y `PasarelaPago`, Adaptador Pasarela Activa (por configuración), Adaptador BD Relacional. | Dispositivo del Comprador, Nodo de Aplicación Web/Backend, Nodo de Base de Datos Relacional, Servicio Externo/Simulado de Pasarela. |
| **ESC-03** (`cu07-confirmacion-tardia.puml`) | Pasarela de pago externa, Comprador, Servicio de mensajería. | Comprador, Evento, Localidad, Reserva, Pago, Boleta, CodigoQR. | Receptor de confirmación de pagos, Servidor de aplicación (núcleo), Base de datos relacional, Proveedor de pagos, Servicio de mensajería. | Adaptador de Entrada de Confirmación de Pago, Caso de uso `ProcesarConfirmacionTardia`, Dominio (`Comprador`, `Evento`, `Localidad`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`), Puertos `Reloj`, `PasarelaPago` y `ServicioMensajeria`, Adaptadores de Pasarela, Mensajería y BD Relacional. | Servicio Externo/Simulado de Pasarela, Nodo de Aplicación Web/Backend, Nodo de Base de Datos Relacional, Servicio de Mensajería. |
| **ESC-04** (`cu08-emitir-entregar-boletas.puml`) | Comprador, Servicio de mensajería. | Comprador, Reserva, Pago, Boleta, CodigoQR. | Interfaz web comprador, Servidor de aplicación (núcleo), Base de datos relacional, Servicio de mensajería. | Adaptador Web Comprador, Caso de uso `EmitirYEntregarBoletas`, Dominio (`Comprador`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`), Generador Criptográfico y QR, Puerto `ServicioMensajeria`, Adaptadores de Mensajería y BD Relacional. | Dispositivo del Comprador, Nodo de Aplicación Web/Backend, Nodo de Base de Datos Relacional, Servicio de Mensajería. |
| **ESC-05** (`cu09-liberar-reservas-cerrar-ventas.puml`) | Sistema / Evaluador (control de tiempo en demo). | Evento, Localidad, Reserva, Pago. | Proceso/acción de expiración y cierre, Servidor de aplicación (núcleo), Base de datos relacional. | Adaptador de Reloj (Sistema / Controlable), Caso de uso `LiberarReservasYCerrarVentas`, Dominio (`Evento`, `Localidad`, `Reserva`, `Pago`), Puerto `Reloj`, Adaptador BD Relacional. | Entorno de Ejecución / Demostración, Nodo de Aplicación Web/Backend, Nodo de Base de Datos Relacional. |
| **ESC-06** (`cu10-cancelar-evento.puml`) | Organizador, Pasarela de pago externa, Servicio de mensajería, Comprador. | Organizador, Comprador, Evento, Reserva, Pago, Boleta. | Interfaz web organizador, Servidor de aplicación (núcleo), Base de datos relacional, Proveedor de pagos, Servicio de mensajería. | Adaptador Web Organizador, Caso de uso `CancelarEvento`, Dominio (`Organizador`, `Comprador`, `Evento`, `Reserva`, `Pago`, `Boleta`), Puertos `PasarelaPago` y `ServicioMensajeria`, Adaptadores de Pasarela, Mensajería y BD Relacional. | Dispositivo del Organizador, Nodo de Aplicación Web/Backend, Nodo de Base de Datos Relacional, Servicios de Pasarela y Mensajería. |

---

## 8. Matriz de cobertura de drivers y ADR por vista

> **Estado actual en `docs/vistas/`:** Ya existen [`01-logica.puml`](vistas/01-logica.puml) y [`03-desarrollo.puml`](vistas/03-desarrollo.puml); `contexto.puml`, `02-procesos.puml`, `04-fisica.puml` y `vistas/secuencias/*.puml` están planificados para elaboración en las Iteraciones 1 y 2.

| Driver / ADR | Contexto (`vistas/contexto.puml`) | Vista Lógica (`vistas/01-logica.puml`) | Vista de Procesos (`vistas/02-procesos.puml`) | Vista de Desarrollo (`vistas/03-desarrollo.puml`) | Vista Física (`vistas/04-fisica.puml`) | Escenarios +1 (`vistas/secuencias/`) |
|---|---|---|---|---|---|---|
| **CU-04** (Crear reserva temporal) | X | X (`Comprador`, `Evento`, `Localidad`, `Reserva`) | X (Web Comprador, Backend, SIA, BD Relacional) | X (`CrearReserva`, Puertos `ServicioSIA`/`Reloj`, Repositorio Relacional) | X | X (`cu04-crear-reserva.puml`) |
| **CU-06** (Procesar y reintentar pago) | X | X (`Evento`, `Reserva`, `Pago`) | X (Backend, Pasarela de Pago, BD Relacional) | X (`ProcesarPago`, Puertos `Reloj`/`PasarelaPago`) | X | X (`cu06-procesar-pago.puml`) |
| **CU-07** (Confirmación tardía de pago) | X | X (`Comprador`, `Evento`, `Localidad`, `Reserva`, `Pago`, `Boleta`) | X (Receptor asíncrono, Backend, Pasarela, Mensajería) | X (`ProcesarConfirmacionTardia`, Adaptadores externos) | X | X (`cu07-confirmacion-tardia.puml`) |
| **CU-08** (Emitir y entregar boletas QR) | X | X (`Comprador`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`) | X (Web Comprador, Backend, Mensajería) | X (`EmitirYEntregarBoletas`, Adaptador QR/Mensajería) | X | X (`cu08-emitir-entregar-boletas.puml`) |
| **CU-09** (Liberar reservas y cerrar ventas) | X | X (`Evento`, `Localidad`, `Reserva`, `Pago`) | X (Proceso de expiración, Backend, BD Relacional) | X (`LiberarReservasYCerrarVentas`, Puerto `Reloj`) | X | X (`cu09-liberar-reservas-cerrar-ventas.puml`) |
| **CU-10** (Cancelar evento cultural) | X | X (`Organizador`, `Comprador`, `Evento`, `Reserva`, `Pago`, `Boleta`) | X (Web Organizador, Backend, Pasarela, Mensajería) | X (`CancelarEvento`, Puertos `PasarelaPago`/`ServicioMensajeria`) | X | X (`cu10-cancelar-evento.puml`) |
| **EAC-01** (0% sobreventa ante concurrencia) | | X (`Localidad`, `Reserva`) | X (Transacción ACID en BD Relacional) | X (Adaptador BD Relacional con bloqueo) | X (Nodo BD Relacional) | X (`cu04-crear-reserva.puml`, `cu07-confirmacion-tardia.puml`) |
| **EAC-02** (Cambio de pasarela/mensajería sin tocar núcleo) | X | | X (Composición de adaptadores externos) | X (Puertos `PasarelaPago`/`ServicioMensajeria`, Composición) | X (Variables de entorno / configuración) | X (`cu06-procesar-pago.puml`, `cu08-emitir-entregar-boletas.puml`, `cu10-cancelar-evento.puml`) |
| **EAC-03** (Validación temporal determinista en menos de 2 min) | | X (`Evento`, `Reserva`) | X (Inyección de `Reloj` controlable) | X (Puerto `Reloj`, Adaptador Controlable) | X (Entorno de demo/validación) | X (`cu04-crear-reserva.puml`, `cu09-liberar-reservas-cerrar-ventas.puml`) |
| **EAC-04** (0% doble cobro y 100% reembolso automático) | X | X (`Pago`, `Reserva`) | X (Backend, Pasarela, Mensajería) | X (Máquina de estados `Pago`, Compensación en `CU-07`/`CU-10`) | X | X (`cu06-procesar-pago.puml`, `cu07-confirmacion-tardia.puml`, `cu10-cancelar-evento.puml`) |
| **EAC-05** (QR único, aleatorio y no consecutivo) | X | X (`Boleta`, `CodigoQR`) | X (Web Comprador, Backend, Mensajería) | X (Generador aleatorio/QR) | X | X (`cu08-emitir-entregar-boletas.puml`) |
| **EAC-06** (Compra y entrega QR en menos de 2 min sin contraseña) | X | X (`Comprador`, `Reserva`, `Pago`, `Boleta`) | X (Web Comprador, Backend, SIA, Pasarela, Mensajería) | X (Adaptador Web Comprador y casos de uso sin autenticación) | X (Dispositivo Comprador y Nodo Web/Backend) | X (`cu04-crear-reserva.puml`, `cu06-procesar-pago.puml`, `cu08-emitir-entregar-boletas.puml`) |
| **RT-01 / PA-01** (Hexagonal/Clean y núcleo aislado) | | X (Entidades del dominio) | X (Núcleo compartido) | X (Capas, Puertos y regla de dependencia) | | X (`ESC-01` a `ESC-06`) |
| **RT-02 / PA-05** (Proveedores intercambiables por configuración) | X | | X (Adaptadores externos) | X (Puertos `PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`) | X (Configuración de arranque) | X (`cu06-procesar-pago.puml`, `cu08-emitir-entregar-boletas.puml`, `cu10-cancelar-evento.puml`) |
| **RT-03 / PA-02** (BD relacional y bloqueos de cupo) | | X (`Localidad`, `Reserva`, `Boleta`) | X (BD Relacional) | X (Repositorios y transacciones ACID) | X (Nodo BD Relacional) | X (`cu04-crear-reserva.puml`, `cu07-confirmacion-tardia.puml`) |
| **RT-04 / RT-07 / RN-02** (Stack justificado, simuladores, demo y proceso) | X (Actores y simuladores) | | X (Adaptadores simulados y script demo) | X (Módulos configurables y datos de prueba) | X (Entorno reproducible local) | |
| **RT-05 / PA-03** (Puerto `Reloj`, 10 min y cierre de ventas) | | X (`Evento`, `Reserva`) | X (Evaluación temporal) | X (Puerto `Reloj` y 2 adaptadores) | X (Configuración de reloj) | X (`cu04-crear-reserva.puml`, `cu09-liberar-reservas-cerrar-ventas.puml`) |
| **RT-06** (Dos interfaces web sobre el mismo núcleo) | X (`Organizador`, `Comprador`) | | X (Web Organizador, Web Comprador, Backend) | X (Adaptadores de entrada web compartiendo casos de uso) | X (Dispositivos y Nodo Web/Backend) | X (`cu04-crear-reserva.puml`, `cu10-cancelar-evento.puml`) |
| **RN-01 / PA-04 / PA-06** (Reglas de boletería, pagos, QR y sin contraseña) | X | X (Todas las entidades del dominio) | X (Backend, SIA, Pasarela, Mensajería) | X (Dominio, Máquina de estados `Pago`, Generador QR) | X | X (`ESC-01` a `ESC-06`) |
| [**ADR-001**](adr/ADR-001-estilo-arquitectonico.md) — Estilo arquitectónico (Arquitectura Hexagonal) | | X | X (Núcleo y adaptadores) | X (Estructura de módulos y puertos) | | X (`ESC-01` a `ESC-06`) |
| [**ADR-002**](adr/ADR-002-persistencia-relacional-y-bloqueos.md) — Motor PostgreSQL y bloqueo pesimista (Cero sobreventa) | | X (`Localidad`, `Reserva`) | X (BD Relacional) | X (Adaptador BD Relacional) | X (Nodo BD Relacional) | X (`cu04-crear-reserva.puml`, `cu07-confirmacion-tardia.puml`) |
| [**ADR-003**](adr/ADR-003-puerto-reloj.md) — Modelado del puerto `Reloj` (sistema y controlable) | | X (`Evento`, `Reserva`) | X (Expiración y cierre) | X (Puerto `Reloj` y adaptadores) | X (Configuración de entorno) | X (`cu04-crear-reserva.puml`, `cu09-liberar-reservas-cerrar-ventas.puml`) |
| [**ADR-004**](adr/ADR-004-inyeccion-proveedores-externos.md) — Inyección por configuración de `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` | X | | X (Adaptadores externos/simulados) | X (Puertos de salida y punto de composición) | X (Variables de entorno) | X (`cu04-crear-reserva.puml`, `cu06-procesar-pago.puml`, `cu08-emitir-entregar-boletas.puml`, `cu10-cancelar-evento.puml`) |
| [**ADR-005**](adr/ADR-005-maquina-estados-pago-y-compensacion.md) — Máquina de estados de `Pago`, idempotencia y reembolso automático | X | X (`Pago`, `Reserva`) | X (Backend, Pasarela, Mensajería) | X (Dominio `Pago` y casos de uso `CU-06`/`CU-07`/`CU-10`) | | X (`cu06-procesar-pago.puml`, `cu07-confirmacion-tardia.puml`, `cu10-cancelar-evento.puml`) |
| [**ADR-006**](adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) — Generación segura de boletas y `CodigoQR` sin cuentas | X | X (`Boleta`, `CodigoQR`) | X (Web Comprador, Backend, Mensajería) | X (Adaptador QR y entrega sin contraseñas) | | X (`cu08-emitir-entregar-boletas.puml`) |
| [**ADR-007**](adr/ADR-007-stack-tecnologico.md) — Selección de stack tecnológico (Backend FastAPI y Frontend Vue 3) | | | X (Web Organizador, Web Comprador, Backend) | X (Adaptadores web y servidor) | X (Despliegue de nodos) | X (`cu04-crear-reserva.puml`, `cu10-cancelar-evento.puml`) |