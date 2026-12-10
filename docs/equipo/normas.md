# Normas del equipo
Acordadas el 27/11/2026 · Última revisión aprobada en retrospectiva: 05/12/2026  
Proyecto: Sistema de boletería para los eventos culturales de la universidad (`taquilla-eventos-ucaldas`)

## 1. Comunicación y trazabilidad
* **Canal oficial de coordinación rápida:** Grupo de WhatsApp del equipo (avisos de disponibilidad, bloqueos inmediatos y notificación de Pull Requests listos para revisión).
* **Canal técnico oficial:** Comentarios directamente en el *issue* o **Pull Request** correspondiente en GitHub.
* **Regla de registro obligatorio:** Toda decisión técnica, de alcance o de proceso conversada por WhatsApp o videollamada que afecte el proyecto **se registra obligatoriamente en un *issue*, ADR o acta en `docs/`**; ninguna decisión del proyecto queda únicamente en mensajes de chat.
* **Tiempo máximo de respuesta:** Máximo **4 horas** dentro de la jornada habitual de trabajo (8:00 a. m. a 8:00 p. m.).

## 2. Ceremonias y reuniones
Las reuniones sincrónicas se realizan mediante **Google Meet**, garantizando asistencia y tiempo equitativo de intervención por integrante (aprox. 5 a 7 minutos por persona en seguimiento), combinadas con evidencia escrita verificable en el repositorio:

| Ceremonia | Frecuencia y horario | Duración (*timebox*) | Quién lidera (TSPi) | Registro verificable |
| :--- | :--- | :--- | :--- | :--- |
| **Planeación de iteración** | Inicio de iteración (sábado, p. ej. 7:30 p. m.) | **60 a 90 minutos** | **Gerente de planeación** | Milestone abierto, tablero GitHub Projects `#4` y acta `docs/ceremonias/iteracion-0X/planeacion.md` |
| **Seguimiento diario (*Daily*)** | Lunes a sábado (franja 7:30 p. m. – 9:00 p. m.) | **Máx. 15 minutos** | **Líder de equipo** | **Escrito en GitHub Discussions (categoría `Daily`)** respondiendo las 3 preguntas (*¿Qué se hizo? ¿Qué se hará? ¿Qué impide avanzar?*) + tablero actualizado antes de iniciar |
| **Refinamiento (*Grooming*)** | Durante la iteración según necesidad | **30 a 45 minutos** | **Gerente de desarrollo** | Artefactos `spec.md`, `plan.md`, `tasks.md` e *issues*/*sub-issues* estimados (`<= 4.00 h`) |
| **Revisión (*Demo*)** | Cierre de iteración (viernes) | **45 minutos** *(bloque de 90 min con Retrospectiva)* | **Líder de equipo** | Demostración funcional, Milestone cerrado, Release (`v0.1`, `v1.0`) y acta `docs/ceremonias/iteracion-0X/revision.md` |
| **Retrospectiva** | Inmediatamente después de la Revisión | **45 minutos** *(bloque de 90 min con Revisión)* | **Gerente de calidad y proceso** | Acta `docs/ceremonias/iteracion-0X/retrospectiva.md` e issues con etiqueta `mejora` |

* **Claridad documental:** En `docs/ceremonias/iteracion-0X/` se registran exclusivamente las **3 actas formales de la iteración** (`planeacion.md`, `revision.md` y `retrospectiva.md`); los seguimientos diarios viven en **GitHub Discussions (`Daily`)**.
* Todo impedimento detectado en el *Daily* se convierte de inmediato en una acción concreta, reasignación de apoyo o escalamiento.

## 3. Dedicación, paralelismo y gestión del tiempo
* **Capacidad estimada:** Se proyectan **36.00 horas por iteración** para el equipo, distribuidas en **30.00 horas efectivas** (comprometibles en *sub-issues* de máximo `4.00 h`) y **6.00 horas de reserva** destinadas exclusivamente a imprevistos.
* **Ejecución en paralelo por *sub-issues*:** Los casos de uso no se asignan como bloques monolíticos a una sola persona; sus *sub-issues* se reparten entre varios integrantes respetando el orden de dependencias para avanzar en paralelo.
* **Ritmo diario y flexibilidad:** Se estima una dedicación promedio de **2 horas diarias** por integrante. Cuando un integrante informe con antelación una restricción puntual de horario en un día específico (p. ej. compromisos académicos o laborales), adelantará o repondrá su bloque de horas en el fin de semana o en los días contiguos acordados en la planeación sin afectar la ruta crítica del equipo.

## 4. Toma de decisiones
1. Las decisiones técnicas y de proceso se buscan inicialmente por **consenso** (límite de deliberación: **10 minutos**).
2. Si no hay consenso en 10 minutos, se somete a votación por mayoría.
3. **Mecanismo de desempate (equipo de 4 integrantes):** En caso de empate (2 a 2), decide el integrante cuyo **rol TSPi es responsable directo del tema**, priorizando el objetivo de la iteración frente al tiempo y recursos disponibles:
   * Arquitectura, diseño o especificaciones SDD: **Gerente de desarrollo** (registrado en ADR o `spec.md`).
   * Alcance, prioridades o balanceo del backlog: **Gerente de planeación**.
   * Estándares, pruebas/validaciones o proceso: **Gerente de calidad y proceso**.
   * Repositorio, entorno, configuración o despliegue: **Gerente de soporte**.
4. Toda decisión relevante queda documentada en el acta correspondiente, *issue* o ADR.

## 5. Cumplimiento y manejo de imprevistos
* **Aviso de ausencia o cambio de jornada:** Avisar en el grupo oficial con al menos **2 horas de anticipación** para el *Daily* e indicar cuándo se repondrá el avance.
* **Aviso de riesgo en *sub-issues* o bloqueos:** Comunicar cualquier riesgo de retraso con al menos **24 horas de anticipación** para redistribuir subtareas con la Gerente de planeación o activar las `6.00 h` de reserva.
* **Manejo de incumplimientos:** Dos incumplimientos sin aviso dentro de la misma iteración se abordan con el Líder de equipo y se tratan formalmente como causa de proceso en la retrospectiva; si persiste, se informa al docente.

## 6. Respeto, retroalimentación y desacuerdos
* **Retroalimentación objetiva:** Las revisiones de código y comentarios se enfocan siempre en el producto y la arquitectura (nunca en las personas), señalando propuestas concretas de mejora.
* **Cultura sin culpables:** En las retrospectivas se analizan causas del proceso y acciones verificables, no culpables individuales.

## 7. Entregas internas y flujo de Pull Requests
* **Ramas y commits atómicos:** Nunca se hacen commits directos sobre `main`. Cada *sub-issue* (`<= 4.00 h`) o entregable documental se trabaja en una rama corta desde `main` con commits atómicos en formato *Conventional Commits* y Pull Request que incluya `Closes #<id>` y la lista de verificación de `.github/pull_request_template.md`.
* **Lista de verificación obligatoria en revisión de código (PRs):** Todo revisor debe comprobar explícitamente antes de aprobar un Pull Request los criterios definidos en [`.github/pull_request_template.md`](../../.github/pull_request_template.md):
  1. **Trazabilidad y alcance atómico:** una única tarea (`<= 4.00 h`), `Closes #<id>`, *Conventional Commits* y `0` archivos modificados fuera de alcance o dependencias no justificadas en `docs/adr/`.
  2. **Regla de dependencia hexagonal (`ADR-001`):** `0` importaciones en `src/backend/src/core/` hacia `src.adapters`, `src.config`, frameworks web (`fastapi`, `pydantic`, `uvicorn`), BD (`psycopg`) o librerías externas (`qrcode`).
  3. **Tiempo desacoplado (`ADR-003`):** `0` llamadas directas al reloj físico (`datetime.now()`, `datetime.utcnow()`, `time.time()`) en `core/` ni `NOW()`/`CURRENT_TIMESTAMP` en SQL de negocio; toda lectura temporal pasa por el puerto `Reloj`.
  4. **Modificabilidad por configuración (`EAC-02`, `ADR-004`):** el cambio o integración de pasarelas de pago, mensajería o SIA ocurre exclusivamente en adaptadores y configuración (`.env` / `bootstrap.py`), con `0` cambios en `core/`.
  5. **Verificación estática y compilación:** `lint-imports` (`3 kept, 0 broken`), `ruff check src ../scripts` (regla `TID251` limpia), `mypy src ../scripts` (`strict = true`), y en frontend `npm run typecheck` (`vue-tsc --noEmit`) + `npm run build` limpios.
  6. **Sincronización SDD y documental:** actualización en el mismo PR de `spec.md` (si varió algún comportamiento), casilla `[X]` en `tasks.md`, `validacion.md` al cerrar el caso de uso, y `.env.example` / `README.md` si aplica.
* **Plazo máximo de revisión de Pull Requests:** Todo Pull Request abierto debe ser revisado por otro integrante en un plazo **máximo de 1 día hábil (24 horas)**. Ningún PR se fusiona sin revisión por pares.
* **Cierre interno de iteración:** Los *sub-issues* y Pull Requests funcionales deben quedar integrados con **1 a 2 días de margen** antes del cierre oficial para ejecutar `validacion.md` de extremo a extremo y preparar el Release.

## 8. Compromisos mínimos del equipo
* **Profesionalismo y rol activo:** Cada integrante ejerce con autonomía tanto sus tareas de desarrollo como las responsabilidades propias de su rol TSPi vigente en la iteración.
* **Soporte mutuo:** Todo el equipo respalda el cierre de los casos de uso comprometidos en la iteración por encima del trabajo individual aislado.

## Firmas de acuerdo
Todos los integrantes declaran conocer y aceptar las normas vigentes del proyecto:

| Integrante | Rol TSPi (Iteración 2) | Firma / Aceptación | Fecha actualización |
| :--- | :--- | :--- | :--- |
| **Andrei Carro Flores (`@Kippie01PW`)** | Líder de equipo | _Aceptado_ | 05/12/2026 |
| **Juan José Hernández Velásquez (`@JuaanJoH`)** | Gerente de desarrollo | _Aceptado_ | 05/12/2026 |
| **Marita Costilla (`@MaritaCostilla`)** | Gerente de planeación y Gerente de soporte | _Aceptado_ | 05/12/2026 |
| **Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)** | Gerente de calidad y proceso | _Aceptado_ | 05/12/2026 |
