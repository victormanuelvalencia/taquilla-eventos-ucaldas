# Roles del equipo
Modelo de referencia: TSPi  
Proyecto: Sistema de boletería para los eventos culturales de la universidad

> **Nota sobre el tamaño del equipo y desarrollo en paralelo:** Todos los integrantes desarrollan código, especificaciones y validaciones. Al ser un equipo de 4 personas, la doble asignación del rol de **Gerente de soporte** se documenta explícitamente por iteración: **Víctor Manuel Valencia Álvarez** asumió **Gerente de desarrollo** y **Gerente de soporte** durante la Semana 0 y la Iteración 1, y **Marita Costilla** asume **Gerente de planeación** y **Gerente de soporte** durante la Iteración 2, cumpliendo la regla del curso para equipos de menos de 5 integrantes. En la Iteración 2, los *sub-issues* (`<= 4.00 h`) de cada caso de uso se reparten entre varios integrantes para avanzar en paralelo sin cuellos de botella individuales.

## 1. Asignación vigente (Iteración 2: 05/12/2026 al 11/12/2026)

| Rol TSPi | Responsable en Iteración 2 | Responsable previo (Semana 0 e Iteración 1) |
| :--- | :--- | :--- |
| **Líder de equipo** | Andrei Carro Flores (`@Kippie01PW`) | Juan José Hernández Velásquez (`@JuaanJoH`) |
| **Gerente de desarrollo** | Juan José Hernández Velásquez (`@JuaanJoH`) | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) |
| **Gerente de planeación** | Marita Costilla (`@MaritaCostilla`) | Marita Costilla (`@MaritaCostilla`) |
| **Gerente de calidad y proceso** | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) | Andrei Carro Flores (`@Kippie01PW`) |
| **Gerente de soporte** *(doble asignación)* | Marita Costilla (`@MaritaCostilla`) | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) |

## 2. Matriz de liderazgo en ceremonias (alineada a TSPi del curso)

Todos los integrantes asisten y participan con tiempo equitativo; cada ceremonia tiene un rol TSPi responsable de liderarla y garantizar su evidencia verificable:

| Ceremonia | Quién lidera (TSPi) | Responsable en Iteración 2 | Evidencia verificable |
| :--- | :--- | :--- | :--- |
| **Planeación de iteración** | **Gerente de planeación** | Marita Costilla (`@MaritaCostilla`) | Milestone abierto, tablero GitHub Projects `#4` y acta `docs/ceremonias/iteracion-02/planeacion.md` |
| **Seguimiento diario (*Daily*)** | **Líder de equipo** | Andrei Carro Flores (`@Kippie01PW`) | Hilo diario escrito en GitHub Discussions (categoría `Daily`) y tarjetas actualizadas antes de la reunión |
| **Refinamiento (*Grooming*)** | **Gerente de desarrollo** | Juan José Hernández Velásquez (`@JuaanJoH`) | Artefactos `spec.md`, `plan.md`, `tasks.md` (`specs/007` a `010`) e *issues*/*sub-issues* estimados (`<= 4.00 h`) |
| **Revisión (*Demo*)** | **Líder de equipo** | Andrei Carro Flores (`@Kippie01PW`) | Demostración funcional, Milestone cerrado, Release `v1.0` y acta `docs/ceremonias/iteracion-02/revision.md` |
| **Retrospectiva** | **Gerente de calidad y proceso** | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) | Acta `docs/ceremonias/iteracion-02/retrospectiva.md`, seguimiento de `#155`–`#158` e issues `mejora` |

## 3. Responsabilidades y evidencias vigentes (Iteración 2)

### Líder de equipo — Andrei Carro Flores (`@Kippie01PW`)
- **Responsabilidades:** Coordinar al equipo, dirigir el seguimiento diario y la revisión de cierre, resolver impedimentos operativos y actuar como interlocutor ante el docente.
- **Evidencia en el repositorio:** Publicaciones diarias en GitHub Discussions (`Daily`, `#157`), coordinación de horarios/disponibilidades y acta `docs/ceremonias/iteracion-02/revision.md`.

### Gerente de desarrollo — Juan José Hernández Velásquez (`@JuaanJoH`)
- **Responsabilidades:** Liderar el refinamiento técnico, custodiar la coherencia entre `vision.md`, `drivers.md`, los 7 ADRs (`Aceptado`), las vistas 4+1 y `arquitectura.md`, alinear cada `spec.md` y `plan.md` (`CU-07` a `CU-10`) antes de implementar y coordinar la integración limpia entre casos de uso (como `CU-06` y `CU-08`).
- **Evidencia en el repositorio:** Revisión técnica de `specs/007` a `010` (`#158`), coherencia de puertos/adaptadores e integración sin romper el núcleo hexagonal.

### Gerente de planeación — Marita Costilla (`@MaritaCostilla`)
- **Responsabilidades:** Liderar la planeación de la iteración, administrar directamente el backlog y las vistas de Tabla/Tablero en GitHub Projects `#4` (con apoyo de `gh` CLI), controlar la capacidad efectiva (`30.00 h` + `6.00 h` de reserva), distribuir los *sub-issues* de cada caso de uso entre varios integrantes en paralelo y comparar avance planeado frente a real.
- **Evidencia en el repositorio:** Tablero GitHub Projects `#4` al día (`#155`), *sub-issues* `<= 4.00 h` balanceados según disponibilidad del equipo y acta `docs/ceremonias/iteracion-02/planeacion.md`.

### Gerente de calidad y proceso — Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)
- **Responsabilidades:** Mantener `.github/pull_request_template.md`, auditar que ningún Pull Request se integre sin revisión por pares ni viole la regla de dependencia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`), verificar cada `validacion.md` y moderar la retrospectiva de cierre.
- **Evidencia en el repositorio:** Plantilla de PR activa (`#156`), revisiones de PR en menos de 1 día hábil, verificación de `validacion.md` (`CU-06` a `CU-10`) y acta `docs/ceremonias/iteracion-02/retrospectiva.md`.

### Gerente de soporte *(doble asignación)* — Marita Costilla (`@MaritaCostilla`)
- **Responsabilidades:** Mantener actualizado `README.md` de forma ejecutable desde cero cada vez que se integren nuevos adaptadores configurables (`PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`, `RELOJ_MODO`, `SIA_PROVEEDOR`), cuidar `.env.example` y `src/scripts/datos_demo.py`, y gestionar las etiquetas/releases (`v0.1` y `v1.0`).
- **Evidencia en el repositorio:** `README.md` sincronizado con el código vigente, configuración reproducible de adaptadores y publicación del Release `v1.0`.

## 4. Áreas técnicas y trabajo en paralelo (Iteración 2)

Además de su rol TSPi, todos los integrantes implementan *sub-issues* transversales repartidos por capas dentro de cada caso de uso (`CU-06` a `CU-10`) para habilitar avance paralelo:

| Integrante | Énfasis técnico en Iteración 2 |
| :--- | :--- |
| **Andrei Carro Flores (`@Kippie01PW`)** | Dominio, puertos y casos de uso del núcleo (`Pago`, `Boleta`, `CodigoQR`, `ConfirmacionTardia`) |
| **Juan José Hernández Velásquez (`@JuaanJoH`)** | Orquestación de aplicación, adaptadores de persistencia transaccional PostgreSQL y endpoints HTTP |
| **Marita Costilla (`@MaritaCostilla`)** | Adaptadores externos/simulados (`PasarelaPago`, `ServicioMensajeria`), componentes Vue 3 y `README.md` |
| **Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)** | Composición (`bootstrap.py`), scripts de concurrencia/reloj demo y auditoría integral de `validacion.md` |

## 5. Historial de rotaciones

| Fecha | Cambio realizado | Motivo |
| :--- | :--- | :--- |
| 27/11/2026 | Asignación inicial de roles para Semana 0 e Iteración 1 (`@JuaanJoH` Líder, `@victormanuelvalencia` Desarrollo + Soporte, `@MaritaCostilla` Planeación, `@Kippie01PW` Calidad) | Inicio del proyecto y distribución inicial de doble asignación de soporte |
| 05/12/2026 | Rotación ejecutada para la Iteración 2 (`@Kippie01PW` Líder, `@JuaanJoH` Desarrollo, `@MaritaCostilla` Planeación + Soporte, `@victormanuelvalencia` Calidad) y adopción de reparto paralelo de sub-issues por CU | Equilibrar carga de trabajo, rotar la doble asignación de soporte y atender las acciones de mejora `#155`–`#158` de la Retrospectiva 1 |
