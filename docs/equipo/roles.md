# Roles del equipo
Modelo de referencia: TSPi  
Proyecto: Sistema de boletería para los eventos culturales de la universidad

> **Nota sobre el tamaño del equipo:** Todos los integrantes desarrollan código y documentación. Al ser un equipo de 4 personas, la doble asignación del rol de **Gerente de soporte** se documenta explícitamente por iteración: **Víctor Manuel Valencia Álvarez** asume **Gerente de desarrollo** y **Gerente de soporte** durante la Semana 0 y la Iteración 1, y **Marita Costilla** asume **Gerente de planeación** y **Gerente de soporte** durante la Iteración 2, cumpliendo la regla del curso para equipos de menos de 5 integrantes.

## 1. Asignación actual (Semana 0 e Iteración 1)

| Rol TSPi | Responsable | Fecha prevista de rotación |
| :--- | :--- | :--- |
| **Líder de equipo** | Juan José Hernández Velásquez | Sábado 5 de diciembre (inicio Iteración 2) |
| **Gerente de desarrollo** | Víctor Manuel Valencia Álvarez | Sábado 5 de diciembre (inicio Iteración 2) |
| **Gerente de planeación** | Marita Costilla | Sábado 5 de diciembre (inicio Iteración 2) |
| **Gerente de calidad y proceso** | Andrei Carro Flores | Sábado 5 de diciembre (inicio Iteración 2) |
| **Gerente de soporte** *(doble asignación)* | Víctor Manuel Valencia Álvarez | Sábado 5 de diciembre (inicio Iteración 2) |

## 2. Plan de rotación confirmado (Iteración 2)

Al cierre de la Iteración 1 (viernes 4 de diciembre), se aplicará la rotación para la Iteración 2 (sábado 5 al viernes 11 de diciembre) con el fin de equilibrar la carga y rotar la doble asignación:

| Rol TSPi | Iteración 1 | Iteración 2 |
| :--- | :--- | :--- |
| **Líder de equipo** | Juan José Hernández Velásquez | Andrei Carro Flores |
| **Gerente de desarrollo** | Víctor Manuel Valencia Álvarez | Juan José Hernández Velásquez |
| **Gerente de planeación** | Marita Costilla | Marita Costilla |
| **Gerente de calidad y proceso** | Andrei Carro Flores | Víctor Manuel Valencia Álvarez |
| **Gerente de soporte** *(doble asignación)* | Víctor Manuel Valencia Álvarez | Marita Costilla |

## 3. Responsabilidades, evidencias y primera tarea (Iteración 1)

### Líder de equipo — Juan José Hernández Velásquez
- **Responsabilidades:** Coordinar al equipo, convocar y moderar las ceremonias (planeación y revisión), y actuar como interlocutor ante el docente.
- **Evidencia en el repositorio:** Actas de planeación y revisión en `docs/ceremonias/iteracion-01/` y `iteracion-02/`, y gestión de `docs/equipo/normas.md` y `roles.md`.
- **Primera tarea:** Documentar los acuerdos iniciales en `normas.md` y `roles.md`, habilitar el canal de seguimiento diario asíncrono y convocar la planeación de la Iteración 1.

### Gerente de desarrollo — Víctor Manuel Valencia Álvarez
- **Responsabilidades:** Custodiar la coherencia de la arquitectura del sistema (`vision.md`, `drivers.md`, ADR, vistas y `arquitectura.md`) y revisar técnicamente cada `plan.md` frente a la arquitectura antes de pasar a tareas.
- **Evidencia en el repositorio:** Documentación de arquitectura en `docs/` y aprobaciones de los `plan.md` en cada caso de uso.
- **Primera tarea:** Consolidar el borrador final de `docs/vision.md`, liderar la definición de `docs/drivers.md` y proponer los ADR iniciales (incluyendo el de estilo arquitectónico en estado *propuesto*).

### Gerente de planeación — Marita Costilla
- **Responsabilidades:** Administrar el tablero en GitHub Projects, controlar la capacidad del equipo, gestionar la priorización del backlog y comparar lo planeado frente a lo real en cada revisión.
- **Evidencia en el repositorio:** Tablero de GitHub Projects actualizado (issues, sub-issues de máximo 4 horas, estimaciones e iteraciones) y métricas de cumplimiento en las actas de revisión.
- **Primera tarea:** Configurar el proyecto en GitHub Projects (vistas de Tabla y Tablero, campos de prioridad/estimación/iteración y etiquetas) y cargar el backlog completo con los CU desde `drivers.md`.

### Gerente de calidad y proceso — Andrei Carro Flores
- **Responsabilidades:** Mantener la lista de verificación de revisión de código, vigilar el cumplimiento de la regla de dependencia en cada Pull Request (el núcleo no importa adaptadores), revisar los `validacion.md` y moderar las retrospectivas.
- **Evidencia en el repositorio:** Plantilla/checklist de Pull Request, revisiones de PR verificando la regla de dependencia, revisión de `validacion.md`, actas de retrospectiva e issues con etiqueta `mejora`.
- **Primera tarea:** Crear la lista de verificación de Pull Request (`.github/pull_request_template.md`) incluyendo la regla de dependencia y los estándares de Clean Code/SOLID.

### Gerente de soporte — Víctor Manuel Valencia Álvarez *(doble asignación)*
- **Responsabilidades:** Administrar el repositorio, ramas, etiquetas (`v0.1`, `v1.0`) y permisos; mantener actualizado el `README.md`, la configuración de adaptadores intercambiables y el script de datos de demostración.
- **Evidencia en el repositorio:** Estructura del repositorio, protección de ramas, `README.md` ejecutable desde cero, archivos de configuración de adaptadores y script de datos demo.
- **Primera tarea:** Crear el repositorio único en GitHub con acceso para todos los integrantes y el docente, subir el `README.md` inicial y copiar `AGENTS.md` y la carpeta `prompts/` en la raíz.

## 4. Historial de rotaciones

| Fecha | Cambio realizado | Motivo |
| :--- | :--- | :--- |
| 27/11/2026 | Asignación inicial de roles para Semana 0 e Iteración 1 | Inicio del proyecto y distribución de doble asignación de soporte |
| 05/12/2026 *(previsto)* | Rotación de roles para la Iteración 2 según tabla de la sección 2 | Equilibrar carga de trabajo y rotar responsabilidades entre integrantes |