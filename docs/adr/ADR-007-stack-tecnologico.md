# ADR-007: Selección del stack tecnológico de Backend (FastAPI) y Frontend web (Vue 3)

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** OB-02, OB-05, RT-01, RT-04, RT-06, RT-07, RN-02, PA-01, EAC-02, EAC-06, RI-01, RI-04

## Contexto

`RT-04` establece que las tecnologías de backend y frontend son de libre elección, pero deben justificarse frente a los drivers del proyecto y no únicamente por familiaridad previa. El stack elegido debe facilitar el aislamiento estricto del núcleo en Arquitectura Hexagonal (`RT-01`, `RI-01`), entregar dos interfaces web funcionales (organizador y comprador) conectadas al mismo núcleo (`RT-06`), responder en menos de 2 segundos en entorno local para completar compras sin registro en menos de 2 minutos (`OB-02`, `EAC-06`), permitir un arranque reproducible desde cero (`RT-07`) y sostener la entrega del MVP en dos iteraciones de una semana con *sub-issues* ≤ 4 h (`RN-02`, `RI-04`).

## Opciones consideradas

| Criterio (Driver) | Opción 1: Python (FastAPI) + Vue 3 (Vite) | Opción 2: TypeScript (Node.js + Fastify) + React (Vite) | Opción 3: Java (Spring Boot) + Angular |
|---|---|---|---|
| **Aislamiento del núcleo (`RT-01`, `RI-01`)** | Muy bueno: el núcleo se implementa con `dataclasses` y `typing.Protocol` de la librería estándar sin importar FastAPI ni Pydantic; `import-linter` verifica en PR que `core/` no importe infraestructura. | Muy bueno: interfaces estáticas nativas y control de fronteras con ESLint (`eslint-plugin-boundaries`). | Bueno, pero las anotaciones de Spring/JPA suelen acoplarse a las entidades del dominio si no se duplican modelos, elevando el riesgo `RI-01`. |
| **Precisión financiera y reglas de dominio (`RN-01`, `SUP-03`)** | Excelente: `Decimal` y enteros de precisión arbitraria nativos en Python evitan errores de punto flotante en cálculos de descuentos (50% y 30%) en COP. | Requiere disciplina manual con enteros o librerías externas para evitar errores IEEE-754. | Excelente con `BigDecimal`, pero con mayor verbosidad. |
| **Dos interfaces web con baja fricción (`RT-06`, `OB-02`, `EAC-06`)** | Excelente: Vue 3 ofrece enrutamiento oficial (`vue-router`), estado oficial (`Pinia`) y componentes de archivo único (`.vue`) con baja curva de aprendizaje y menos decisiones de arquitectura frontend que React; se sincroniza directo con el OpenAPI de FastAPI. | Muy bueno, aunque React exige elegir y ensamblar más librerías de terceros (enrutador, formularios, estado), aumentando decisiones en un plazo de dos semanas. | Muy estructurado, pero con mayor ceremonia y peso inicial para un MVP de dos iteraciones (`RI-04`). |
| **Desempeño local y validación (`EAC-01`, `EAC-03`, `EAC-06`, `RT-07`)** | Respuestas < 100 ms en local (ASGI sobre Uvicorn) y arranque instantáneo con Vite; `psycopg` v3 facilita la validación de concurrencia en PostgreSQL y la operación del `RelojControlable` en `validacion.md`. | Muy rápido en entorno local y con un único lenguaje entre backend y frontend. | Arranque de JVM y compilación más lentos para iteraciones de una semana. |

## Decisión

Se adopta **Python 3.12+ con FastAPI** para el backend y **Vue 3 + TypeScript (Vite)** para el frontend web:

- **Backend (Adaptadores de entrada HTTP y ejecución del núcleo):**
  - **FastAPI (`>=0.115.0,<1.0.0`) + Uvicorn (`>=0.30.0,<1.0.0`)** exclusivamente en `src/backend/src/adapters/in_/http/`, utilizando esquemas **Pydantic (`>=2.9.0,<3.0.0`)** únicamente para validación de DTOs HTTP y delegando toda regla de negocio a los puertos de entrada del núcleo (`src/backend/src/core/`).
  - **Persistencia (`ADR-002`):** driver oficial **`psycopg[binary]` (`>=3.2.0,<4.0.0`, v3)** con SQL explícito parametrizado en `src/backend/src/adapters/out/persistence/` y PostgreSQL 16 (`postgres:16-alpine` en `docker-compose.yml` con `TZ=UTC`), evitando fugas de modelos ORM hacia el dominio y garantizando control explícito sobre transacciones ACID, `pg_advisory_xact_lock` y `SELECT ... FOR UPDATE`.
  - **Núcleo puro (`RT-01`):** entidades con `@dataclass` y puertos con `typing.Protocol` usando exclusivamente la librería estándar de Python (`decimal.Decimal` con `ROUND_HALF_EVEN`, `datetime`, `uuid`, `enum`, `typing`).
  - **Seguridad y QR (`ADR-006`):** `secrets` (CSPRNG nativo) tras `GeneradorCodigoSeguro` y la librería `qrcode` (a incorporar en `CU-08`) tras `GeneradorQR`.
- **Frontend web (`RT-06`):**
  - **Vue 3 (Composition API) + TypeScript + Vite**, con **`vue-router`** y **`Pinia`**, ubicado en `src/frontend/` y consumiendo el contrato OpenAPI expuesto por FastAPI sin duplicar reglas de negocio.
  - Organizado en dos módulos de vistas conectados al mismo núcleo:
    - **Módulo de Comprador:** cartelera pública, formulario de reserva sin contraseña (`documento`, `correo`, `celular`), simulación de pago con la pasarela configurada, visualización/descarga de `CodigoQR` y control condicional de reloj cuando `RELOJ_MODO=controlable`.
    - **Módulo de Organizador:** registro y edición de eventos en borrador, publicación en cartelera y cancelación con disparo de reembolsos y notificaciones.
- **Calidad y verificación (`RT-07`, `RI-01`, `SUP-05`):**
  - Backend (`src/backend/pyproject.toml`): `import-linter` (bloquea importaciones desde `src.core` hacia `adapters`, `config`, `fastapi`, `pydantic`, `psycopg` o `qrcode`, además de aislar `domain` respecto a `ports`/`application` y `ports` respecto a `application`), `ruff` (reglas `E`, `F`, `I`, `UP`, `B` y `TID251` contra llamadas al reloj del sistema en `core/`) y `mypy` (`strict = true`) sobre `src` y `../scripts`.
  - Frontend: `vue-tsc` (verificación estricta de tipos) y compilación con Vite (`npm run build`).
  - Validación funcional: escenario por escenario en `validacion.md` usando datos de demostración y `RelojControlable` (sin suite de pruebas automatizadas, conforme a `vision.md` y `AGENTS.md`).

## Consecuencias

- **Positivas:** Separación clara entre DTOs Pydantic y dominio puro en Python, cálculo exacto en COP sin errores de redondeo, ecosistema oficial cohesivo en Vue 3 (`vue-router` + `Pinia`) que reduce fricción en *sub-issues* ≤ 4 h (`RN-02`, `RI-04`) y documentación OpenAPI automática para coordinar backend y frontend.
- **Negativas / Trade-offs:** El repositorio combina dos ecosistemas (Python en `src/backend/` y Node/TypeScript en `src/frontend/`), exigiendo instrucciones claras de ambos entornos en `README.md` (`RT-07`); usar SQL explícito con `psycopg` requiere mantener ordenadas las migraciones en `src/backend/db/migrations/`.
- **Verificación:** Arranque limpio siguiendo `README.md` (`docker compose up` + script de datos de demostración en Python + `lint-imports` + `ruff` + `mypy` + `npm run build` / `vue-tsc` en `src/frontend/`), validando 0 infracciones de frontera hexagonal, respuestas < 2 s en entorno local (`EAC-06`) y los escenarios de `validacion.md`.

## Vistas arquitectónicas afectadas

- **Vista de Procesos / Contenedores:** [`../vistas/02-procesos.md`](../vistas/02-procesos.md) ([`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)) — Asigna tecnologías concretas a los cuatro contenedores internos: `Aplicación web` (Vue 3 + TypeScript + Vite, `vue-router`, `Pinia`), `API de taquilla` (Python 3.12+ / FastAPI + Uvicorn + Pydantic), `PostgreSQL` (`psycopg` v3) y `Script de datos demo` (CLI Python).
- **Vista de Desarrollo:** [`../vistas/03-desarrollo.md`](../vistas/03-desarrollo.md) ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) — Muestra el uso de FastAPI/Pydantic restringido a `adapters/in_/http/` (`AdaptadorWebOrganizador`, `AdaptadorWebComprador`, `AdaptadorDemoReloj`), núcleo puro en stdlib (`@dataclass`, `typing.Protocol`, `Decimal`), estructura modular en `src/frontend/src/` y verificación estática (`import-linter`, `ruff`, `mypy --strict`, `vue-tsc`).
- **Vista Física / Despliegue:** [`../vistas/04-fisica.md`](../vistas/04-fisica.md) ([`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)) — Detalla la ejecución local de `Vite Dev Server (:5173)`, `FastAPI / Uvicorn (:8000)` y `src/scripts/datos_demo.py` en el `Host local / servidor`, la SPA en `Navegador de Usuario` y el contenedor Docker `taquilla-ucaldas-postgres` (`postgres:16-alpine`).
- **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1)):**
  - **Principales (`RT-06`, `EAC-06`):** [`ESC-01`](../diagramas/secuencias/cu04-crear-reserva.puml) (`CU-04`: módulo web de Comprador + FastAPI + `psycopg` v3 con respuesta local `< 2 s`) y [`ESC-06`](../diagramas/secuencias/cu10-cancelar-evento.puml) (`CU-10`: módulo web de Organizador sobre el mismo núcleo FastAPI).
  - **Transversales:** [`ESC-02`](../diagramas/secuencias/cu06-procesar-pago.puml) (`CU-06`), [`ESC-03`](../diagramas/secuencias/cu07-confirmacion-tardia.puml) (`CU-07`), [`ESC-04`](../diagramas/secuencias/cu08-emitir-entregar-boletas.puml) (`CU-08`) y [`ESC-05`](../diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) (`CU-09`) — Ejecutan sobre la misma pila Vue 3 / FastAPI / `psycopg` v3 / PostgreSQL 16.
