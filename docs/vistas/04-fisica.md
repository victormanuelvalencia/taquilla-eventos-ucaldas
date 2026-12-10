# Vista Física / Despliegue (4+1) — C4 Despliegue

## 1. Presentación principal

* **Diagrama:** [`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)
* **Propósito:** Describe la topología de infraestructura real y reproducible de **Taquilla Eventos UCaldas** al nivel **C4 Despliegue** (Vista Física del modelo 4+1). Mapea de forma exacta los contenedores lógicos de [`02-procesos.md`](02-procesos.md) sobre los nodos físicos y virtuales donde se ejecutan —**Navegador de Usuario**, **Host local / servidor**, **Contenedor Docker `taquilla-ucaldas-postgres`** y **Entorno de proveedores externos / simulados vía `.env`**—, especificando puertos de red, protocolos, volúmenes, montajes de solo lectura (`:ro`), políticas de zona horaria (`UTC`) y variables de entorno que habilitan el intercambio de adaptadores sin tocar el núcleo (`RT-02`, `EAC-02`, `ADR-002`, `ADR-003`, `ADR-004`, `ADR-007`).
* **Público objetivo:** Equipo de desarrollo (`4` integrantes TSPi, en especial el Gerente de soporte responsable del entorno), Docente evaluador que reproduce el sistema desde [`README.md`](../../README.md) y personal técnico universitario encargado de una futura transición a despliegue institucional.
* **Convenciones de despliegue y nodos del diagrama:**
  * **Actores (`[Persona]`):** `Organizador` y `Comprador` en azul; `Evaluador (Modo Demo)` en ámbar, presente únicamente cuando `RELOJ_MODO=controlable` (`ADR-003`), conservando los mismos nombres de [`contexto.puml`](../diagramas/contexto.puml) y [`02-procesos.puml`](../diagramas/02-procesos.puml).
  * **Nodos de ejecución (`node`):** Delimitan fronteras de máquina, navegador, motor Docker (`docker-compose.yml`) y entorno de proveedores externos/simulados.
  * **Procesos y artefactos (`#1d4ed8` SPA, `#1168bd` proceso local, `#0f766e` PostgreSQL 16, `#6b7280` proveedor externo/simulado, `#FFFBEB` archivo `.env`, `#CCFBF1` volumen Docker):** Distinguen procesos en ejecución, almacén persistente, archivos de configuración y montajes *bind* de solo lectura (`:ro`).
  * **Fidelidad al estado real en `main`:** Cada elemento indica explícitamente si ya se encuentra operativo en la rama `main`, (`CU-01`–`CU-10` implementados en la entrega `v1.0`).

---

## 2. Catálogo de elementos

> **Fidelidad verificada contra el repositorio:** Todos los nombres de servicio, imagen, contenedor, puertos, volúmenes, montajes y variables de entorno están contrastados contra [`docker-compose.yml`](../../docker-compose.yml), [`.env.example`](../../.env.example), [`README.md`](../../README.md), [`src/backend/src/config/bootstrap.py`](../../src/backend/src/config/bootstrap.py), [`src/frontend/vite.config.ts`](../../src/frontend/vite.config.ts), [`src/frontend/src/api/`](../../src/frontend/src/api/comprador.ts), [`src/scripts/datos_demo.py`](../../src/scripts/datos_demo.py) y [`src/backend/db/migrations/`](../../src/backend/db/migrations/).

### 2.1 Nodos, procesos de aplicación y artefactos locales

| Elemento | Tipo / Ubicación en el repo | Puerto / Protocolo | Estado real en el repo | Responsabilidad y detalles de despliegue |
| :--- | :--- | :--- | :--- | :--- |
| **Navegador de Usuario** (`Aplicación web` SPA) | Nodo cliente (`Chrome` / `Firefox` / `Edge`) ejecutando la SPA de [`src/frontend/src/`](../../src/frontend/src/router/index.ts) | Cliente `HTTP` hacia `:5173` y `HTTP / JSON` hacia `:8000` *(HTTPS en despliegue institucional)* | **Implementado en `main`** (`CU-01`–`CU-10`) | Ejecuta en memoria del navegador la SPA `Vue 3` (`^3.5.13`) + `TypeScript` (`vue-router`, `Pinia`) con los módulos de **Organizador** (`/organizador`, `/organizador/eventos/:eventoId`) y **Comprador** (`/cartelera`, `/cartelera/:eventoId`, sin contraseñas). |
| **Host local / servidor** | Nodo anfitrión (`Windows` / `Linux` / `macOS`) con `Node.js (LTS)`, `Python 3.12+` (entorno virtual `src/backend/.venv`) y `Docker Compose` | Red local (`localhost` / `0.0.0.0`) | **Implementado en `main`** | Aloja durante desarrollo y demostración los procesos de aplicación (`Vite`, `FastAPI/Uvicorn`), el CLI `datos_demo.py`, el archivo `.env`, la carpeta de migraciones SQL y el motor Docker local. |
| **Vite Dev Server** (`src/frontend/`) | Proceso `Node.js` (`Vite ^6.0.0`, [`src/frontend/vite.config.ts`](../../src/frontend/vite.config.ts), `npm run dev`) | `0.0.0.0:5173` (`HTTP`) | **Implementado en `main`** | Sirve la SPA `Aplicación web` en `http://localhost:5173` (`127.0.0.1:5173`) y expone un proxy inverso local `/api` → `http://localhost:8000` (`changeOrigin: true`) cuando se configura `VITE_API_BASE_URL=""`. |
| **API de taquilla** (`FastAPI / Uvicorn`) | Proceso `Python 3.12+` ASGI (`uvicorn src.config.bootstrap:crear_aplicacion --factory` o `python -m src.config.bootstrap`) en [`src/backend/src/config/bootstrap.py`](../../src/backend/src/config/bootstrap.py) | `0.0.0.0:8000` (`HTTP / JSON`, OpenAPI en `/docs`; configurable vía `BACKEND_HOST` y `BACKEND_PORT`) | **Implementado en `main`** (`CU-01`–`CU-10`) | Ejecuta el monolito modular hexagonal (`src/backend/src/core/` + `adapters/`), configura `CORSMiddleware` con `CORS_ORIGINS`, instancia `RelojSistema`/`RelojControlable` según `RELOJ_MODO`, administra conexiones ACID `psycopg` v3 hacia PostgreSQL y aloja en proceso los adaptadores simulados, `ReceptorConfirmacionPago` y `PlanificadorExpiracion`. |
| **Script de datos demo** (`src/scripts/datos_demo.py`) | Proceso CLI `Python 3.12+` bajo demanda (`python src/scripts/datos_demo.py` o `python -m src.scripts.datos_demo`) en [`src/scripts/datos_demo.py`](../../src/scripts/datos_demo.py) | Cliente `TCP :5432` (`SQL / psycopg v3`) | **Implementado en `main`** (`CU-01`–`CU-10`: `2` organizadores, `25` eventos, `11` compradores, `65` reservas con pagos y boletas; `11` perfiles en `SIASimulado`) | Reutiliza `cargar_variables_entorno()` y `ConexionPostgres` para insertar de forma idempotente los escenarios semilla en PostgreSQL, convirtiendo las fechas de demostración desde `America/Bogota` a `UTC` (`_fecha_bogota_a_utc`). |
| **Archivo `.env`** (plantilla [`.env.example`](../../.env.example)) | Artefacto de configuración local (ignorado por Git) | Lectura de disco al arranque (`cargar_variables_entorno()`, opcionalmente vía `ENV_FILE`) | **Implementado en `main`** (`CU-01`–`CU-10`: BD, HTTP, CORS, `RELOJ_MODO`, `SIA_PROVEEDOR`, `PASARELA_PAGO` y `MENSAJERIA_PROVEEDOR`) | Centraliza credenciales locales de PostgreSQL, puertos/CORS del backend, modo del reloj y la selección de proveedores externos/simulados sin sobrescribir variables ya presentes en el entorno del sistema operativo. |
| **Directorio `./src/backend/db/migrations/`** | Carpeta de archivos SQL en el host montada en Docker | Montaje *bind* de solo lectura (`:ro`) hacia `/docker-entrypoint-initdb.d` | **Implementado en `main`** (`001`–`005`) | Contiene las migraciones SQL idempotentes (`001_esquema_inicial.sql`, `002_reservas_pagos_boletas.sql`, `003_cu04_compradores_indices.sql`, `004_cu06_pagos_indices.sql`, `005_cu07_bitacora_compensaciones.sql`) aplicadas automáticamente al inicializar un volumen vacío o manualmente con `docker compose exec -T postgres psql`. |

### 2.2 Infraestructura Docker y almacenamiento (`docker-compose.yml`)

| Elemento | Configuración verificada en [`docker-compose.yml`](../../docker-compose.yml) | Puerto / Montaje | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **Contenedor Docker `taquilla-ucaldas-postgres`** | Servicio `postgres`, imagen **`postgres:16-alpine`**, política `restart: unless-stopped`, variables `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (obligatorias desde `.env`), **`TZ=UTC`**, **`PGTZ=UTC`**, *healthcheck* `pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"` (`interval: 5s`, `timeout: 5s`, `retries: 10`, `start_period: 5s`) | `${POSTGRES_PORT:-5432}:5432` (`TCP / PostgreSQL`) | **Implementado en `main`** | Ejecuta el motor relacional **PostgreSQL 16** en zona horaria UTC garantizando transacciones ACID (`READ COMMITTED`), bloqueos `pg_advisory_xact_lock` y `SELECT ... FOR UPDATE`, restricciones `CHECK` e índices únicos parciales (`ADR-002`). |
| **Volumen nombrado `postgres_data`** | Definido en sección `volumes:` de `docker-compose.yml` | Montado en `/var/lib/postgresql/data` (`rw`) | **Implementado en `main`** | Garantiza persistencia de las tablas (`organizadores`, `eventos`, `localidades`, `compradores`, `reservas`, `pagos`, `boletas`, `bitacora_compensaciones`) y registros WAL entre reinicios del contenedor. |
| **Montaje de migraciones (`:ro`)** | `./src/backend/db/migrations:/docker-entrypoint-initdb.d:ro` | Solo lectura (`:ro`) | **Implementado en `main`** | Expone los scripts SQL del repositorio al *entrypoint* oficial de PostgreSQL impidiendo que el contenedor modifique los archivos del host. |

### 2.3 Entorno de proveedores externos / simulados y variables `.env`

| Proveedor / Capacidad | Puerto de salida (`core/ports/out/`) | Variables de entorno (`.env`) | Implementación MVP vs. Producción futura | Estado real en el repo |
| :--- | :--- | :--- | :--- | :--- |
| **Reloj del sistema / controlable** | `Reloj` (`ahora() -> datetime` UTC) | `RELOJ_MODO=sistema\|controlable` *(defecto `sistema`)*, `EXPIRACION_INTERVALO_SEGUNDOS` | `RelojSistema` (hora UTC real del host + `PlanificadorExpiracion`) o `RelojControlable` (memoria con `threading.Lock` + endpoint condicional `/api/demo/reloj`). | **Implementado en `main`** ([`.env.example`](../../.env.example), [`bootstrap.py`](../../src/backend/src/config/bootstrap.py)) |
| **SIA** (Sistema de Información Académica) | `ServicioSIA` | `SIA_PROVEEDOR=simulado`, `SIA_SIMULAR_FALLA=false\|true` | **MVP:** `SIASimulado` en memoria dentro de `API de taquilla` con datos cargados por `src/scripts/datos_demo.py` (`SUP-01`). **Futuro:** adaptador HTTP hacia API institucional `HTTPS / REST`. | **Implementado en `main`** |
| **Pasarela de pago** | `PasarelaPago` | `PASARELA_PAGO=simulada_a\|simulada_b`, `PASARELA_ESTADO_DEFECTO`, `PASARELA_SECUENCIA_ESTADOS`, `PASARELA_ESTADO_CONSULTA`, `PASARELA_REGLAS_DOCUMENTO`, `PASARELA_REGLAS_REFERENCIA`, `PASARELA_SIMULAR_FALLA`, `PASARELA_SIMULAR_FALLA_REEMBOLSO`, `PASARELA_REEMBOLSO_FALLA_REFERENCIAS` | **MVP:** `PasarelaSimuladaA` y `PasarelaSimuladaB` en proceso dentro de `API de taquilla` (`SUP-02`), más disparador simulado de confirmación tardía (`CU-07`). **Futuro:** pasarela real por `HTTPS / REST` y `Webhook / HTTPS`. | **Implementado en `main`** |
| **Servicio de mensajería** | `ServicioMensajeria` | `MENSAJERIA_PROVEEDOR=consola\|archivo`, `MENSAJERIA_ARCHIVO_RUTA`, `MENSAJERIA_SIMULAR_FALLA` | **MVP:** `MensajeriaConsola` (salida estándar del proceso backend) y `MensajeriaArchivo` (archivo local JSONL verificable en host para `validacion.md`, `SUP-02`). **Futuro:** servidor `SMTP` o proveedor `API HTTPS`. | **Implementado en `main`** (`CU-07`, `CU-08`, `CU-10`) |

> **Variables complementarias del cliente web (`src/frontend/`):** Los clientes HTTP en [`src/frontend/src/api/organizador.ts`](../../src/frontend/src/api/organizador.ts), [`comprador.ts`](../../src/frontend/src/api/comprador.ts) y [`demoReloj.ts`](../../src/frontend/src/api/demoReloj.ts) leen opcionalmente `VITE_API_BASE_URL` en tiempo de arranque/compilación de Vite (por defecto `http://localhost:8000`; con `VITE_API_BASE_URL=""` enrutan por el proxy `/api` de Vite `:5173`).

---

## 3. Justificación

### 3.1 Configuración estricta en UTC (`ADR-003`)

El sistema depende de umbrales temporales exactos (vigencia de `10` minutos por reserva —incluso con pago `pendiente`— y cierre automático de reservas y pagos a la hora exacta de inicio del evento, `RN-01`, `EAC-03`). La vista física respalda `ADR-003` en tres capas coordinadas:

1. **Motor relacional en UTC (`docker-compose.yml`):** El contenedor `taquilla-ucaldas-postgres` fija explícitamente `TZ=UTC` y `PGTZ=UTC`, y todas las columnas temporales de `001`–`005` (`fecha_hora_inicio`, `creada_en`, `expira_en`, `creado_en`, `actualizado_en`, `emitida_en`, `registrado_en`) usan `TIMESTAMPTZ`. Esto elimina ambigüedades por la zona horaria local del sistema operativo del desarrollador (Windows/Linux/macOS).
2. **Núcleo agnóstico al reloj físico (`Reloj` + `TID251`):** Ningún caso de uso en `src/backend/src/core/` ni consulta SQL en `adapters/out/persistence/` consulta `datetime.now()`, `time.time()` ni `NOW()` de PostgreSQL (reforzado estáticamente con `ruff` `TID251` en [`src/backend/pyproject.toml`](../../src/backend/pyproject.toml)). Toda comparación temporal recibe el instante `ahora` (UTC consciente de zona horaria) desde `RelojSistema` o `RelojControlable` según `RELOJ_MODO`.
3. **Conversión `America/Bogota` exclusivamente en las fronteras:** Solo los adaptadores HTTP (`AdaptadorWebOrganizador`, `AdaptadorWebComprador`, `AdaptadorDemoReloj`), la SPA en el navegador y la utilidad de carga [`src/scripts/datos_demo.py`](../../src/scripts/datos_demo.py) (`_fecha_bogota_a_utc`) traducen fechas entre `America/Bogota` y `UTC`, preservando coherencia total en la persistencia y determinismo en `validacion.md`.

### 3.2 Intercambio de proveedores y adaptadores vía `.env` (`RT-02`, `EAC-02`, `ADR-004`)

Para cumplir `OB-03`, `RT-02` y `EAC-02` (sustituir pasarela de pago o servicio de mensajería en menos de 1 día hábil con **0 modificaciones en `src/backend/src/core/`** en el historial de Git):

* **Archivo `.env` externo al código:** `.env` (ignorado por Git, documentado en `.env.example`) suministra la selección de adaptadores (`RELOJ_MODO`, y al integrarse `CU-05`–`CU-10`: `SIA_PROVEEDOR`, `PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR` y banderas de simulación).
* **Ensamblado único en el *Composition Root* (`bootstrap.py`):** Al iniciar el proceso `FastAPI / Uvicorn`, `cargar_variables_entorno()` lee `.env` (o `ENV_FILE`) sin pisar variables ya inyectadas por el entorno de despliegue (Docker/CI/servidor), y `construir_dependencias()` inyecta la implementación elegida detrás de `Reloj`, `ServicioSIA`, `PasarelaPago` y `ServicioMensajeria`.
* **Trade-off aceptado (`DT-05`):** Cambiar de proveedor o modo de reloj exige reiniciar el proceso backend para releer la configuración, decisión explícitamente aceptada en `ADR-004` y [`docs/arquitectura.md#9-riesgos-y-deuda-técnica`](../arquitectura.md#9-riesgos-y-deuda-técnica) al operar en ventana de mantenimiento (`EAC-02`).

### 3.3 Decisiones de persistencia y stack en el despliegue (`ADR-002`, `ADR-007`, `DT-03`)

* **PostgreSQL 16 contenerizado (`ADR-002`):** Ejecutar `postgres:16-alpine` en Docker Compose con `healthcheck` (`pg_isready`), volumen nombrado `postgres_data` y migraciones montadas como `:ro` ofrece un motor ACID real e idéntico entre los 4 integrantes del equipo (`RT-07`), indispensable para validar contención concurrente real (`pg_advisory_xact_lock` y `SELECT ... FOR UPDATE`, `EAC-01`, `RI-02`) que SQLite no soportaría.
* **Host local para backend y frontend (`ADR-007`):** Correr `FastAPI / Uvicorn` (`:8000`) y `Vite` (`:5173`) directamente en el host local durante desarrollo e iteraciones de una semana acelera la recarga en caliente (`--reload` y HMR de Vite), facilita la ejecución de `lint-imports`, `ruff`, `mypy`, `vue-tsc` y los scripts de validación (`src/scripts/datos_demo.py`, scripts de concurrencia), y entrega respuestas locales `< 100 ms` (muy por debajo del límite de `< 2 s` de `EAC-06`).
* **Sin infraestructura adicional de colas (`DT-03`):** Coherente con [`02-procesos.md`](02-procesos.md#decisión-explícita-sobre-ausencia-de-broker-externo-dt-03), no existe un contenedor de broker (RabbitMQ/Kafka/Redis) en `docker-compose.yml`; la emisión QR (`CU-06` → `CU-08`) se ejecuta en fase post-*commit* dentro de `API de taquilla`.

### 3.4 Proyección a despliegue institucional / contenedorizado

Aunque el MVP opera de forma reproducible con frontend y backend en host local + PostgreSQL en Docker, la separación en contenedores y configuración externa por variables de entorno habilita una transición directa a un despliegue institucional en la Universidad de Caldas **sin alterar `src/backend/src/core/`**:

1. **Contenedorización completa y *reverse proxy* TLS:** Empaquetar `API de taquilla` en un contenedor `Python 3.12-slim` (ejecutando `uvicorn` / `gunicorn` sin `--reload` y con `RELOJ_MODO=sistema`, deshabilitando `/api/demo/reloj`) y compilar la SPA de `src/frontend/` con `npm run build` para servir sus activos estáticos detrás de un *reverse proxy* (`Nginx` / `Caddy` / balanceador institucional) que termine **HTTPS/TLS** en el puerto `443` y enrute `/api/*` hacia el backend interno.
2. **Base de datos administrada y respaldos:** Reemplazar el contenedor `taquilla-ucaldas-postgres` por una instancia PostgreSQL 16 institucional (conservando `TZ=UTC` / `PGTZ=UTC`), inyectando `DATABASE_URL` desde un gestor de secretos, con respaldos automatizados y ejecución controlada de migraciones SQL en despliegue.
3. **Proveedores reales sin tocar el núcleo:** Implementar los adaptadores productivos de `ServicioSIA` (SIA real UCaldas), `PasarelaPago` (pasarela comercial real + *webhook* HTTPS verificado con firma) y `ServicioMensajeria` (`SMTP` institucional o proveedor transaccional HTTPS), activándolos únicamente mediante variables de entorno en `bootstrap.py` (`RT-02`, `EAC-02`).

---

## 4. Comportamiento

### 4.1 Flujos de red y ejecución en el entorno reproducible

La cadena de ejecución completa recorre los cuatro niveles del diagrama [`04-fisica.puml`](../diagramas/04-fisica.puml):

1. **Navegador de Usuario → Host local (`Vite :5173` y `FastAPI / Uvicorn :8000`):**
   * El usuario (`Organizador`, `Comprador` o `Evaluador (Modo Demo)`) abre `http://localhost:5173` en su navegador y descarga la SPA `Aplicación web` desde `Vite Dev Server` (`0.0.0.0:5173`).
   * **Canal API por defecto (CORS directo):** Los clientes [`organizador.ts`](../../src/frontend/src/api/organizador.ts), [`comprador.ts`](../../src/frontend/src/api/comprador.ts) y [`demoReloj.ts`](../../src/frontend/src/api/demoReloj.ts) envían peticiones `HTTP / JSON` directamente desde el navegador hacia `http://localhost:8000` (`/api/organizador/...`, `/api/comprador/...` y, si `RELOJ_MODO=controlable`, `/api/demo/reloj`), autorizadas por `CORSMiddleware` mediante `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`.
   * **Canal API alternativo (proxy local de Vite):** Si se arranca el frontend con `VITE_API_BASE_URL=""`, las peticiones `/api/*` llegan a `Vite :5173` y el proxy configurado en [`src/frontend/vite.config.ts`](../../src/frontend/vite.config.ts) las reenvía a `http://localhost:8000` (`changeOrigin: true`).
2. **Host local (`FastAPI / Uvicorn :8000` y `src/scripts/datos_demo.py`) → Contenedor Docker `taquilla-ucaldas-postgres` (`:5432`):**
   * Al iniciar, `API de taquilla` lee `.env` en `bootstrap.py` y crea `ConexionPostgres(DATABASE_URL)` apuntando a `localhost:5432` (mapeado al puerto interno `5432` del contenedor `taquilla-ucaldas-postgres`).
   * Cada operación de lectura o escritura transaccional abre conexiones `TCP` mediante `psycopg` v3; las escrituras críticas fijan `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` en [`conexion.py`](../../src/backend/src/adapters/out/persistence/conexion.py) y operan sobre las tablas persistidas en el volumen `postgres_data`.
   * Por separado y bajo demanda, `src/scripts/datos_demo.py` lee `DATABASE_URL` desde `.env`, convierte las fechas de demostración a UTC y ejecuta `INSERT ... ON CONFLICT` idempotentes por `TCP :5432` contra el mismo contenedor.
   * En el primer arranque de un volumen vacío, el *entrypoint* de `postgres:16-alpine` ejecuta en orden lexicográfico los archivos montados en `/docker-entrypoint-initdb.d:ro` (`001` → `002` → `003` → `004` → `005`); si el volumen `postgres_data` ya existía, los scripts idempotentes se reaplican vía `docker compose exec -T postgres psql` según [`README.md`](../../README.md#cómo-ejecutar-el-proyecto).
3. **Host local (`FastAPI / Uvicorn :8000`) ↔ Entorno de proveedores externos / simulados vía `.env`:**
   * En el **MVP**, `bootstrap.py` resuelve en el arranque qué adaptadores simulados quedan activos dentro del proceso `API de taquilla`: `SIASimulado` (`SIA_PROVEEDOR=simulado`, `CU-05`), `PasarelaSimuladaA` o `PasarelaSimuladaB` (`PASARELA_PAGO=simulada_a|simulada_b`, `CU-06`) y `MensajeriaConsola` o `MensajeriaArchivo` (`MENSAJERIA_PROVEEDOR=consola|archivo`, `CU-07`/`CU-08`/`CU-10`, escribiendo a la salida estándar o a archivo local del host).
   * En las confirmaciones tardías (`CU-07`), el disparador de la pasarela simulada (o un *webhook* `HTTPS` en un despliegue real) invoca a `ReceptorConfirmacionPago` en el puerto `:8000` de `API de taquilla`.
   * Cuando se cambia una variable de `.env` (por ejemplo, `RELOJ_MODO=controlable`, `PASARELA_PAGO=simulada_b` o `MENSAJERIA_PROVEEDOR=archivo`), basta reiniciar el proceso `uvicorn` para activar la nueva configuración con `0` cambios en código del núcleo.

### 4.2 Mapeo 1:1 con la Vista de Procesos / Contenedores (`02-procesos`)

Cada actor, contenedor interno y sistema externo definido en [`02-procesos.md`](02-procesos.md) y [`02-procesos.puml`](../diagramas/02-procesos.puml) tiene una correspondencia exacta en esta Vista Física:

| Elemento en `02-procesos` (C4 Nivel 2) | Ubicación física en `04-fisica` (C4 Despliegue) | Puerto / Canal / Artefacto verificable |
| :--- | :--- | :--- |
| **`Organizador`**, **`Comprador`**, **`Evaluador (Modo Demo)`** | Operan desde el **Navegador de Usuario** (dispositivo cliente) | Interacción web sobre `http://localhost:5173` (`DemoRelojBar` solo si `RELOJ_MODO=controlable`). |
| **`Aplicación web`** *(Contenedor SPA Vue 3 + TS + Vite)* | Servida por **`Vite Dev Server (:5173)`** en el **Host local / servidor** y ejecutada en el **Navegador de Usuario** | `0.0.0.0:5173` (`src/frontend/vite.config.ts`), consumo API por CORS hacia `:8000` o proxy `/api`. |
| **`API de taquilla`** *(Contenedor Python 3.12+ / FastAPI + Uvicorn)* | Proceso **`FastAPI / Uvicorn (:8000)`** en el **Host local / servidor**, ensamblado por `bootstrap.py` con **`.env`** | `0.0.0.0:8000` (`BACKEND_HOST`, `BACKEND_PORT`, `CORS_ORIGINS`, `RELOJ_MODO`, `/docs`). |
| **`Script de datos demo`** *(Contenedor Python CLI)* | Proceso CLI **`src/scripts/datos_demo.py`** ejecutado bajo demanda en el **Host local / servidor** | Lee `.env` (`DATABASE_URL`) y conecta por `TCP :5432` vía `psycopg` v3. |
| **`PostgreSQL`** *(Contenedor Base de datos)* | Contenedor Docker **`taquilla-ucaldas-postgres`** (`postgres:16-alpine`) bajo **Docker Engine (`docker-compose.yml`)** | `${POSTGRES_PORT:-5432}:5432`, `TZ=UTC`, `PGTZ=UTC`, volumen `postgres_data` y montaje `./src/backend/db/migrations:/docker-entrypoint-initdb.d:ro`. |
| **`SIA`** *(Sistema externo simulado en MVP)* | **Entorno de proveedores externos / simulados vía `.env`** (`SIASimulado` en proceso en MVP; API institucional futura) | `SIA_PROVEEDOR=simulado`, `SIA_SIMULAR_FALLA` *(`CU-05`)*. |
| **`Pasarela de pago`** *(Sistema externo simulado en MVP)* | **Entorno de proveedores externos / simulados vía `.env`** (`PasarelaSimuladaA`/`B` en proceso en MVP; API/Webhook real futuro) | `PASARELA_PAGO=simulada_a\|simulada_b`, `PASARELA_ESTADO_DEFECTO`, `PASARELA_SIMULAR_FALLA` *(`CU-06`, `CU-07`, `CU-10`)*. |
| **`Servicio de mensajería`** *(Sistema externo simulado en MVP)* | **Entorno de proveedores externos / simulados vía `.env`** (`MensajeriaConsola`/`MensajeriaArchivo` en host en MVP; SMTP/API futuro) | `MENSAJERIA_PROVEEDOR=consola\|archivo`, `MENSAJERIA_ARCHIVO_RUTA`, `MENSAJERIA_SIMULAR_FALLA` *(`CU-07`, `CU-08`, `CU-10`)*. |

---

## 5. Vistas relacionadas

* **Contexto del sistema ([`../contexto.md`](../contexto.md) y [`../diagramas/contexto.puml`](../diagramas/contexto.puml)):** Define los actores (`Organizador`, `Comprador`, `Evaluador (Modo Demo)`) y sistemas externos (`SIA`, `Pasarela de pago`, `Servicio de mensajería`) preservados en esta vista de despliegue.
* **Vista Lógica ([`01-logica.md`](01-logica.md) y [`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)):** Detalla las entidades de dominio e invariantes de negocio que se persisten en las tablas del contenedor `taquilla-ucaldas-postgres` (migraciones `001`–`005`) y se validan en el proceso `API de taquilla`.
* **Vista de Procesos / Contenedores ([`02-procesos.md`](02-procesos.md) y [`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)):** Define los cuatro contenedores lógicos (`Aplicación web`, `API de taquilla`, `PostgreSQL`, `Script de datos demo`) y la ausencia intencional de broker externo (`DT-03`) mapeados 1:1 en esta Vista Física.
* **Vista de Desarrollo ([`03-desarrollo.md`](03-desarrollo.md) y [`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)):** Abre el interior del proceso `API de taquilla` (`src/backend/src/`), mostrando cómo `bootstrap.py` consume `.env` para cablear los adaptadores sobre los puertos de `core/` bajo verificación de `import-linter`, `ruff` (`TID251`) y `mypy --strict`.
* **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1) y `docs/diagramas/secuencias/`):** Ejercitan los recorridos `ESC-01` a `ESC-06` sobre esta topología, incluyendo concurrencia sobre `taquilla-ucaldas-postgres` (`EAC-01`), intercambio por `.env` (`EAC-02`) y control temporal con `RELOJ_MODO=controlable` (`EAC-03`).
