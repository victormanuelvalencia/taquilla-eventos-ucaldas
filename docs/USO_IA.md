# Declaración de uso de Inteligencia Artificial (`USO_IA.md`)

> **Referencia normativa:** [`AGENTS.md`](../AGENTS.md), [`docs/vision.md`](vision.md) (`RN-02`), [`docs/equipo/normas.md`](equipo/normas.md) y [`docs/equipo/roles.md`](equipo/roles.md)  
> **Última actualización:** 09/12/2026 (cierre documental hacia entrega `v1.0` — Iteración 2)

---

## 1. Propósito y principio de responsabilidad

Este documento registra de forma transparente el uso de herramientas de Inteligencia Artificial (IA) durante el desarrollo completo de **Taquilla Eventos UCaldas** (`v0.1` y `v1.0`) bajo el enfoque **SDD (*Spec-Driven Development*)** y roles **TSPi** (`RN-02`).

La IA se utiliza exclusivamente como **asistente técnico de redacción, modelado, codificación acotada por especificaciones y verificación preliminar**. El equipo humano (`@Kippie01PW`, `@JuaanJoH`, `@MaritaCostilla` y `@victormanuelvalencia`) conserva la **autoría intelectual, el criterio arquitectónico y la responsabilidad total** sobre cada artefacto integrado en `main`.

---

## 2. Agente de IA empleado por etapa

El equipo utilizó **Antigravity** como asistente agéntico de IA para ingeniería de software (operando con sus modelos de lenguaje configurados en el entorno IDE y flujo guiado por sesiones cortas), cargando explícitamente [`AGENTS.md`](../AGENTS.md) y la documentación vigente en `docs/` al inicio de cada sesión mediante [`prompts/0-arranque.md`](../prompts/0-arranque.md).

| Etapa | Periodo | Uso realizado de la IA | Artefactos asistidos en el repositorio | Control humano aplicado |
| :--- | :--- | :--- | :--- | :--- |
| **Semana 0 — Planeación y arquitectura inicial** | 26/11/2026 – 30/11/2026 | Apoyo en redacción estructurada, extracción de *drivers* desde el enunciado, comparación de alternativas técnicas para ADRs y generación inicial de artefactos SDD (`spec.md`, `plan.md`, `tasks.md`). | [`docs/vision.md`](vision.md), [`docs/drivers.md`](drivers.md), [`docs/adr/ADR-001`](adr/ADR-001-estilo-arquitectonico.md) a [`ADR-007`](adr/ADR-007-stack-tecnologico.md), [`docs/arquitectura.md`](arquitectura.md), [`docs/equipo/normas.md`](equipo/normas.md), [`docs/equipo/roles.md`](equipo/roles.md) y carpetas `specs/001`–`006`. | Decisión final del estilo hexagonal (`ADR-001`, aceptado el 01/12/2026), stack (`ADR-007`), priorización en GitHub Projects `#4`, eliminación de estimaciones inadecuadas en `tasks.md` y resolución humana de todas las marcas `# [NECESITA ACLARACIÓN]`. |
| **Iteración 1 — Incremento `v0.1` (`CU-01`–`CU-05`)** | 28/11/2026 – 05/12/2026 | Implementación guiada por una única tarea de `tasks.md` por sesión (*sub-issues* ≤ `4.00 h`), migraciones SQL `001`–`003`, script `datos_demo.py`, módulos web Vue 3 y borrador de tablas de evidencia en `validacion.md`. | `src/backend/src/` (`core/`, `adapters/`, `config/bootstrap.py`), `src/backend/db/migrations/001`–`003`, `src/frontend/src/`, `src/scripts/datos_demo.py`, `src/scripts/validar_concurrencia_reservas.py`, `specs/001`–`005/validacion.md` y actas en [`docs/ceremonias/iteracion-01/`](ceremonias/iteracion-01/). | Ejecución real de Docker + FastAPI + Vue 3, verificación obligatoria con `lint-imports`, `ruff`, `mypy`, `vue-tsc` y `npm run build`, pruebas manuales escenario por escenario (`106` escenarios) y revisión de PR por pares (`PR #86`–`#153`). |
| **Cierre de vistas 4+1 y trazabilidad (`RP-01`–`RP-15`)** | 03/12/2026 – 04/12/2026 | Elaboración y homologación de vistas textuales y diagramas PlantUML C4/4+1, los 6 diagramas de secuencia `+1` (`ESC-01` a `ESC-06`), matriz de cobertura, trazabilidad en ADRs y cierre documental de `v0.1`. | [`docs/contexto.md`](contexto.md), [`docs/vistas/01-logica.md`](vistas/01-logica.md)–[`04-fisica.md`](vistas/04-fisica.md), [`docs/diagramas/`](diagramas/), [`docs/diagramas/secuencias/`](diagramas/secuencias/), [`docs/drivers.md`](drivers.md), [`docs/arquitectura.md`](arquitectura.md), `docs/adr/ADR-001`–`007`, [`docs/USO_IA.md`](USO_IA.md) y [`README.md`](../README.md). | Contraste directo contra código real (`bootstrap.py`, `docker-compose.yml`, `.env.example`, migraciones), validación de sintaxis PlantUML y ajustes humanos en revisión de PR (p. ej., *timeout* SIA en `cu04`, idempotencia/concurrencia en `cu07`, bloque `alt` en `cu08`). |
| **Iteración 2 — Cierre del MVP hacia `v1.0` (`CU-06`–`CU-10`)** | 05/12/2026 – 09/12/2026 *(entrega 11/12/2026)* | Generación de `spec.md`, `plan.md` y `tasks.md` de `CU-07`–`CU-10`; codificación atómica por *sub-issue* (`#187`–`#216`) en paralelo por capas; migraciones `004`–`005`; adaptadores intercambiables (`PasarelaSimuladaA`/`B`, `MensajeriaConsola`/`Archivo`), QR CSPRNG, `PlanificadorExpiracion`, `ReceptorConfirmacionPago`, scripts de concurrencia y actas de cierre. | `specs/006`–`010` (incluyendo `validacion.md`), `src/backend/db/migrations/004`–`005`, `src/backend/src/` (`core/`, `adapters/out/payments/`, `messaging/`, `qr/`, `adapters/in_/scheduler/`), `src/frontend/src/`, `src/scripts/validar_concurrencia_pagos.py`, `validar_concurrencia_confirmacion_tardia.py`, [`docs/ceremonias/iteracion-02/`](ceremonias/iteracion-02/) y [`docs/USO_IA.md`](USO_IA.md). | Revisión técnica previa de `specs/007`–`010` (`#158`), auditoría con `.github/pull_request_template.md` (`#156`), correcciones manuales de concurrencia/deadlocks/tipado/reloj, ejecución de los `78` escenarios Gherkin de It. 2 (`+ 1` prueba adicional de resiliencia post-*commit* en `CU-06` = `184` escenarios Gherkin / `185` verificaciones acumuladas) y verificación de `0` cambios en `core/` al intercambiar proveedores. |

---

## 3. Flujo de trabajo SDD con IA (`prompts/0` a `prompts/5`)

Toda interacción con **Antigravity** siguió estrictamente las plantillas versionadas en [`prompts/`](../prompts/) y la disciplina de **una sesión nueva por fase o por tarea** para evitar arrastre de contexto o alucinaciones:

| Plantilla | Fase SDD | Entradas obligatorias | Artefacto producido | Regla de control y parada |
| :--- | :--- | :--- | :--- | :--- |
| [`prompts/0-arranque.md`](../prompts/0-arranque.md) | **0. Arranque de sesión** | `AGENTS.md` y `docs/arquitectura.md` (o `vision.md`, `drivers.md`, `adr/`, `vistas/`). | Resumen en 3 líneas de las reglas que el agente respetará. | Garantiza carga explícita de invariantes del dominio y fronteras hexagonales antes de actuar. |
| [`prompts/1-especificar.md`](../prompts/1-especificar.md) | **1. Especificar** | `AGENTS.md`, `docs/drivers.md` (CU, flujos alternos y EAC) y contexto del autor. | `specs/<NNN-nombre>/spec.md` en formato Gherkin comprobable (`sí`/`no`). | Prohibido escribir código o inventar requisitos; dudas marcadas con `# [NECESITA ACLARACIÓN: ...]` y resueltas por humanos antes de aprobar. |
| [`prompts/2-planear.md`](../prompts/2-planear.md) | **2. Planear** | `spec.md` aprobado, `docs/adr/` y vistas de `docs/`. | `specs/<NNN-nombre>/plan.md` citando ADRs, puertos y adaptadores afectados. | No rediseña la arquitectura ni introduce librerías sin ADR; si falta una decisión, se detiene para evaluación humana. |
| [`prompts/3-descomponer.md`](../prompts/3-descomponer.md) | **3. Descomponer** | `spec.md` y `plan.md` aprobados. | `specs/<NNN-nombre>/tasks.md` (`5` a `9` tareas ≤ `4.00 h` ordenadas de adentro hacia afuera). | Sin código fuente; cada escenario de `spec.md` queda cubierto y la última tarea siempre produce `validacion.md`. |
| [`prompts/4-implementar.md`](../prompts/4-implementar.md) | **4. Implementar** | `spec.md`, `plan.md`, `tasks.md` y un único ID `<CU-xx>-T<yy>`. | Código y/o migración de esa única tarea, casilla `[X]` y commit sugerido. | Toca solo los archivos del alcance de la tarea; si cambia un comportamiento actualiza `spec.md` en el mismo commit; se detiene para revisión humana. |
| [`prompts/5-validar.md`](../prompts/5-validar.md) | **5. Validar** | Código implementado, `src/scripts/datos_demo.py` y `RelojControlable`. | `specs/<NNN-nombre>/validacion.md` (validación funcional escenario por escenario + arquitectónica). | Solo reporta evidencia verificable; no aplica correcciones silenciosas; cualquier fallo o hallazgo queda documentado explícitamente. |

---

## 4. Verificación automática de la regla de dependencia y calidad estática

Para mitigar el riesgo **`RI-01`** (*violación accidental de la regla de dependencia hexagonal en código asistido por IA*), todo cambio en backend y frontend se somete a los controles automáticos configurados en [`src/backend/pyproject.toml`](../src/backend/pyproject.toml), [`src/frontend/package.json`](../src/frontend/package.json) y [`.github/pull_request_template.md`](../.github/pull_request_template.md) antes de aprobar cada Pull Request:

1. **Contratos de frontera hexagonal (`lint-imports` — `import-linter`):**
   - **Contrato 1:** `src.core` tiene prohibido importar `src.adapters`, `src.config`, `fastapi`, `uvicorn`, `pydantic`, `starlette`, `psycopg`, `qrcode`, `dotenv` y `anyio`.
   - **Contrato 2:** `src.core.domain` tiene prohibido importar `src.core.ports` y `src.core.application`.
   - **Contrato 3:** `src.core.ports` tiene prohibido importar `src.core.application`.
   - *Evidencia acumulada al cierre `v1.0` (`CU-10-T06`):* **`115` archivos analizados, `456` dependencias, `Contracts: 3 kept, 0 broken`**.
2. **Aislamiento temporal y estilo (`ruff check src ../scripts`):**
   - Reglas activas `E`, `F`, `I`, `UP`, `B` y **`TID251`**, que prohíbe explícitamente `datetime.datetime.now`, `datetime.datetime.utcnow`, `time.time` y `time.monotonic` dentro de `src/backend/src/core/**/*.py`, forzando el uso del puerto `Reloj.ahora()` (`ADR-003`).
   - *Evidencia al cierre `v1.0`:* **`All checks passed!`**.
3. **Tipado estático estricto (`mypy src ../scripts`):**
   - Configurado con `strict = true` sobre Python 3.12 (`disallow_any_generics`, `warn_return_any`, `warn_unreachable`), garantizando que cada adaptador satisfaga estructuralmente los `typing.Protocol` definidos en `core/ports/`.
   - *Evidencia al cierre `v1.0`:* **`Success: no issues found in 93 source files`** (tras el saneamiento humano en `PR #241`).
4. **Verificación de frontend (`src/frontend/`):**
   - `npm run typecheck` (`vue-tsc --noEmit`) y `npm run build` (`vite build`) exitosos al cierre `v1.0` (**`66 modules transformed`**), asegurando consistencia de tipos entre clientes API y módulos web de Organizador y Comprador.
5. **Verificación de `0` cambios en el núcleo ante intercambio de proveedores (`EAC-02`, `RT-02`):**
   - Inspección explícita en `git diff` y `git log` confirmando `0` archivos modificados en `src/backend/src/core/` al integrar o intercambiar `PasarelaSimuladaA` ↔ `PasarelaSimuladaB`, `MensajeriaConsola` ↔ `MensajeriaArchivo`, `SIASimulado` y `RelojSistema` ↔ `RelojControlable`.

---

## 5. Revisión humana obligatoria y correcciones concretas realizadas a mano

Ninguna salida generada o asistida por IA se integra directamente en `main`. El equipo aplica:
- **Rama independiente por *sub-issue* (`<= 4.00 h`)** con *Conventional Commits*, plantilla `.github/pull_request_template.md` y enlace `Closes #<issue>`.
- **Detención obligatoria del agente:** la IA reporta archivos modificados y resultados de verificación, pero **nunca ejecuta `push` ni `merge` autónomos**.
- **Revisión por pares (integrante distinto del autor):** bajo auditoría del Gerente de calidad y proceso (`@Kippie01PW` en It. 1; `@victormanuelvalencia` en It. 2) y el Gerente de desarrollo (`@victormanuelvalencia` en It. 1; `@JuaanJoH` en It. 2).

### Registro verificable de correcciones humanas sobre borradores asistidos por IA

| Categoría | Problema detectado por el equipo | Corrección aplicada manualmente | Evidencia en Git |
| :--- | :--- | :--- | :--- |
| **Especificaciones y planes SDD** | Inconsistencias entre escenarios, contratos de puertos y tareas en los borradores iniciales de `CU-03`–`CU-06`, además de estimaciones mezcladas en `tasks.md` y observaciones arquitectónicas en `plan.md`/`tasks.md` de `CU-07`–`CU-10`. | Depuración manual de criterios de aceptación y planes de `CU-03`–`CU-06` (`418aa6a`), retiro de estimaciones rígidas en `tasks.md` (`cd371bc`), alineación de puertos/tareas de `CU-07`–`CU-10` tras revisión de Desarrollo (`7a15c77`) y ajuste de horas programadas (`f058498`). | `418aa6a`, `cd371bc`, `7a15c77`, `f058498` (`@victormanuelvalencia`, `@MaritaCostilla`) |
| **Regla de dependencia, composición y SOLID** | Efectos secundarios al importar `bootstrap.py` desde scripts; puerto de reservas demasiado amplio para `CU-06`; lógica de simulación duplicada entre pasarelas A y B; importación fuera de alcance en `errores_http.py`; `4` errores `mypy --strict` residuales. | Conversión de `bootstrap.py` a fábrica limpia sin *side-effects* (`7ebc1d2`), segregación ISP de `RepositorioReservasPago` y formalización de `EmisionBoletasParcialError` (`54795dd`, `PR #218`), extracción de `_reglas_simulacion.py` (`7b2b543`), reversión de import fuera de alcance (`a6a321c`) y saneamiento de tipado en `boleta.py` y `validar_concurrencia_reservas.py` (`d439658`). | `7ebc1d2`, `54795dd`, `7b2b543`, `a6a321c`, `d439658` (`@victormanuelvalencia`, `@Kippie01PW`, `@MaritaCostilla`, `@JuaanJoH`) |
| **Lógica de dominio, persistencia y concurrencia** | Transiciones de publicación insuficientemente acotadas en `CU-02`; riesgo de carrera al emitir boletas concurrentemente sobre el mismo `reserva_id` en `CU-07`/`CU-08`; posible *deadlock* por `FOR UPDATE` indebido en lectura `obtener_evento` de `CU-10`; contaminación de compradores en `datos_demo.py`. | Endurecimiento de transiciones de estado en `RepositorioEventosPostgres` (`6a507fa`), incorporación de `bloquear_reserva` en `GestorTransacciones` + serialización en `EmitirYEntregarBoletas` (`4676bb6`), reversión de `FOR UPDATE` en `obtener_evento` dejándolo solo en `actualizar_evento` (`d293383`), y aislamiento de compradores semilla + centralización de configuración de reembolsos (`bbac2b6`). | `6a507fa`, `4676bb6`, `d293383`, `bbac2b6` (`@MaritaCostilla`, `@JuaanJoH`) |
| **Reglas de negocio: descuentos SIA y vencimiento de 10 min / Reloj** | Omisión del *timeout* estricto SIA con respaldo a tarifa general en el diagrama de `CU-04`, función duplicada en script de unicidad SIA (`CU-05`), manejo de idempotencia ante confirmaciones tardías tras vencimiento de 10 minutos (`CU-07`), y aceptación de fechas sin zona horaria en `PUT /api/demo/reloj` detectada al validar vencimientos de `CU-09`. | Documentación del *timeout* estricto SIA en `cu04-crear-reserva.puml` (`9742c3a`), depuración del script de concurrencia SIA (`d439658`), refuerzo de idempotencia y concurrencia en `cu07-confirmacion-tardia.puml` (`0b7d4f7`), y validación estricta de zona horaria (`HTTP 422`) en `esquemas_demo_reloj.py` para cerrar `10/10` escenarios temporales de 10 minutos y cierre de ventas (`abec1be`). | `9742c3a`, `0b7d4f7`, `d439658`, `abec1be` (`@victormanuelvalencia`) |
| **Vistas arquitectónicas y diagramas 4+1** | Falta de ramificación explícita para fallas de mensajería en secuencia de emisión de boletas (`CU-08`) y necesidad de precisar el modelo de IA y las fechas de iteración en `USO_IA.md`. | Ajuste del bloque `alt` en `cu08-emitir-entregar-boletas.puml` (`914e19a`) y corrección de precisión documental y contratos en `docs/USO_IA.md` (`68d1b75`). | `914e19a`, `68d1b75` (`@victormanuelvalencia`) |

---

## 6. Límites éticos y de alcance del uso de IA

- **No delegación de decisiones arquitectónicas:** los 7 ADRs (`ADR-001` a `ADR-007`) y sus *trade-offs* fueron discutidos, evaluados y aceptados por el equipo humano el `01/12/2026`.
- **Sin invención de requisitos ni datos de validación falsos:** las `185` verificaciones registradas en `specs/001`–`010/validacion.md` (`184` escenarios Gherkin de `spec.md` + `1` prueba adicional de resiliencia post-*commit* en `CU-06`) corresponden a ejecuciones reales verificadas localmente con servidor ASGI/PostgreSQL, `src/scripts/datos_demo.py`, scripts de concurrencia y `RelojControlable`, reportando con transparencia cualquier limitación de entorno u observación menor sin ocultarla.
- **Trazabilidad cerrada para entrega `v1.0`:** este documento refleja fielmente el uso de IA y el control humano aplicado durante Semana 0, Iteración 1 (`v0.1`) e Iteración 2 (`v1.0`).
