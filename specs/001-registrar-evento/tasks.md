# Tareas: 001 registrar-evento

> **Referencia:** Descomposición de [`specs/001-registrar-evento/spec.md`](spec.md) y [`specs/001-registrar-evento/plan.md`](plan.md) para el issue padre **`#18` (`[CU-01] Registrar y editar evento en borrador`)** en la **Iteración 1** (`7.00 h` totales en **9 tareas atómicas `<= 4.00 h`**, máximo `1.25 h`). Al ser el primer caso de uso del proyecto, incluye el andamiaje base definido en `ADR-001`, `ADR-002`, `ADR-003` y `ADR-007` (ordenadas de adentro hacia afuera).

- [X] CU-01-T01 Definir entidades e invariantes de dominio para eventos en borrador
      Issue padre: #18 | Sub-issue: #46 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #87 (`671e4b5`)
      Archivos: `src/backend/src/__init__.py`, `src/backend/src/core/__init__.py`, `src/backend/src/core/domain/__init__.py`, `src/backend/src/core/domain/excepciones.py`, `src/backend/src/core/domain/organizador.py`, `src/backend/src/core/domain/localidad.py`, `src/backend/src/core/domain/evento.py`
      Escenarios: 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 23, 24, 25
      Depende de: ninguna
      Alcance y calidad: Modela `EstadoEvento` (`borrador`, `publicado`, `cancelado`), `Organizador`, `Localidad` y `Evento` en Python 3.12+ stdlib pura (0 dependencias externas ni llamadas a reloj del sistema; `fecha_hora_inicio` en UTC consciente de zona horaria según `ADR-003`). Define excepciones de dominio puras para manejo de errores, valida campos obligatorios no vacíos, `aforo > 0`, `precio_cop` entero `>= 0` en COP, unicidad case-insensitive tras recorte de espacios para nombres de localidad, permite borradores sin localidades o sin fecha futura e impide toda modificación en estado `publicado` o `cancelado`.

- [X] CU-01-T02 Crear puertos y caso de uso RegistrarEvento en el núcleo
      Issue padre: #18 | Sub-issue: #49 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #88 (`74290f3`)
      Archivos: `src/backend/src/core/ports/__init__.py`, `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/registrar_evento_port.py`, `src/backend/src/core/ports/out/__init__.py`, `src/backend/src/core/ports/out/repositorio_eventos.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/registrar_evento.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-01-T01
      Alcance y calidad: Define los puertos `RegistrarEventoPort` (`typing.Protocol` con estructuras de entrada/salida en Python estándar, sin Pydantic) y `RepositorioEventos` (`typing.Protocol`), e implementa `RegistrarEvento`. En seguridad y manejo de errores, verifica existencia de organizador/evento/localidad (escenarios 19 y 20), valida estrictamente la propiedad (`evento.organizador_id == organizador_id`) antes de consultar detalle o editar (escenario 21), delega reglas al dominio y persiste únicamente mediante `RepositorioEventos`.

- [X] CU-01-T03 Configurar entorno Docker PostgreSQL, migración inicial y herramientas del backend
      Issue padre: #18 | Sub-issue: #50 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #89 (`ecc8b6a`)
      Archivos: `.gitignore`, `.env.example`, `docker-compose.yml`, `src/backend/pyproject.toml`, `src/backend/db/migrations/001_esquema_inicial.sql`
      Escenarios: 1, 2, 3, 10, 11, 12, 13, 14, 15, 16, 17, 18
      Depende de: CU-01-T02
      Alcance y calidad: Configura PostgreSQL en `docker-compose.yml`, variables de entorno base en `.env.example` y `src/backend/pyproject.toml` con dependencias aprobadas (`fastapi`, `uvicorn`, `pydantic`, `psycopg`) más `import-linter` (bloqueando importaciones desde `core/` hacia `adapters/` o librerías externas), `ruff` (prohibiendo `datetime.now`/`datetime.utcnow`/`time.time` en `core/`) y `mypy`. La migración SQL crea `organizadores`, `eventos` y `localidades` con `TIMESTAMPTZ`, `NUMERIC(12, 0)`, restricciones `CHECK` defensivas e índice único `uq_localidades_evento_nombre_ci`.

- [X] CU-01-T04 Implementar adaptador de persistencia RepositorioEventosPostgres
      Issue padre: #18 | Sub-issue: #60 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #91 (`471ccc7`)
      Archivos: `src/backend/src/adapters/__init__.py`, `src/backend/src/adapters/out/__init__.py`, `src/backend/src/adapters/out/persistence/__init__.py`, `src/backend/src/adapters/out/persistence/conexion.py`, `src/backend/src/adapters/out/persistence/repositorio_eventos_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-01-T03
      Alcance y calidad: Implementa `RepositorioEventos` con `psycopg` v3 y SQL explícito parametrizado (prevención de inyección SQL), mapeando registros hacia `Organizador`, `Evento` y `Localidad`. En concurrencia local y manejo de errores, ejecuta la persistencia conjunta de `eventos` y `localidades` dentro de transacciones ACID atómicas, filtra consultas por `organizador_id` y traduce violaciones de integridad (`UniqueViolation`, `CheckViolation`, claves foráneas) a excepciones controladas de dominio.

- [X] CU-01-T05 Implementar adaptador HTTP AdaptadorWebOrganizador y DTOs OpenAPI
      Issue padre: #18 | Sub-issue: #68 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #93 (`ac8c705`)
      Archivos: `src/backend/src/adapters/in_/__init__.py`, `src/backend/src/adapters/in_/http/__init__.py`, `src/backend/src/adapters/in_/http/esquemas_organizador.py`, `src/backend/src/adapters/in_/http/errores_http.py`, `src/backend/src/adapters/in_/http/adaptador_web_organizador.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-01-T02
      Alcance y calidad: Define DTOs Pydantic y el router FastAPI (`AdaptadorWebOrganizador`) para listar organizadores, crear evento en borrador, listar eventos propios, consultar detalle, editar borrador y agregar/editar/eliminar localidades invocando exclusivamente `RegistrarEventoPort`. En seguridad y manejo de errores, rechaza estrictamente precios decimales en COP sin truncamiento silencioso, convierte fecha/hora `America/Bogota` ↔ UTC, exige el identificador de organizador seleccionado y mapea excepciones de dominio a HTTP (`400`/`422`, `403`, `404`, `409`).

- [X] CU-01-T06 Implementar Composition Root, script de datos demo y guía de arranque
      Issue padre: #18 | Sub-issue: #69 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #97 (`7ebc1d2`)
      Archivos: `src/backend/src/config/__init__.py`, `src/backend/src/config/bootstrap.py`, `src/scripts/__init__.py`, `src/scripts/datos_demo.py`, `README.md`
      Escenarios: 1, 4, 21, 22, 23, 24, 25
      Depende de: CU-01-T04, CU-01-T05
      Alcance y calidad: Implementa `bootstrap.py` leyendo variables de entorno para componer `RepositorioEventosPostgres` → `RegistrarEvento` → `AdaptadorWebOrganizador`, configurar CORS para el frontend y registrar manejadores HTTP de error. Crea `src/scripts/datos_demo.py` idempotente con `"Oficina de Cultura UCaldas"` (`cultura@ucaldas.edu.co`), `"Bienestar Universitario"` y eventos semilla en estado `borrador`, `publicado` y `cancelado` con localidades (habilitando validar aislamiento y bloqueo de edición), y actualiza `README.md` con arranque desde cero y comandos de verificación estática.

- [X] CU-01-T07 Crear andamiaje base de Frontend Vue 3, enrutador y cliente OpenAPI
      Issue padre: #18 | Sub-issue: #70 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@victormanuelvalencia` | PR: #94 (`b5df24b`)
      Archivos: `src/frontend/package.json`, `src/frontend/tsconfig.json`, `src/frontend/tsconfig.node.json`, `src/frontend/vite.config.ts`, `src/frontend/index.html`, `src/frontend/src/env.d.ts`, `src/frontend/src/main.ts`, `src/frontend/src/App.vue`, `src/frontend/src/router/index.ts`, `src/frontend/src/api/organizador.ts`
      Escenarios: 1, 4, 19, 21
      Depende de: CU-01-T06
      Alcance y calidad: Inicializa el proyecto Vue 3 (Composition API) + TypeScript + Vite con `vue-router` y `Pinia` (`ADR-007`), layout base y cliente HTTP tipado (`src/frontend/src/api/organizador.ts`) alineado al contrato OpenAPI de FastAPI. En manejo de errores, normaliza respuestas HTTP (`400`/`403`/`404`/`409`/`422`) para mostrar mensajes claros en la interfaz sin duplicar reglas de negocio ni validaciones autoritativas en el cliente.

- [X] CU-01-T08 Implementar Módulo Web Organizador para eventos y localidades
      Issue padre: #18 | Sub-issue: #71 | Iteración: 1 | Estimación: 1.25 h | Responsable: `@victormanuelvalencia` | PR: #99 (`e6fc503`)
      Archivos: `src/frontend/src/router/index.ts`, `src/frontend/src/modules/organizador/store.ts`, `src/frontend/src/modules/organizador/components/LocalidadForm.vue`, `src/frontend/src/modules/organizador/views/OrganizadorEventosView.vue`, `src/frontend/src/modules/organizador/views/EventoDetalleView.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-01-T07
      Alcance y calidad: Implementa el store `Pinia` y las vistas del organizador para seleccionar el perfil registrado, listar únicamente eventos propios, registrar evento en borrador (con 0, 1 o varias localidades en COP y fecha/hora `America/Bogota`), ver detalle, editar datos generales del borrador y agregar/editar/eliminar localidades. Deshabilita acciones de edición en eventos `publicado`/`cancelado`, valida entradas básicas de formulario y muestra los mensajes de error devueltos por el backend.

- [X] CU-01-T09 Ejecutar validación funcional y arquitectónica de CU-01
      Issue padre: #18 | Sub-issue: #72 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@victormanuelvalencia` | PR: #101 (`03a8fcb`)
      Archivos: `specs/001-registrar-evento/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-01-T06, CU-01-T08
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 25 de `spec.md`) en la interfaz web con `src/scripts/datos_demo.py` (y API OpenAPI para casos negativos directos como precio decimal o intento sobre otro organizador), comprueba tiempos de respuesta local `< 2 s` (`ADR-007`), verifica regla de dependencia y calidad estática (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), valida Clean Code, SOLID y ADRs aplicados, y registra todas las evidencias en `validacion.md`.
