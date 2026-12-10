# Vista de Desarrollo (C4 - Nivel 3 y Vista de Usos)

## 1. Presentación principal

* **Diagrama:** [`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)
* **Propósito:** Descompone únicamente el contenedor **`API de taquilla`** (`src/backend/src/`) al **Nivel 3 del modelo C4 (Componentes)** bajo **Arquitectura Hexagonal (Puertos y Adaptadores)** (`ADR-001`), detallando sus paquetes, protocolos, casos de uso, adaptadores de entrada/salida, *Composition Root* (`bootstrap.py`) y la **Vista de Usos sin ciclos (DAG)** entre casos de uso. Conecta el modelo conceptual de [`01-logica.md`](01-logica.md) y la vista de contenedores de [`02-procesos.md`](02-procesos.md) con la estructura real del código fuente y las reglas de verificación estática de [`src/backend/pyproject.toml`](../../src/backend/pyproject.toml).
* **Público objetivo:** Equipo de desarrollo (`4` integrantes TSPi), Docente evaluador y mantenedores técnicos encargados de implementar nuevos adaptadores, revisar Pull Requests o auditar la regla de dependencia (`RI-01`, `EAC-02`).
* **Convenciones y capas del diagrama:**
  * **Frontera única C4 Nivel 3:** Solo se abre el contenedor **`API de taquilla`** (`src/backend/src/`). Los contenedores de Nivel 2 (`Aplicación web` en `src/frontend/`, `PostgreSQL`, `src/backend/db/migrations/` y `src/scripts/datos_demo.py`) pertenecen a [`02-procesos.md`](02-procesos.md) y [`04-fisica.md`](04-fisica.md).
  * **Capas hexagonales:** `config/` (*Composition Root*), `adapters/in_/` (`http/` y `scheduler/`), `core/ports/in_/`, `core/application/`, `core/domain/`, `core/ports/out/` y `adapters/out/` (`persistence/`, `clock/`, `sia/`, `payments/`, `messaging/`, `qr/`).
  * **Diferenciación visual por estado real en el repositorio:**
    * **Blanco / Azul (`[main]`):** Todos los componentes de `CU-01` a `CU-10` están implementados y verificados en la rama `main` para la entrega `v1.0`.
  * **Relaciones:** `-->` indica dependencia de uso (siempre hacia adentro hacia puertos o dominio), `..|>` indica implementación de un `typing.Protocol` y `..>` indica ensamblado desde `bootstrap.py` o mapeo de entidades desde adaptadores de salida.

---

## 2. Catálogo de elementos

> **Fidelidad al estado real en `main` (`v1.0`):** En la rama `main` están implementados de principio a fin los 10 casos de uso (`CU-01` a `CU-10`), incluyendo todo el núcleo hexagonal (`core/`), los adaptadores de entrada HTTP y temporal (`adapters/in_/`), los adaptadores de salida (`adapters/out/`), el *Composition Root* (`bootstrap.py`), las 5 migraciones SQL (`src/backend/db/migrations/001`–`005`) y los dos módulos web en Vue 3 (`src/frontend/src/`).

### 2.1 Composición y Adaptadores de Entrada (`config/` y `adapters/in_/`)

| Componente / Paquete | Capa hexagonal | Archivo(s) en el repo | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **`bootstrap.py`** (`ConfiguracionAplicacion`, `ContenedorAplicacion`, `construir_dependencias()`, `crear_aplicacion()`, `ejecutar_servidor()`, `_RegistroPasarelasPagoEnMemoria`) | Composición (`config/`) | [`src/backend/src/config/bootstrap.py`](../../src/backend/src/config/bootstrap.py) | **Implementado en `main`** (`CU-01`–`CU-10`) | *Composition Root* que carga `.env` (`DATABASE_URL`, `BACKEND_HOST`, `BACKEND_PORT`, `CORS_ORIGINS`, `RELOJ_MODO`, `EXPIRACION_INTERVALO_SEGUNDOS`, `SIA_PROVEEDOR`, `SIA_SIMULAR_FALLA`, `PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`, `MENSAJERIA_ARCHIVO_RUTA`, `MENSAJERIA_SIMULAR_FALLA`), instancia adaptadores, casos de uso, `PlanificadorExpiracion` (si `RELOJ_MODO=sistema`) y monta los *routers* FastAPI. |
| **`AdaptadorWebOrganizador`** + DTOs Pydantic | Entrada HTTP (`adapters/in_/http/`) | [`adaptador_web_organizador.py`](../../src/backend/src/adapters/in_/http/adaptador_web_organizador.py), [`esquemas_organizador.py`](../../src/backend/src/adapters/in_/http/esquemas_organizador.py) | **Implementado en `main`** (`CU-01`, `CU-02`, `CU-10`) | Expone `/api/organizador/...` (`X-Organizador-Id`), convierte fechas `America/Bogota` ↔ UTC, valida DTOs Pydantic e invoca `RegistrarEventoPort`, `PublicarEventoPort` y `CancelarEventoPort`. |
| **`AdaptadorWebComprador`** + DTOs Pydantic | Entrada HTTP (`adapters/in_/http/`) | [`adaptador_web_comprador.py`](../../src/backend/src/adapters/in_/http/adaptador_web_comprador.py), [`esquemas_comprador.py`](../../src/backend/src/adapters/in_/http/esquemas_comprador.py) | **Implementado en `main`** (`CU-03`, `CU-04`, `CU-06`) | Expone `/api/comprador/...` sin contraseñas sobre `ConsultarCarteleraPort`, `CrearReservaPort` y `ProcesarPagoPort`. Omite campos internos como `organizador_id` y `aforo` total. |
| **`AdaptadorDemoReloj`** + **`ControlTiempoDemo`** + **`errores_http.py`** | Entrada HTTP (`adapters/in_/http/`) | [`adaptador_demo_reloj.py`](../../src/backend/src/adapters/in_/http/adaptador_demo_reloj.py), [`esquemas_demo_reloj.py`](../../src/backend/src/adapters/in_/http/esquemas_demo_reloj.py), [`control_tiempo_demo.py`](../../src/backend/src/adapters/in_/http/control_tiempo_demo.py), [`errores_http.py`](../../src/backend/src/adapters/in_/http/errores_http.py) | **Implementado en `main`** (`CU-03`, `CU-09`) | Monta `/api/demo/reloj` únicamente cuando `RELOJ_MODO=controlable` (`ADR-003`), define el protocolo local `ControlTiempoDemo` fuera de `core/` con callback `al_cambiar_tiempo=liberar_reservas.ejecutar` para `CU-09`, y mapea excepciones de dominio a códigos HTTP (`RutaConMapeoErrores`). |
| **`ReceptorConfirmacionPago`** | Entrada HTTP (`adapters/in_/http/`) | [`receptor_confirmacion_pago.py`](../../src/backend/src/adapters/in_/http/receptor_confirmacion_pago.py), [`esquemas_pagos.py`](../../src/backend/src/adapters/in_/http/esquemas_pagos.py) | **Implementado en `main`** (`CU-07`, `ADR-005`) | Adaptador de entrada `Webhook / HTTPS` (`crear_router_confirmacion_pago`) para recibir notificaciones asíncronas tardías de la pasarela e invocar `ProcesarConfirmacionTardiaPort`. |
| **`PlanificadorExpiracion`** | Entrada Temporal (`adapters/in_/scheduler/`) | [`planificador_expiracion.py`](../../src/backend/src/adapters/in_/scheduler/planificador_expiracion.py) | **Implementado en `main`** (`CU-09`, `ADR-003`) | Disparador periódico en segundo plano activo en `lifespan` de FastAPI cuando `RELOJ_MODO=sistema` para invocar `LiberarReservasYCerrarVentasPort`. |

### 2.2 Núcleo Hexagonal Puro (`core/` — Python 3.12+ stdlib pura)

| Componente / Paquete | Capa hexagonal | Archivo(s) en el repo | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **`domain/`** (`Organizador`, `Evento`, `EstadoEvento`, `Localidad`, `Comprador`, `EstadoVinculacionSIA`, `Reserva`, `EstadoReserva`, `Pago`, `EstadoPago`, `Boleta`, `CodigoQR`, `excepciones`) | Dominio (`core/domain/`) | [`src/backend/src/core/domain/`](../../src/backend/src/core/domain/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-10`) | Modela entidades, enumeraciones, objetos de valor (`EstadoVinculacionSIA` con redondeo bancario `ROUND_HALF_EVEN`, `CodigoQR`), máquina de estados explícita de `Pago` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`), constantes de negocio (`MAX_BOLETAS_POR_RESERVA`, `MAX_BOLETAS_COMPRADOR_EVENTO`, `MINUTOS_VIGENCIA_RESERVA`), invariantes (`RN-01`) y excepciones puras de dominio sin dependencias externas. |
| **`ports/in_/`** (`RegistrarEventoPort`, `PublicarEventoPort`, `ConsultarCarteleraPort`, `CrearReservaPort`, `ConsultarDescuentoSIAPort`, `ProcesarPagoPort`, `ProcesarConfirmacionTardiaPort`, `EmitirYEntregarBoletasPort`, `LiberarReservasYCerrarVentasPort`, `CancelarEventoPort`) | Puertos de Entrada (`core/ports/in_/`) | [`src/backend/src/core/ports/in_/`](../../src/backend/src/core/ports/in_/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-10`) | Contratos `typing.Protocol` junto con sus comandos y proyecciones puras para los 10 casos de uso. |
| **`application/`** (`RegistrarEvento`, `PublicarEvento`, `ConsultarCartelera`, `CrearReserva`, `ConsultarDescuentoSIA`, `ProcesarPago`, `ProcesarConfirmacionTardia`, `EmitirYEntregarBoletas`, `LiberarReservasYCerrarVentas`, `CancelarEvento`) | Aplicación (`core/application/`) | [`src/backend/src/core/application/`](../../src/backend/src/core/application/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-10`) | Casos de uso puros que implementan los puertos de entrada, validan reglas temporales vía `Reloj` y coordinan transacciones ACID vía `GestorTransacciones`. `CrearReserva` delega tarifa diferencial a `ConsultarDescuentoSIAPort`, y `ProcesarPago` / `ProcesarConfirmacionTardia` delegan la emisión post-*commit* a `EmitirYEntregarBoletasPort`. |
| **`ports/out/`** (`RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas`, `RepositorioPagos`, `RegistroBitacoraCompensacion`, `ConsultorBoletasReserva`, `GestorTransacciones`, `Reloj`, `ServicioSIA`, `PasarelaPago`, `RegistroPasarelasPago`, `ServicioMensajeria`, `GeneradorCodigoSeguro`, `GeneradorQR` y sub-protocolos segregados por CU) | Puertos de Salida (`core/ports/out/`) | [`src/backend/src/core/ports/out/`](../../src/backend/src/core/ports/out/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-10`) | Interfaces `typing.Protocol` hacia persistencia transaccional (incluyendo `bloquear_comprador_evento` y `RegistroBitacoraCompensacion`), abstracción temporal UTC (`ahora() -> datetime`) y contratos agnósticos al proveedor externo con tipos propios del dominio (`EstadoVinculacionSIA`, `SolicitudCobro`, `ResultadoPago`, `CodigoQR`, y entidades `Comprador`, `Evento`, `Localidad`, `Boleta`, `Pago`). |

### 2.3 Adaptadores de Salida (`adapters/out/`)

| Componente / Paquete | Capa hexagonal | Archivo(s) en el repo | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **`ConexionPostgres`**, **`GestorTransaccionesPostgres`**, **`RepositorioEventosPostgres`**, **`RepositorioReservasPostgres`**, **`RepositorioBoletasPostgres`**, **`RepositorioPagosPostgres`**, **`RegistroBitacoraCompensacionPostgres`** | Salida Persistencia (`adapters/out/persistence/`) | [`src/backend/src/adapters/out/persistence/`](../../src/backend/src/adapters/out/persistence/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-10`) | Implementan persistencia relacional con `psycopg` v3 y SQL explícito parametrizado; gestionan conexión compartida por `ContextVar`, `READ COMMITTED`, `pg_advisory_xact_lock` sobre `(evento_id, documento)`, `SELECT ... FOR UPDATE`, índices parciales de pagos (`uq_pago_pendiente_reserva`, `uq_pago_aprobado_reserva`) y bitácora de compensaciones (`005_cu07_bitacora_compensaciones.sql`, `ADR-002`). |
| **`RelojSistema`**, **`RelojControlable`** | Salida Tiempo (`adapters/out/clock/`) | [`reloj_sistema.py`](../../src/backend/src/adapters/out/clock/reloj_sistema.py), [`reloj_controlable.py`](../../src/backend/src/adapters/out/clock/reloj_controlable.py) | **Implementado en `main`** (`CU-03`, `CU-09`) | Implementan `Reloj` en UTC (`RELOJ_MODO=sistema|controlable`). `RelojControlable` usa `threading.Lock` y satisface estructuralmente a `ControlTiempoDemo` sin importar `adapters/in_/`. |
| **`SIASimulado`** | Salida SIA (`adapters/out/sia/`) | [`sia_simulado.py`](../../src/backend/src/adapters/out/sia/sia_simulado.py) | **Implementado en `main`** (`CU-05`) | Implementa `ServicioSIA` (`SIA_PROVEEDOR=simulado`) con vinculaciones de prueba y bandera `SIA_SIMULAR_FALLA`. |
| **`PasarelaSimuladaA`**, **`PasarelaSimuladaB`** (+ `_reglas_simulacion.py`) | Salida Pagos (`adapters/out/payments/`) | [`pasarela_simulada_a.py`](../../src/backend/src/adapters/out/payments/pasarela_simulada_a.py), [`pasarela_simulada_b.py`](../../src/backend/src/adapters/out/payments/pasarela_simulada_b.py) | **Implementado en `main`** (`CU-06`, `CU-07`, `CU-10`) | Dos implementaciones intercambiables de `PasarelaPago` (`PASARELA_PAGO=simulada_a|simulada_b`, `ADR-004`) para validar `EAC-02` sin tocar `core/`. |
| **`MensajeriaConsola`**, **`MensajeriaArchivo`** | Salida Mensajería (`adapters/out/messaging/`) | [`mensajeria_consola.py`](../../src/backend/src/adapters/out/messaging/mensajeria_consola.py), [`mensajeria_archivo.py`](../../src/backend/src/adapters/out/messaging/mensajeria_archivo.py) | **Implementado en `main`** (`CU-07`, `CU-08`, `CU-10`) | Dos implementaciones intercambiables de `ServicioMensajeria` (`MENSAJERIA_PROVEEDOR=consola|archivo`) para entrega de boletas y avisos de reembolso/cancelación. |
| **`GeneradorCodigoCSPRNG`**, **`GeneradorQRLibreria`** | Salida Seguridad y QR (`adapters/out/qr/`) | [`generador_codigo_csprng.py`](../../src/backend/src/adapters/out/qr/generador_codigo_csprng.py), [`generador_qr_libreria.py`](../../src/backend/src/adapters/out/qr/generador_qr_libreria.py) | **Implementado en `main`** (`CU-08`) | Implementan `GeneradorCodigoSeguro` (`secrets`, ≥ 128 bits no consecutivos) y `GeneradorQR` (`qrcode` PNG/SVG Base64). |

### 2.4 Nota complementaria: Estructura modular del Frontend (`src/frontend/src/`)

Aunque el diagrama C4 Nivel 3 ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) abre exclusivamente el contenedor **`API de taquilla`**, la plataforma entrega dos módulos web en Vue 3 + TypeScript + Vite sobre el mismo núcleo (`RT-06`, `ADR-007`), estructurados dentro de [`src/frontend/src/`](../../src/frontend/src/router/index.ts):

* **Enrutamiento (`src/frontend/src/router/index.ts`):** Separa rutas de administración (`/organizador`, `/organizador/eventos/:eventoId`) y rutas públicas de comprador (`/cartelera`, `/cartelera/:eventoId` con `meta: { mostrarRelojDemo: true }`).
* **Clientes API (`src/frontend/src/api/`):** [`organizador.ts`](../../src/frontend/src/api/organizador.ts), [`comprador.ts`](../../src/frontend/src/api/comprador.ts) y [`demoReloj.ts`](../../src/frontend/src/api/demoReloj.ts) consumen los contratos REST/OpenAPI de `AdaptadorWebOrganizador`, `AdaptadorWebComprador` y `AdaptadorDemoReloj` sin duplicar invariantes del núcleo.
* **Módulo Organizador (`src/frontend/src/modules/organizador/`):** Implementado en `main` para `CU-01`, `CU-02` y `CU-10` mediante [`store.ts`](../../src/frontend/src/modules/organizador/store.ts) (`useOrganizadorStore`), `OrganizadorEventosView.vue`, `EventoDetalleView.vue` y `components/LocalidadForm.vue`.
* **Módulo Comprador (`src/frontend/src/modules/comprador/`):** Implementado en `main` para `CU-03`, `CU-04`, `CU-05`, `CU-06`, `CU-08` y modo demo mediante [`store.ts`](../../src/frontend/src/modules/comprador/store.ts) (`useCompradorStore`), `CarteleraView.vue`, `EventoPublicoDetalleView.vue` y los componentes `DemoRelojBar.vue`, `ReservaForm.vue`, `ReservaConfirmadaPanel.vue`, `PagoReservaPanel.vue` y `BoletasEmitidasPanel.vue`.

---

## 3. Justificación

### 3.1 Alineación con Drivers y ADRs

| Driver / ADR | Justificación en la Vista de Desarrollo |
| :--- | :--- |
| **`RT-01`, `PA-01`, `RI-01`, `ADR-001` (Arquitectura Hexagonal y núcleo puro)** | Separa estrictamente `src/backend/src/core/` (`domain/`, `ports/in_/`, `ports/out/`, `application/`) de `adapters/` y `config/`. Las entidades y casos de uso dependen únicamente de la librería estándar de Python (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `uuid`), mitigando `RI-01` al impedir importaciones de FastAPI, Pydantic o `psycopg` en `core/`. |
| **`RT-02`, `PA-05`, `EAC-02`, `ADR-004` (Intercambiabilidad por configuración)** | Todo proveedor externo (`PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`) se define tras un puerto en `core/ports/out/` con tipos propios del dominio (`SolicitudCobro`, `ResultadoPago`, `EstadoVinculacionSIA`, `Comprador`, `Evento`, `Localidad`, `Boleta`, `Pago`). `bootstrap.py` resuelve la implementación activa mediante variables de entorno (`.env`), permitiendo sustituir proveedores agregando un adaptador y editando configuración con **0 cambios en `core/`** en el historial de Git. |
| **`RT-05`, `ADR-003` (Tiempo como puerto)** | `Reloj` (`core/ports/out/reloj.py`) abstrae `ahora() -> datetime` en UTC para `RelojSistema` y `RelojControlable`. El protocolo `ControlTiempoDemo` se mantiene en `adapters/in_/http/` para que el núcleo ignore la existencia de controles de demostración (`/api/demo/reloj`). |
| **`RT-06`, `ADR-007` (Dos módulos web sobre el mismo núcleo)** | `AdaptadorWebOrganizador` y `AdaptadorWebComprador` son adaptadores simétricos en `adapters/in_/http/` que convergen en los puertos de `core/ports/in_/`, garantizando que las reglas de `RN-01` no se dupliquen ni en controladores FastAPI ni en los *stores* de Vue 3. |
| **`ADR-002`, `ADR-005`, `ADR-006` (Transacciones, pagos y seguridad QR)** | Encapsula `pg_advisory_xact_lock`, `SELECT ... FOR UPDATE` y los índices parciales de pagos en `adapters/out/persistence/` tras `GestorTransacciones` y los repositorios; mantiene la máquina de estados de `Pago` en `core/domain/` y aísla `secrets` y `qrcode` tras `GeneradorCodigoSeguro` y `GeneradorQR`. |

### 3.2 Verificación estática automática (`src/backend/pyproject.toml`)

El cumplimiento de las fronteras hexagonales no depende solo de revisión manual: [`src/backend/pyproject.toml`](../../src/backend/pyproject.toml) aplica tres herramientas estáticas (`ADR-001`, `ADR-003`, `ADR-007`):

1. **Contratos de `import-linter` (`root_package = "src"`, `include_external_packages = true`):**
   * **Contrato 1 (*Regla de dependencia hexagonal*):** `src.core` tiene prohibido importar `src.**` (fuera de su propio submódulo permitido), `fastapi`, `uvicorn`, `pydantic`, `starlette`, `psycopg`, `qrcode`, `dotenv` y `anyio`.
   * **Contrato 2 (*Aislamiento interno de `domain/`*):** `src.core.domain` tiene prohibido importar `src.core.ports` y `src.core.application`.
   * **Contrato 3 (*Aislamiento interno de `ports/`*):** `src.core.ports` tiene prohibido importar `src.core.application`.
2. **`ruff` con regla `TID251` (`flake8-tidy-imports.banned-api`):** Prohíbe explícitamente dentro de `src/core/**/*.py` las llamadas `datetime.datetime.now`, `datetime.datetime.utcnow`, `time.time` y `time.monotonic`, forzando el uso del puerto `Reloj.ahora()` (`ADR-003`). La regla se ignora fuera de `src/core/` para permitir que `RelojSistema` y `RelojControlable` consulten la hora del sistema.
3. **`mypy --strict`:** Verifica tipado estático estricto (`python_version = "3.12"`, `disallow_any_generics = true`, `warn_return_any = true`, `warn_unreachable = true`) sobre `src`, validando la conformidad estructural de todos los adaptadores frente a los `typing.Protocol` de `core/ports/`.

### 3.3 Vista de Usos sin ciclos (DAG)

Cuando un caso de uso necesita colaborar con otro dentro del núcleo, el diseño impone dos reglas para formar un **Grafo Acíclico Dirigido (DAG)**:

1. **Acoplamiento exclusivo vía `core/ports/in_/`:** Ningún caso de uso importa la clase concreta de otro caso de uso; la dependencia apunta únicamente hacia el puerto de entrada (`typing.Protocol`), lo que respeta el Contrato 3 de `import-linter` (`ports` no importa `application`).
2. **Nodos sumidero sin dependencias de regreso:** Solo existen tres aristas dirigidas permitidas en la capa de aplicación:
   * `CrearReserva (CU-04)` $\rightarrow$ `ConsultarDescuentoSIAPort (CU-05)`
   * `ProcesarPago (CU-06)` $\rightarrow$ `EmitirYEntregarBoletasPort (CU-08)`
   * `ProcesarConfirmacionTardia (CU-07)` $\rightarrow$ `EmitirYEntregarBoletasPort (CU-08)`

Tanto `ConsultarDescuentoSIA` (`CU-05`) como `EmitirYEntregarBoletas` (`CU-08`) dependen únicamente de `core/domain/` y `core/ports/out/` (`ServicioSIA`, `RepositorioBoletas`, `GeneradorCodigoSeguro`, `GeneradorQR`, `ServicioMensajeria`), sin invocar ningún puerto de entrada. Por construcción, no existen ciclos de uso ni ciclos de importación en `core/application/`.

---

## 4. Comportamiento

### 4.1 Regla de dependencia estricta hacia adentro

* Todas las flechas que cruzan la frontera de `core/` apuntan **hacia adentro**:
  * `adapters/in_/http/` y `adapters/in_/scheduler/` dependen únicamente de `core/ports/in_/` (y `errores_http.py` mapea excepciones de `core/domain/excepciones.py`).
  * `adapters/out/` implementa los `typing.Protocol` de `core/ports/out/` y mapea entidades/excepciones de `core/domain/`.
  * `RelojControlable` (`adapters/out/clock/`) cumple estructuralmente con `ControlTiempoDemo` (`adapters/in_/http/`) sin importarlo; es `bootstrap.py` quien asigna la misma instancia como `Reloj` al núcleo y como `ControlTiempoDemo` al router `/api/demo/reloj`.
  * `core/domain/` no conoce casos de uso ni puertos, y `core/application/` solo orquesta entidades de `domain/`, puertos de salida (`ports/out/`) y, cuando aplica, puertos de entrada aguas abajo en el DAG.

### 4.2 Flujo de inyección desde `bootstrap.py`

1. Al arrancar, `ejecutar_servidor()` o `crear_aplicacion()` llama a `ConfiguracionAplicacion.desde_entorno()`, que carga variables desde `.env` mediante `cargar_variables_entorno()` sin sobrescribir variables ya presentes en el proceso.
2. `construir_dependencias()` evalúa `RELOJ_MODO` (`sistema` o `controlable`): si es `controlable`, crea una sola instancia de `RelojControlable` y la expone tanto como `Reloj` como `ControlTiempoDemo`; de lo contrario, instancia `RelojSistema` y deja `control_tiempo_demo = None` y arranca `PlanificadorExpiracion` en el `lifespan`.
3. Instancia `ConexionPostgres(DATABASE_URL)`, los repositorios PostgreSQL `GestorTransaccionesPostgres`, `RegistroBitacoraCompensacionPostgres`, `SIASimulado`, el registro de pasarelas (`simulada_a`/`simulada_b`, activa según `PASARELA_PAGO`), `MensajeriaConsola`/`Archivo` (`MENSAJERIA_PROVEEDOR`), `GeneradorCodigoCSPRNG` y `GeneradorQRLibreria`.
4. Instancia cada caso de uso inyectándole únicamente sus puertos requeridos y los conecta en los *routers* FastAPI (`crear_router_organizador`, `crear_router_comprador`, `crear_router_confirmacion_pago` y, solo si `control_tiempo_demo is not None`, `crear_router_demo_reloj`).

### 4.3 Orquestación acíclica y manejo post-*commit* de `EmitirYEntregarBoletasPort`

* **Orquestación dentro de transacción (`CU-04` $\rightarrow$ `CU-05`):** `CrearReserva` abre la transacción en `GestorTransacciones` adquiriendo `pg_advisory_xact_lock` sobre `(evento_id, documento)` y `SELECT ... FOR UPDATE` sobre `localidades`, verifica si el beneficio SIA ya está ocupado en el evento e invoca `ConsultarDescuentoSIAPort` antes de persistir la `Reserva` con el monto definitivo en COP ([`specs/005-aplicar-descuento-sia/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md)).
* **Frontera financiera vs. emisión post-*commit* (`CU-06`/`CU-07` $\rightarrow$ `CU-08`):** Conforme a `ADR-005`, `ADR-006` y [`specs/006-procesar-pago/plan.md`](../../specs/006-procesar-pago/plan.md), `ProcesarPago` (y `ProcesarConfirmacionTardia` en `CU-07`) ejecuta dentro de `GestorTransacciones` únicamente el bloqueo de la reserva, la llamada a `PasarelaPago`, el registro del `Pago` y la transición de la `Reserva` a `confirmada`, cerrando el **`COMMIT` antes de emitir boletas**.
* **Aislamiento de fallas post-*commit* (`DT-03`):** Una vez confirmado el `COMMIT` financiero (o la confirmación de una reserva gratuita de `0 COP`), el caso de uso invoca `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, pago_o_none, comprador)` **fuera de la transacción**. Si la generación QR o `ServicioMensajeria` fallan, el cobro aprobado **no sufre *rollback*** y se retorna la confirmación junto con una `advertencia_emision` controlada. `bootstrap.py` inyecta `EmitirYEntregarBoletas` (`CU-08`) en ambos casos de uso.

---

## 5. Vistas relacionadas

* **Contexto del sistema ([`../contexto.md`](../contexto.md) y [`../diagramas/contexto.puml`](../diagramas/contexto.puml)):** Delimita como caja negra la frontera externa (`Organizador`, `Comprador`, `Evaluador (Modo Demo)`, `SIA`, `Pasarela de pago` y `Servicio de mensajería`) que los adaptadores de `API de taquilla` traducen hacia `core/ports/`.
* **Vista Lógica ([`01-logica.md`](01-logica.md) y [`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)):** Define el modelo conceptual del dominio y las invariantes que materializan `src/backend/src/core/domain/` y los casos de uso de `src/backend/src/core/application/`.
* **Vista de Procesos / Contenedores ([`02-procesos.md`](02-procesos.md) y [`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)):** Sitúa al contenedor `API de taquilla` junto a `Aplicación web`, `PostgreSQL` y `Script de datos demo` en Nivel 2.
* **Vista Física / Despliegue ([`04-fisica.md`](04-fisica.md) y [`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)):** Documenta el despliegue local de `src/backend/` y `src/frontend/`, el contenedor Docker de PostgreSQL 16 y la configuración completa mediante `.env`.
* **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1) y `docs/diagramas/secuencias/`):** Detallan los flujos dinámicos (`ESC-01` a `ESC-06`) que recorren los puertos de entrada y salida aquí catalogados.
