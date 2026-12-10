# Tareas: 002 publicar-evento

> **Referencia:** Descomposición de [`specs/002-publicar-evento/spec.md`](spec.md) y [`specs/002-publicar-evento/plan.md`](plan.md) para el issue padre **`#19` (`[CU-02] Publicar evento en cartelera`)** en la **Iteración 1** (`3.00 h` totales en **6 tareas atómicas `<= 4.00 h`**, `0.50 h` cada una). Se construye sobre la base modular establecida en `001-registrar-evento` (`CU-01`), ordenada de adentro hacia afuera.

- [X] CU-02-T01 Implementar método `publicar()` e invariantes de publicación en el dominio
      Issue padre: #19 | Sub-issue: #73 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@MaritaCostilla` | PR: #96 (`b77a8d1`)
      Archivos: `src/backend/src/core/domain/excepciones.py`, `src/backend/src/core/domain/evento.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13
      Depende de: ninguna *(requiere base de dominio de `CU-01-T01`)*
      Alcance y calidad: Implementa `Evento.publicar()` en Python 3.12+ stdlib pura (0 dependencias externas ni uso de reloj del sistema, permitiendo publicar aun si `fecha_hora_inicio` ya pasó). En manejo de errores, exige estado origen `EstadoEvento.borrador` (rechazando si ya está `publicado` o `cancelado`), campos obligatorios del evento no vacíos, al menos una `Localidad`, validación completa de `aforo > 0` y `precio_cop` entero `>= 0` en COP sin decimales, nombre no vacío y unicidad case-insensitive de localidades; mantiene bloqueadas edición y gestión de localidades al pasar a `publicado`.

- [X] CU-02-T02 Definir `PublicarEventoPort` e implementar caso de uso `PublicarEvento`
      Issue padre: #19 | Sub-issue: #74 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@MaritaCostilla` | PR: #98 (`71ea063`, `e68480d`)
      Archivos: `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/publicar_evento_port.py`, `src/backend/src/core/ports/out/repositorio_eventos.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/publicar_evento.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
      Depende de: CU-02-T01
      Alcance y calidad: Define `PublicarEventoPort` (`typing.Protocol` con tipos estándar de Python, sin Pydantic), asegura en `RepositorioEventos` la operación necesaria para persistir la transición de estado del evento e implementa `PublicarEvento`. En seguridad y manejo de errores, verifica existencia del `Organizador` y del `Evento` (escenario 14), exige pertenencia (`evento.organizador_id == organizador_id`, escenario 15), delega reglas e invariantes a `evento.publicar()` sin consultar `Reloj` y persiste mediante `RepositorioEventos`.

- [X] CU-02-T03 Soportar persistencia transaccional de publicación en `RepositorioEventosPostgres`
      Issue padre: #19 | Sub-issue: #75 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@MaritaCostilla` | PR: #100 (`cdcfa67`, `6a507fa`)
      Archivos: `src/backend/src/adapters/out/persistence/repositorio_eventos_postgres.py`
      Escenarios: 1, 2, 3, 4, 12, 13, 14, 15
      Depende de: CU-02-T02
      Alcance y calidad: Implementa en `RepositorioEventosPostgres` (con `psycopg` v3 y SQL explícito parametrizado para prevenir inyección SQL) la persistencia atómica de la transición de `estado` a `'publicado'` sobre `eventos`. En concurrencia y manejo de errores, ejecuta la lectura previa y actualización dentro de una transacción ACID local con bloqueo pesimista de fila (`SELECT ... FROM eventos WHERE id = %s FOR UPDATE`) para serializar publicaciones concurrentes o ediciones simultáneas del borrador y traduce fallos de integridad a excepciones controladas.

- [X] CU-02-T04 Exponer endpoint de publicación en `AdaptadorWebOrganizador`, composición y datos demo
      Issue padre: #19 | Sub-issue: #76 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@MaritaCostilla` | PR: #104 (`b631ec8`)
      Archivos: `src/backend/src/adapters/in_/http/esquemas_organizador.py`, `src/backend/src/adapters/in_/http/errores_http.py`, `src/backend/src/adapters/in_/http/adaptador_web_organizador.py`, `src/backend/src/config/bootstrap.py`, `src/scripts/datos_demo.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
      Depende de: CU-02-T03
      Alcance y calidad: Agrega el endpoint REST/OpenAPI de publicación en `AdaptadorWebOrganizador` (delegando exclusivamente en `PublicarEventoPort` sin lógica de negocio en FastAPI/Pydantic), registra la inyección de `PublicarEvento` en `bootstrap.py` y actualiza `src/scripts/datos_demo.py` con eventos semilla para demostrar borradores publicables (pagado, gratuito y con fecha pasada), borrador sin localidades y eventos en estados `publicado` y `cancelado` de distintos organizadores. En seguridad y manejo de errores, exige el organizador seleccionado y traduce excepciones de dominio a códigos HTTP claros (`403`, `404`, `409`, `400`/`422`).

- [X] CU-02-T05 Integrar acción de publicar evento y bloqueo visual en Módulo Web Organizador
      Issue padre: #19 | Sub-issue: #77 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@MaritaCostilla` | PR: #105 (`db042c4`)
      Archivos: `src/frontend/src/api/organizador.ts`, `src/frontend/src/modules/organizador/store.ts`, `src/frontend/src/modules/organizador/views/OrganizadorEventosView.vue`, `src/frontend/src/modules/organizador/views/EventoDetalleView.vue`
      Escenarios: 1, 2, 3, 4, 5, 12, 13, 14, 15
      Depende de: CU-02-T04
      Alcance y calidad: Extiende el cliente OpenAPI (`src/frontend/src/api/organizador.ts`), el store `Pinia` y las vistas del organizador para publicar eventos propios en estado `borrador`, reflejar inmediatamente el cambio a estado `publicado` y deshabilitar la edición de datos generales, localidades y nueva publicación tras publicar o cancelar. En manejo de errores, muestra los mensajes devueltos por el backend (p. ej., rechazo por falta de localidades) sin duplicar validaciones autoritativas en el cliente.

- [X] CU-02-T06 Ejecutar validación funcional y arquitectónica de CU-02
      Issue padre: #19 | Sub-issue: #78 | Iteración: 1 | Estimación: 0.50 h | Responsable: `@MaritaCostilla` | PR: #106 (`aa850be`)
      Archivos: `specs/002-publicar-evento/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
      Depende de: CU-02-T05
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 15 de `spec.md`) desde la interfaz web del organizador con `src/scripts/datos_demo.py` (y API OpenAPI para casos negativos defensivos de localidades inválidas o cruce entre organizadores), comprueba tiempos de respuesta local `< 2 s` (`ADR-007`), confirma la ausencia de dependencia al puerto `Reloj` en `CU-02`, verifica calidad estática y frontera hexagonal (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), valida Clean Code, SOLID y ADRs aplicados, y registra todas las evidencias en `validacion.md`.
