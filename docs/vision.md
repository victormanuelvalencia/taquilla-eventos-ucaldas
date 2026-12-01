# Documento de visión: Sistema de boletería para eventos culturales universitarios (Taquilla Eventos UCaldas)

> **Enunciado.** La universidad organiza conciertos, obras de teatro y conferencias abiertos a estudiantes, egresados y público general.
> Hoy las boletas se venden en efectivo en una taquilla y se controlan con listas impresas: hay filas largas y se venden más boletas que cupos. La universidad quiere vender en línea y cobrar por medios electrónicos. Además, da libertad al equipo para elegir con qué pasarela de pago y con qué servicio de mensajería trabajar, y ambos pueden cambiar en el futuro. Por eso, el sistema debe estar estructurado de forma que la pasarela de pago y el servicio de mensajería se puedan cambiar e integrar fácilmente.

## 1. Problema u oportunidad

Actualmente, la venta de boletas para los eventos culturales de la universidad (conciertos, obras de teatro y conferencias) depende de una taquilla presencial con pagos en efectivo y control manual mediante listas impresas. Este proceso genera filas largas para los asistentes, dificulta la verificación de descuentos para estudiantes y egresados y provoca errores de control de aforo que derivan en la venta de más boletas que los cupos reales disponibles. Digitalizar la venta y el recaudo en línea representa la oportunidad de eliminar la sobreventa, agilizar el acceso a los eventos y dotar a la universidad de flexibilidad para cambiar sus proveedores de pagos electrónicos y mensajería sin depender de un único tercero.

## 2. Objetivos de negocio

| ID | Objetivo de negocio (medible) | Atributo de calidad que implica |
|----|-------------------------------|---------------------------------|
| **OB-01** | Eliminar en un 100% la sobreventa de boletas por localidad, garantizando que nunca se reserve ni se venda por encima del cupo disponible. | Fiabilidad (integridad de datos) y Consistencia |
| **OB-02** | Permitir completar la consulta, reserva y pago en línea de boletas con entrega digital mediante código QR en menos de 2 minutos, eliminando las filas en taquilla física. | Desempeño (comportamiento temporal) y Usabilidad |
| **OB-03** | Permitir que la universidad cambie de proveedor de pasarela de pago o de servicio de mensajería sin interrumpir la lógica comercial de venta ni requerir reescritura del negocio, habilitando la sustitución de proveedores en menos de 1 día hábil. | Modificabilidad (desacoplamiento) y Mantenibilidad |
| **OB-04** | Automatizar el 100% de las reglas críticas de negocio: descuentos institucionales vía SIA (50% estudiantes y 30% egresados en una boleta por evento), vencimiento de reservas a los 10 minutos, confirmaciones tardías, cierre de ventas a la hora de inicio y reembolsos por cancelación. | Exactitud funcional y Fiabilidad |
| **OB-05** | Centralizar el 100% de la gestión de cartelera por parte de los organizadores y la compra digital por parte de los asistentes en una única plataforma web operativa de principio a fin. | Disponibilidad y Usabilidad |

## 3. Alcance

### Qué SÍ incluye

- **Módulo de administración (organizador):** Registro de eventos en estado borrador (nombre, fecha, hora de inicio, lugar y una o varias localidades con aforo y precio en pesos colombianos), publicación en cartelera (impidiendo modificar localidades una vez publicado) y cancelación de eventos con salida de cartelera, anulación de reservas vigentes, reembolso automático de boletas pagadas por el mismo medio de pago y notificación a cada comprador.
- **Módulo de usuario (comprador):** Consulta de eventos publicados y cupo disponible por localidad, identificación sin contraseña (número de documento, correo y celular) y creación de reservas de 1 a 4 boletas para un solo evento y una sola localidad, respetando el tope máximo de 4 boletas por comprador y evento (sumando reservas vigentes y pagadas).
- **Gestión de vigencia y cierre de ventas:** Apartado temporal de cupos durante 10 minutos (el plazo corre aunque el pago esté pendiente), liberación automática del cupo al vencer y bloqueo de nuevas reservas y pagos desde la hora de inicio del evento.
- **Tarifas diferenciales vía SIA:** Consulta del documento del comprador para aplicar 50% de descuento a estudiantes y 30% a egresados (50% si cumple ambas condiciones), limitado a una sola boleta por evento (la del comprador); las demás boletas pagan precio completo, igual que el público general.
- **Gestión de pagos y confirmación tardía:** Manejo de estados aprobado, rechazado (la reserva sigue vigente y permite reintentar dentro del plazo) y pendiente (bloquea nuevos intentos sobre la misma reserva hasta recibir respuesta para evitar doble cobro), además de confirmación tardía (confirma la compra si todavía hay cupo y el evento no ha iniciado; de lo contrario, reembolsa automáticamente y notifica al comprador).
- **Emisión y entrega de boletas:** Generación de una boleta por cada cupo pagado con código único, aleatorio y no consecutivo, generación de la imagen de su código QR por el sistema y envío al comprador mediante el servicio de mensajería.
- **Adaptadores intercambiables por configuración:** Integración desacoplada con al menos dos implementaciones intercambiables de pasarela de pago y servicio de mensajería seleccionables por configuración, además de adaptadores para el SIA simulado, base de datos relacional y reloj (del sistema y controlable).

### Qué NO incluye (o no se asegura)

- Creación de cuentas con contraseña, inicio de sesión o gestión de perfiles persistentes para compradores.
- Diseño visual avanzado o personalización gráfica compleja de las pantallas web.
- Integración en producción con el SIA real de la universidad ni procesamiento financiero real (se utilizan adaptadores simulados o entornos de prueba con datos de demostración).
- Aplicación móvil o lector físico para control de ingreso y escaneo de códigos QR en la puerta del evento.
- Reventa, transferencia de boletas entre personas o reserva simultánea de múltiples localidades o eventos en una misma reserva.
- Suite de pruebas automatizadas (la validación del producto se realiza escenario por escenario en `validacion.md`).

## 4. Stakeholders

### Stakeholders de negocio

| Rol | Preocupaciones | Poder | Interés |
|-----|----------------|-------|---------|
| **Comprador (estudiante, egresado o público general)** | Comprar boletas rápido sin filas ni contraseñas, recibir el descuento que le corresponde, evitar cobros duplicados y obtener sus boletas con QR de forma oportuna. | Bajo | Alto |
| **Organizador de eventos** | Gestionar eventos y localidades con claridad, evitar la sobreventa de aforo y cancelar eventos con reembolsos y notificaciones automatizadas. | Alto | Alto |
| **Administración cultural de la universidad** | Modernizar la boletería, garantizar control transparente de cupos y recaudos, y conservar libertad para cambiar de pasarela de pago o mensajería en el futuro. | Alto | Medio |

### Stakeholders técnicos

| Rol | Preocupaciones | Poder | Interés |
|-----|----------------|-------|---------|
| **Docente (Arquitectura de Soluciones de Software)** | Cumplimiento estricto de las exigencias arquitectónicas, regla de dependencia, coherencia entre documentación y código, y trazabilidad del proceso SDD/TSPi. | Alto | Alto |
| **Equipo de desarrollo (4 integrantes TSPi)** | Diseñar, justificar y construir un MVP funcional en dos iteraciones con Clean Code, SOLID, documentación coherente y núcleo desacoplado. | Alto | Alto |
| **Proveedores de sistemas externos (Pasarelas, Mensajería y SIA)** | Contratos de comunicación claros (o simulación fiel) para consultas académicas, estados de pago, reembolsos y entrega de notificaciones. | Medio | Bajo |

## 5. Restricciones

| ID | Restricción | Tipo | Origen | Impacto arquitectónico |
|----|-------------|------|--------|------------------------|
| **RT-01** | El equipo debe elegir y justificar en un ADR entre arquitectura hexagonal o Clean Architecture comparando ambas opciones frente a los drivers; el núcleo (dominio y casos de uso) no puede depender de frameworks, base de datos, web ni proveedores y solo se comunica con el exterior por puertos. | Técnica | Docente | Define la estructura modular del código y una regla de dependencia estricta verificada en cada Pull Request. |
| **RT-02** | Cambiar o integrar la pasarela de pago y el servicio de mensajería debe lograrse agregando adaptadores y modificando únicamente archivos de configuración o variables de entorno, sin editar ningún archivo del núcleo en el historial de Git. | Técnica | Docente | Exige puertos de salida agnósticos al proveedor e inyección/composición de adaptadores en el arranque de la aplicación. |
| **RT-03** | Los datos del sistema deben persistirse en una base de datos relacional, elegida y justificada en un ADR de persistencia. | Técnica | Docente | Requiere puertos de repositorio en el núcleo y adaptadores de persistencia relacional con transacciones para proteger el aforo. |
| **RT-04** | Las tecnologías de backend, frontend y base de datos son de libre elección, pero cada una debe justificarse en un ADR frente a los drivers del proyecto (no basta con la familiaridad previa del equipo). | Técnica | Docente | Condiciona la selección del stack a criterios verificables de modificabilidad, portabilidad e integración con puertos y adaptadores. |
| **RT-05** | El tiempo debe modelarse como un puerto con dos implementaciones: un reloj del sistema y un reloj controlable. | Técnica | Docente | Permite demostrar vencimientos de reservas (10 minutos) y cierre de ventas sin esperar en tiempo real ni contaminar el dominio. |
| **RT-06** | El sistema debe entregarse funcional de principio a fin con interfaz web para administración y usuario conectadas al mismo núcleo (una API sola no basta). | Técnica | Docente | Obliga a exponer adaptadores de entrada web conectados a los mismos casos de uso del núcleo, manteniendo toda la lógica centralizada. |
| **RT-07** | El código debe aplicar Clean Code y SOLID, incluir un script de datos de demostración (al menos un organizador, eventos con localidades, compradores de prueba y SIA simulado con estudiantes y egresados), un `README.md` ejecutable desde cero y documentación en `docs/` coherente con el código. | Técnica | Docente | Exige estándares de revisión de código, carga automatizada de escenarios de demostración y trazabilidad entre diseño e implementación. |
| **RN-01** | El sistema debe cumplir estrictamente todas las reglas de negocio de boletería (borrador/publicación, inmutabilidad de localidades publicadas, cero sobreventa, límite de 4 boletas, plazo de 10 minutos, estados de pago, confirmación tardía, QR único no consecutivo, tarifas SIA en 1 boleta, cancelación con reembolso y cierre a la hora de inicio). | Negocio | Docente | Concentra las invariantes y transiciones de estado en entidades y casos de uso dentro del núcleo. |
| **RN-02** | El proyecto se desarrolla en una Semana 0 (planeación y arquitectura inicial) más dos iteraciones de una semana, con un equipo de 4 integrantes bajo roles TSPi (con doble asignación documentada del rol de Gerente de soporte en `roles.md`), flujo SDD (`spec.md`, `plan.md`, `tasks.md`, `validacion.md`), tablero en GitHub Projects con *sub-issues* de máximo 4 horas y uso de agente de IA bajo revisión humana obligatoria registrado en `docs/USO_IA.md`. | Proceso / Negocio | Docente | Acota el alcance a un MVP priorizado por matriz de importancia y dificultad, asegurando trazabilidad por ID entre drivers, specs, issues, PRs y commits. |

## 6. Supuestos y riesgos iniciales

### 6.1 Supuestos

| ID | Supuesto adoptado | Validar con / Implicación |
|----|-------------------|---------------------------|
| **SUP-01** | El SIA se integrará en el MVP mediante un adaptador simulado con un conjunto predefinido de estudiantes y egresados, exponiendo un puerto que permita conectar el SIA institucional real en el futuro. | Docente / Equipo de desarrollo |
| **SUP-02** | Las pasarelas de pago (al menos dos adaptadores intercambiables por configuración) y el servicio de mensajería operarán mediante adaptadores simulados o entornos de prueba (registrando notificaciones en consola o archivo), cubriendo pagos aprobados, rechazados, pendientes y reembolsos. | Docente / Gerente de soporte |
| **SUP-03** | Todos los precios de las localidades se expresan únicamente en pesos colombianos (COP), sin conversiones multimoneda ni impuestos adicionales. | Enunciado / Organizador de eventos |
| **SUP-04** | El número de documento identifica de manera única a cada comprador para controlar el tope de 4 boletas por evento y la aplicación del descuento institucional en una sola boleta. | Enunciado / Reglas de negocio |
| **SUP-05** | La validación funcional del sistema se efectuará escenario por escenario en `validacion.md`, apoyada en el reloj controlable y el script de datos de demostración, sin requerir suite de pruebas automatizadas. | Docente / Gerente de calidad y proceso |

### 6.2 Riesgos iniciales

| ID | Riesgo | Impacto | Probabilidad | Mitigación inicial |
|----|--------|---------|--------------|--------------------|
| **RI-01** | Violación de la regla de dependencia al introducir acoplamientos a frameworks, ORM o proveedores dentro del núcleo, especialmente en código asistido por el agente de IA. | Alto | Media | Validar cada `plan.md` frente a la vista de desarrollo y aplicar la lista de verificación de la regla de dependencia en cada Pull Request antes de integrar. |
| **RI-02** | Condiciones de carrera en reservas o confirmaciones tardías concurrentes que comprometan la integridad del cupo disponible en una localidad. | Alto | Media | Implementar control transaccional y bloqueo adecuado en el adaptador de persistencia relacional al consultar y actualizar cupos. |
| **RI-03** | Desalineación entre la documentación de arquitectura (`docs/`), las especificaciones (`specs/`) y el código durante el ritmo acelerado de las iteraciones. | Medio | Media | Actualizar `spec.md` en el mismo commit ante cualquier cambio de comportamiento y auditar la coherencia documental al cierre de cada iteración. |
| **RI-04** | Sobrecarga de alcance en dos iteraciones de una semana con un equipo de 4 integrantes (incluyendo doble asignación del rol de Gerente de soporte). | Alto | Alta | Priorizar los casos de uso con la matriz de importancia y dificultad, dividir el trabajo en *sub-issues* de máximo 4 horas y controlar la capacidad real en GitHub Projects. |
| **RI-05** | Cambio de estilo arquitectónico al pasar el ADR de estado propuesto (Semana 0) a aceptado (Iteración 1), generando retrabajo estructural. | Medio | Baja | Mantener el núcleo estrictamente desacoplado detrás de puertos desde el inicio, limitando cualquier ajuste al empaquetado de adaptadores y a la vista de desarrollo *(mitigado el 01/12/2026 al aceptar `ADR-001`–`ADR-007` sin retrabajo estructural)*. |