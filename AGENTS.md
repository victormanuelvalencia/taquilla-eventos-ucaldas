# AGENTS.md: Sistema de boletería para eventos culturales universitarios (Taquilla Eventos UCaldas)

Reglas permanentes del proyecto. Se cargan manualmente al inicio de cada sesión con el agente junto con la documentación en `docs/`. Es corto: enlaza a `docs/` en lugar de duplicar su contenido.

## Fuentes de verdad

- `docs/arquitectura.md`: documento completo de arquitectura, síntesis de drivers, vistas 4+1, ADRs y deuda técnica aceptada (sección 9).
- `docs/vision.md`: problema, objetivos de negocio, alcance (qué sí y qué no incluye), stakeholders, restricciones y supuestos/riesgos.
- `docs/drivers.md`: catálogo completo de casos de uso (con columna "Se especifica en"), casos de uso primarios justificados, escenarios de atributos de calidad (EAC), restricciones (RT/RN), preocupaciones arquitectónicas y matriz de priorización (importancia y dificultad).
- `docs/vistas/`: vistas arquitectónicas 4+1, incluyendo la vista lógica, la vista de desarrollo (núcleo, puertos y adaptadores) y los diagramas de secuencia de los casos de uso primarios.
- `docs/adr/`: decisiones arquitectónicas registradas (estilo arquitectónico, tecnologías de backend, frontend y base de datos relacional, persistencia e integración con pasarelas). Los ADR no se editan para contradecirlos: si una decisión cambia, se registra un ADR nuevo.
- `docs/equipo/normas.md` y `docs/equipo/roles.md`: normas de trabajo, flujo de Git/PRs y roles TSPi del equipo.
- `specs/`: una carpeta por cada caso de uso construido (`specs/NNN-nombre/`), conteniendo sus cuatro artefactos SDD (`spec.md`, `plan.md`, `tasks.md` y `validacion.md`).
- Si el código contradice una especificación o un ADR, ganan la especificación y el ADR. Si la especificación parece incorrecta o ambigua, detenerse y consultar antes de proceder.

## Arquitectura

- **Estilo arquitectónico (Hexagonal o Clean Architecture según ADR de estilo):** el código se organiza separando estrictamente el **núcleo** (dominio y casos de uso) de los **adaptadores** externos (web, base de datos, pasarelas, mensajería, SIA y reloj). El punto de arranque compone e inyecta los adaptadores.
- **Regla de dependencia estricta:** el núcleo no depende de frameworks, base de datos, web ni proveedores externos. Ningún archivo del núcleo puede importar un adaptador; toda comunicación con el exterior ocurre exclusivamente mediante **puertos** definidos dentro del núcleo.
- **Adaptadores intercambiables por configuración:** cambiar o integrar una pasarela de pago o un servicio de mensajería debe lograrse agregando adaptadores y editando únicamente archivos de configuración o variables de entorno, con **0 modificaciones en el núcleo** en el historial de Git.
- **Persistencia en base de datos relacional:** elegida y justificada en su ADR, accedida mediante puertos de repositorio y usando transacciones/bloqueos en el adaptador de persistencia para garantizar cero sobreventa.
- **El tiempo es un puerto:** se modela mediante una interfaz en el núcleo con dos adaptadores: un reloj del sistema y un reloj controlable (para demostrar vencimientos de 10 minutos y cierre de ventas sin esperar en tiempo real).
- **Dos módulos web sobre el mismo núcleo:** la interfaz web de administración (organizador) y la interfaz web de usuario (comprador) deben ser funcionales de principio a fin y conectarse a los mismos casos de uso del núcleo (una API sola no basta).
- **Sistemas externos simulados:** el SIA, las pasarelas de pago (al menos dos implementaciones intercambiables) y el servicio de mensajería pueden operar mediante adaptadores simulados cuyos datos se definan en archivo/adaptador y cuyas notificaciones se registren en consola o archivo.
- **Invariantes del dominio (núcleo):** borrador y publicación de eventos; localidades inmutables tras publicar; cero sobreventa; comprador sin contraseña (documento, correo, celular); límite de 4 boletas por comprador y evento (reservas vigentes + pagadas); reserva de 1 a 4 boletas de 1 evento y 1 localidad vigente 10 minutos (corre aunque el pago esté pendiente); pagos `aprobado`, `rechazado` (permite reintentar) y `pendiente` (bloquea reintento para evitar doble cobro); confirmación tardía (confirma si hay cupo y no ha iniciado; si no, reembolso automático y notificación); boletas con código único, aleatorio, no consecutivo e imagen QR; descuentos SIA (50% estudiante, 30% egresado, 50% si es ambos) en máximo 1 boleta por evento; cancelación de evento con anulación de reservas, reembolso automático y notificación; cierre de reservas y pagos desde la hora de inicio.

## Convenciones de código

- Respetar el stack tecnológico (backend, frontend y base de datos relacional) justificado en `docs/adr/`.
- Aplicar principios de **Clean Code** y **SOLID**; mantener responsabilidades claras y nombres expresivos.
- Vocabulario de clases, interfaces y métodos alineado con el dominio del negocio (`Evento`, `Localidad`, `Comprador`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`, `Organizador`, `Reloj`, `PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`).
- Mantener actualizado el script de datos de demostración (al menos un organizador, eventos con localidades, compradores de prueba y SIA simulado con estudiantes y egresados) y un `README.md` ejecutable desde cero.
- Sin suite de pruebas automatizadas: la validación funcional se realiza escenario por escenario en `validacion.md`, apoyada en el reloj controlable y los datos de demostración.

## Forma de trabajar

- **Una sesión y una tarea a la vez:** en la fase de implementación, ejecutar estrictamente una tarea de `tasks.md` (sub-issue de máximo 4 horas) por sesión.
- **Alineación obligatoria con la arquitectura:** cada `plan.md` debe citar explícitamente los ADR que aplica y los puertos y adaptadores de la vista de desarrollo que toca. No inventar componentes ni agregar dependencias o librerías que no estén justificadas en los ADR.
- **Sin suposiciones ni reglas inventadas:** no inventar reglas de negocio ni requisitos no documentados. Cualquier duda o ambigüedad se marca en `spec.md` con `# [NECESITA ACLARACIÓN: <pregunta>]` o se consulta al usuario antes de implementar.
- **Sincronización de especificaciones:** si durante la implementación cambia algún comportamiento, actualizar `spec.md` en el mismo commit.
- **Revisión humana obligatoria:** al terminar cada tarea, marcarla como completada (`[X]`), listar los archivos creados o modificados, verificar que no se rompió la regla de dependencia y detenerse para que un integrante del equipo revise antes de integrar.
- **Sugerencia obligatoria de commit (Conventional Commits):** cada vez que se vaya a hacer un commit (al finalizar una tarea o entrega), sugerir siempre el mensaje de commit siguiendo la estructura `<tipo>(<ambito>): [<ID-tarea>] <descripcion corta en imperativo>`, usando los prefijos estándar:
  - `feat`: nueva funcionalidad o caso de uso.
  - `fix`: corrección de errores o fallos en reglas de negocio.
  - `docs`: cambios en `docs/`, `specs/`, `README.md` o actas.
  - `refactor`: reestructuración de código sin cambiar comportamiento.
  - `chore`: configuración, scripts de datos de demostración, dependencias o infraestructura.
  - `style`: formato o estilo sin cambios de lógica.
  - Ejemplo: `feat(reserva): [CU-04-T01] validar limite de 4 boletas por comprador`
  - Recordar siempre incluir `Closes #<numero-del-issue>` en la descripción del Pull Request correspondiente.