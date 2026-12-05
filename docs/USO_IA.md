# Declaración de uso de Inteligencia Artificial (`USO_IA.md`)

> **Referencia normativa:** [`AGENTS.md`](../AGENTS.md), [`docs/vision.md`](vision.md) (`RN-02`), [`docs/equipo/normas.md`](equipo/normas.md) y [`docs/equipo/roles.md`](equipo/roles.md)  
> **Última actualización:** 04/12/2026 (cierre documental y de vistas 4+1 en Iteración 1)

---

## 1. Propósito y principio de responsabilidad

Este documento registra de forma transparente el uso de herramientas de Inteligencia Artificial (IA) durante el desarrollo de **Taquilla Eventos UCaldas** bajo el enfoque **SDD (*Spec-Driven Development*)** y roles **TSPi** (`RN-02`).

La IA se utiliza exclusivamente como **asistente técnico de redacción, modelado y codificación acotada por especificaciones**. El equipo humano (`@Kippie01PW`, `@JuaanJoH`, `@MaritaCostilla` y `@victormanuelvalencia`) conserva la **autoría intelectual, el criterio arquitectónico y la responsabilidad total** sobre cada artefacto integrado en `main`.

---

## 2. Herramienta de IA empleada por etapa

El equipo utilizó **Antigravity** como modelo y asistente agéntico de IA para ingeniería de software, siempre operando bajo sesiones acotadas y cargando manualmente [`AGENTS.md`](../AGENTS.md) y la documentación vigente en `docs/` al inicio de cada sesión.

| Etapa | Periodo | Uso realizado de la IA | Artefactos asistidos en el repositorio | Control humano aplicado |
| :--- | :--- | :--- | :--- | :--- |
| **Semana 0 — Planeación y arquitectura inicial** | 20/11/2026 – 27/11/2026 | Apoyo en redacción estructurada, extracción de *drivers* desde el enunciado, comparación de alternativas técnicas para ADRs y generación inicial de artefactos SDD (`spec.md`, `plan.md`, `tasks.md`). | [`docs/vision.md`](vision.md), [`docs/drivers.md`](drivers.md), [`docs/adr/ADR-001`](adr/ADR-001-estilo-arquitectonico.md) a [`ADR-007`](adr/ADR-007-stack-tecnologico.md), [`docs/arquitectura.md`](arquitectura.md), [`docs/equipo/normas.md`](equipo/normas.md), [`docs/equipo/roles.md`](equipo/roles.md) y carpetas `specs/001`–`006`. | Decisión final del estilo hexagonal (`ADR-001`), stack (`ADR-007`), priorización en GitHub Projects `#4`, resolución y borrado de todas las marcas `# [NECESITA ACLARACIÓN]` antes de aprobar cada `spec.md`. |
| **Iteración 1 — Implementación y validación SDD** | 28/11/2026 – 04/12/2026 | Implementación guiada por una única tarea de `tasks.md` por sesión (*sub-issues* ≤ 4 h), construcción de migraciones SQL, script de datos demo, módulos web Vue 3 y borrador de tablas de evidencia para `validacion.md`. | `src/backend/src/` (`core/`, `adapters/`, `config/bootstrap.py`), `src/backend/db/migrations/001`–`003`, `src/frontend/src/`, `src/scripts/datos_demo.py`, `specs/001`–`003/validacion.md`, `CU-04` (`T01`–`T03`) y [`docs/ceremonias/iteracion-01/planeacion.md`](ceremonias/iteracion-01/planeacion.md). | Ejecución local real del entorno Docker + FastAPI + Vue 3, ejecución obligatoria de `lint-imports`, `ruff`, `mypy`, `vue-tsc` y `npm run build`, pruebas manuales escenario por escenario y revisión de PR por un integrante distinto del autor. |
| **Cierre de vistas 4+1 y trazabilidad (`RP-01`–`RP-15`)** | 03/12/2026 – 04/12/2026 | Elaboración y homologación de las vistas textuales y diagramas PlantUML C4/4+1, diagramas de secuencia `+1` (`ESC-01` a `ESC-06`), matriz de cobertura, trazabilidad en ADRs y cierre documental. | [`docs/contexto.md`](contexto.md), [`docs/vistas/01-logica.md`](vistas/01-logica.md)–[`04-fisica.md`](vistas/04-fisica.md), [`docs/diagramas/`](diagramas/), [`docs/diagramas/secuencias/`](diagramas/secuencias/), [`docs/drivers.md`](drivers.md), [`docs/arquitectura.md`](arquitectura.md), `docs/adr/ADR-001`–`007`, [`docs/USO_IA.md`](USO_IA.md) y [`README.md`](../README.md). | Verificación contra código real (`bootstrap.py`, `docker-compose.yml`, `.env.example`, migraciones), validación de enlaces y sintaxis PlantUML, y ajustes humanos en revisión de PR (p. ej. *timeout* SIA en `cu04`, bloque `alt` en `cu08`, idempotencia en `cu07`). |
| **Iteración 2 — Cierre funcional y entrega `v1.0`** *(planificada)* | 05/12/2026 – 11/12/2026 | Apoyo bajo el mismo flujo SDD para el cierre de `CU-04`, especificación/implementación de `CU-05` a `CU-10` y actualización de evidencias de validación. | `specs/004`–`010`, adaptadores de pago/mensajería/QR/cancelación, `validacion.md` y actualización final de `USO_IA.md`. | Mismos controles obligatorios de verificación estática, validación manual reproducible y revisión humana por pares antes de cada *merge*. |

---

## 3. Flujo de trabajo SDD con IA (`prompts/0` a `prompts/5`)

Toda interacción con **Antigravity** sigue estrictamente las plantillas versionadas en [`prompts/`](../prompts/) y la regla de **una sesión nueva por fase o por tarea** para evitar pérdida de contexto:

| Plantilla | Fase SDD | Entradas obligatorias | Artefacto producido | Regla de control y parada |
| :--- | :--- | :--- | :--- | :--- |
| [`prompts/0-arranque.md`](../prompts/0-arranque.md) | **0. Arranque de sesión** | `AGENTS.md` y `docs/arquitectura.md` (o `vision.md`, `drivers.md`, `adr/`, `vistas/`). | Resumen en 3 líneas de las reglas que el agente respetará. | Garantiza carga explícita de invariantes del dominio y fronteras hexagonales antes de actuar. |
| [`prompts/1-especificar.md`](../prompts/1-especificar.md) | **1. Especificar** | `AGENTS.md`, `docs/drivers.md` (CU, flujos alternos y EAC) y descripción del autor. | `specs/<NNN-nombre>/spec.md` en formato Gherkin comprobable (`sí`/`no`). | Prohibido escribir código o inventar requisitos; dudas marcadas con `# [NECESITA ACLARACIÓN: ...]` y resueltas por humanos antes de continuar. |
| [`prompts/2-planear.md`](../prompts/2-planear.md) | **2. Planear** | `spec.md` aprobado, `docs/adr/` y vistas de `docs/`. | `specs/<NNN-nombre>/plan.md` citando ADRs, puertos y adaptadores afectados. | No rediseña la arquitectura ni introduce librerías sin ADR; si falta una decisión, se detiene y la registra. |
| [`prompts/3-descomponer.md`](../prompts/3-descomponer.md) | **3. Descomponer** | `spec.md` y `plan.md` aprobados. | `specs/<NNN-nombre>/tasks.md` (`4` a `8`/`9` tareas ≤ 4 h ordenadas de adentro hacia afuera). | Sin código fuente; cada escenario de `spec.md` debe quedar cubierto y la última tarea siempre produce `validacion.md`. |
| [`prompts/4-implementar.md`](../prompts/4-implementar.md) | **4. Implementar** | `spec.md`, `plan.md`, `tasks.md` y un único ID `<CU-xx>-T<yy>`. | Código y/o migración de esa única tarea, casilla `[X]` y commit sugerido. | Toca solo los archivos listados en la tarea; si cambia un comportamiento actualiza `spec.md` en el mismo commit; se detiene para revisión humana. |
| [`prompts/5-validar.md`](../prompts/5-validar.md) | **5. Validar** | Código implementado, `src/scripts/datos_demo.py` y `RelojControlable`. | `specs/<NNN-nombre>/validacion.md` (validación funcional escenario por escenario + arquitectónica). | Solo reporta evidencia verificable; no aplica correcciones silenciosas; cualquier escenario sin evidencia queda como *No cumple*. |

---

## 4. Verificación automática de la regla de dependencia y calidad estática

Para mitigar el riesgo **`RI-01`** (*violación accidental de la regla de dependencia hexagonal en código asistido por IA*), todo cambio en backend y frontend se somete a controles automáticos configurados en [`src/backend/pyproject.toml`](../src/backend/pyproject.toml) y [`src/frontend/package.json`](../src/frontend/package.json) antes de abrir o aprobar cada Pull Request:

1. **Contratos de frontera hexagonal (`lint-imports` — `import-linter`):**
   - **Contrato 1:** `src.core` tiene prohibido importar `src.adapters`, `src.config`, `fastapi`, `uvicorn`, `pydantic`, `starlette`, `psycopg`, `qrcode`, `dotenv` y `anyio`.
   - **Contrato 2:** `src.core.domain` tiene prohibido importar `src.core.ports` y `src.core.application`.
   - **Contrato 3:** `src.core.ports` tiene prohibido importar `src.core.application`.
2. **Aislamiento temporal y estilo (`ruff check src ../scripts`):**
   - Reglas activas `E`, `F`, `I`, `UP`, `B` y **`TID251`**, que prohíbe explícitamente `datetime.datetime.now`, `datetime.datetime.utcnow`, `time.time` y `time.monotonic` dentro de `src/backend/src/core/**/*.py`, forzando el uso del puerto `Reloj.ahora()` (`ADR-003`).
3. **Tipado estático estricto (`mypy src ../scripts`):**
   - Configurado con `strict = true` sobre Python 3.12 (`disallow_any_generics`, `warn_return_any`, `warn_unreachable`), garantizando que cada adaptador satisfaga estructuralmente los `typing.Protocol` definidos en `core/ports/`.
4. **Verificación de frontend (`src/frontend/`):**
   - `npm run typecheck` (`vue-tsc --noEmit`) y `npm run build` (compilación Vite) asegurando consistencia de tipos entre los clientes API (`src/frontend/src/api/`) y los módulos web de Organizador y Comprador.
5. **Verificación de `0` cambios en el núcleo ante intercambio de proveedores (`EAC-02`, `RT-02`):**
   - Inspección explícita en `git diff` y `git log` para confirmar que agregar o intercambiar adaptadores externos (`PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`) o editar documentación no altera `src/backend/src/core/`.

---

## 5. Revisión humana obligatoria y trazabilidad en Git

Ninguna salida generada o asistida por IA se integra directamente en `main`. El protocolo aplicado por el equipo exige:

- **Rama independiente por issue o *sub-issue*:** toda entrega parte de `main` actualizada, usando mensajes en formato *Conventional Commits* (`<tipo>(<ambito>): [<ID>] <descripción>`) y enlace `Closes #<issue>` en el Pull Request (`AGENTS.md`).
- **Detención explícita para revisión:** el agente entrega la lista de archivos creados/modificados, la verificación contra criterios de aceptación y la confirmación de integridad de `src/backend/src/core/`, pero **no ejecuta `push` ni `merge` autónomos** sin aprobación humana.
- **Revisión por pares (integrante distinto del autor):** antes de hacer *merge*, otro miembro del equipo —bajo la vigilancia del Gerente de calidad y proceso (`@Kippie01PW` en Iteración 1; `@victormanuelvalencia` en Iteración 2) y el Gerente de desarrollo (`@victormanuelvalencia` en Iteración 1; `@JuaanJoH` en Iteración 2)— verifica el diff, los resultados de `lint-imports`/`ruff`/`mypy`/`vue-tsc`, la coherencia con `spec.md` y `ADR-001`–`ADR-007`, y la aplicación de Clean Code y SOLID.
- **Ejemplos verificables de intervención humana sobre borradores asistidos:** durante el cierre de vistas se realizaron ajustes explícitos tras revisión humana en `main`, como documentar el *timeout* estricto en la consulta SIA (`9742c3a` en `cu04-crear-reserva.puml`), reforzar idempotencia y concurrencia en confirmación tardía (`0b7d4f7` en `cu07-confirmacion-tardia.puml`) y ajustar el bloque `alt` de envío de boletas (`914e19a` en `cu08-emitir-entregar-boletas.puml`).

---

## 6. Límites éticos y de alcance del uso de IA

- **No delegación de decisiones arquitectónicas:** los 7 ADRs (`ADR-001` a `ADR-007`) y sus *trade-offs* fueron discutidos, evaluados y aceptados por el equipo humano el 01/12/2026.
- **Sin invención de requisitos ni datos de validación falsos:** toda evidencia registrada en `validacion.md` corresponde a ejecuciones reales verificadas localmente con Docker Compose, `src/scripts/datos_demo.py` y `RelojControlable`.
- **Actualización continua:** este documento se mantendrá actualizado al cierre de la **Iteración 2** (`05/12/2026 – 11/12/2026`) conforme se completen `CU-04` a `CU-10` y el tag final `v1.0`.
