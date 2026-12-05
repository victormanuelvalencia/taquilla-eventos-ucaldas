# Vista de Desarrollo (C4 - Nivel 3 y Vista de Usos)

## 1. Presentación principal

* **Diagrama:** [`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)
* **Propósito:** Descompone únicamente el contenedor **`API de taquilla`** (`src/backend/src/`) al **Nivel 3 del modelo C4 (Componentes)** bajo **Arquitectura Hexagonal (Puertos y Adaptadores)** (`ADR-001`), detallando sus paquetes, protocolos, casos de uso, adaptadores de entrada/salida, *Composition Root* (`bootstrap.py`) y la **Vista de Usos sin ciclos (DAG)** entre casos de uso. Conecta el modelo conceptual de [`01-logica.md`](01-logica.md) y la vista de contenedores de [`02-procesos.md`](02-procesos.md) con la estructura real del código fuente y las reglas de verificación estática de [`src/backend/pyproject.toml`](../../src/backend/pyproject.toml).
* **Público objetivo:** Equipo de desarrollo (`4` integrantes TSPi), Docente evaluador y mantenedores técnicos encargados de implementar nuevos adaptadores, revisar Pull Requests o auditar la regla de dependencia (`RI-01`, `EAC-02`).
* **Convenciones y capas del diagrama:**
  * **Frontera única C4 Nivel 3:** Solo se abre el contenedor **`API de taquilla`** (`src/backend/src/`). Los contenedores de Nivel 2 (`Aplicación web` en `src/frontend/`, `PostgreSQL`, `src/backend/db/migrations/` y `src/scripts/datos_demo.py`) pertenecen a [`02-procesos.md`](02-procesos.md) y [`04-fisica.md`](04-fisica.md).
  * **Capas hexagonales:** `config/` (*Composition Root*), `adapters/in_/` (`http/` y `scheduler/`), `core/ports/in_/`, `core/application/`, `core/domain/`, `core/ports/out/` y `adapters/out/` (`persistence/`, `clock/`, `sia/`, `payments/`, `messaging/`, `qr/`).
  * **Diferenciación visual por estado real en el repositorio:**
    * **Blanco / Azul (`[main]`):** Componentes implementados y verificados en la rama `main`.
    * **Ámbar (`[specs/005–006 / en curso]`):** Elementos en curso (`CU-04-T04`) o especificados en `specs/005` y `specs/006`, aún sin integrar en `main`.
    * **Gris (`[proyectado]`):** Elementos definidos en [`drivers.md`](../drivers.md) y [`ADR-001`–`ADR-007`](../adr/) para `CU-07` a `CU-10` (aún sin carpeta en `specs/`).
  * **Relaciones:** `-->` indica dependencia de uso (siempre hacia adentro hacia puertos o dominio), `..|>` indica implementación de un `typing.Protocol` y `..>` indica ensamblado desde `bootstrap.py` o mapeo de entidades desde adaptadores de salida.

---

## 2. Catálogo de elementos

> **Fidelidad al estado real en `main`:** En la rama `main` están implementados de principio a fin `CU-01` a `CU-03`, además del dominio, puertos, caso de uso `CrearReserva` y persistencia transaccional de `CU-04` (`T01`–`T03`). Los artefactos HTTP/web de `CU-04` (`T04`–`T06`), `CU-05` (`specs/005`), `CU-06` (`specs/006`) y `CU-07`–`CU-10` permanecen en curso, especificados o proyectados.

### 2.1 Composición y Adaptadores de Entrada (`config/` y `adapters/in_/`)

| Componente / Paquete | Capa hexagonal | Archivo(s) en el repo | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **`bootstrap.py`** (`ConfiguracionAplicacion`, `ContenedorAplicacion`, `construir_dependencias()`, `crear_aplicacion()`, `ejecutar_servidor()`) | Composición (`config/`) | [`src/backend/src/config/bootstrap.py`](../../src/backend/src/config/bootstrap.py) | **Implementado en `main`** *(cableado `CU-04`–`CU-10` en curso/proyectado)* | *Composition Root* que carga `.env` (`DATABASE_URL`, `BACKEND_HOST`, `BACKEND_PORT`, `CORS_ORIGINS`, `RELOJ_MODO`), instancia `RelojSistema`/`RelojControlable`, repositorios PostgreSQL y casos de uso, y monta los *routers* FastAPI. En `CU-05`–`CU-10` seleccionará `SIA_PROVEEDOR`, `PASARELA_PAGO` y `MENSAJERIA_PROVEEDOR`. |
| **`AdaptadorWebOrganizador`** + DTOs Pydantic | Entrada HTTP (`adapters/in_/http/`) | [`adaptador_web_organizador.py`](../../src/backend/src/adapters/in_/http/adaptador_web_organizador.py), [`esquemas_organizador.py`](../../src/backend/src/adapters/in_/http/esquemas_organizador.py) | **Implementado en `main`** (`CU-01`, `CU-02`; `CU-10` proyectado) | Expone `/api/organizador/...` (`X-Organizador-Id`), convierte fechas `America/Bogota` ↔ UTC, valida DTOs Pydantic e invoca `RegistrarEventoPort` y `PublicarEventoPort` (y `CancelarEventoPort` en `CU-10`). |
| **`AdaptadorWebComprador`** + DTOs Pydantic | Entrada HTTP (`adapters/in_/http/`) | [`adaptador_web_comprador.py`](../../src/backend/src/adapters/in_/http/adaptador_web_comprador.py), [`esquemas_comprador.py`](../../src/backend/src/adapters/in_/http/esquemas_comprador.py) | **Implementado en `main`** para `CU-03` (`CU-04-T04` en curso; `CU-06` en `specs/006`) | Expone `/api/comprador/...` sin contraseñas sobre `ConsultarCarteleraPort` (y en curso/proyectado sobre `CrearReservaPort` y `ProcesarPagoPort`). Omite campos internos como `organizador_id` y `aforo` total. |
| **`AdaptadorDemoReloj`** + **`ControlTiempoDemo`** + **`errores_http.py`** | Entrada HTTP (`adapters/in_/http/`) | [`adaptador_demo_reloj.py`](../../src/backend/src/adapters/in_/http/adaptador_demo_reloj.py), [`control_tiempo_demo.py`](../../src/backend/src/adapters/in_/http/control_tiempo_demo.py), [`errores_http.py`](../../src/backend/src/adapters/in_/http/errores_http.py) | **Implementado en `main`** *(disparo `CU-09` proyectado)* | Monta `/api/demo/reloj` únicamente cuando `RELOJ_MODO=controlable` (`ADR-003`), define el protocolo local `ControlTiempoDemo` fuera de `core/` con callback `al_cambiar_tiempo` para `CU-09`, y mapea excepciones de dominio a códigos HTTP (`RutaConMapeoErrores`). |
| **`ReceptorConfirmacionPago`** | Entrada HTTP (`adapters/in_/http/`) | *(Proyectado para `CU-07`)* | **Proyectado** (`CU-07`, `ADR-005`) | Adaptador de entrada `Webhook / HTTPS` para recibir notificaciones asíncronas tardías de la pasarela e invocar `ProcesarConfirmacionTardiaPort`. |
| **`PlanificadorExpiracion`** | Entrada Temporal (`adapters/in_/scheduler/`) | *(Proyectado para `CU-09`)* | **Proyectado** (`CU-09`, `ADR-003`) | Disparador periódico en segundo plano activo cuando `RELOJ_MODO=sistema` para invocar `LiberarReservasYCerrarVentasPort`. |

### 2.2 Núcleo Hexagonal Puro (`core/` — Python 3.12+ stdlib pura)

| Componente / Paquete | Capa hexagonal | Archivo(s) en el repo | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **`domain/`** (`Organizador`, `Evento`, `EstadoEvento`, `Localidad`, `Comprador`, `Reserva`, `EstadoReserva`, `excepciones`) | Dominio (`core/domain/`) | [`src/backend/src/core/domain/`](../../src/backend/src/core/domain/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-04`; transición `cancelado` proyectada) | Modela entidades, enumeraciones, constantes de negocio (`MAX_BOLETAS_POR_RESERVA`, `MAX_BOLETAS_COMPRADOR_EVENTO`, `MINUTOS_VIGENCIA_RESERVA`), invariantes (`RN-01`) y excepciones puras de dominio sin dependencias externas. |
| **`EstadoVinculacionSIA`**, **`Pago`** (`EstadoPago`), **`Boleta`**, **`CodigoQR`** | Dominio (`core/domain/`) | [`specs/005/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md), [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md), [`ADR-006`](../adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | **Especificado / Proyectado** (`CU-05`–`CU-08`) | Objeto de valor SIA con redondeo bancario (`ROUND_HALF_EVEN`), máquina de estados explícita de `Pago` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`) y comprobante digital individual con código CSPRNG y QR. |
| **`RegistrarEventoPort`**, **`PublicarEventoPort`**, **`ConsultarCarteleraPort`**, **`CrearReservaPort`** | Puertos de Entrada (`core/ports/in_/`) | [`src/backend/src/core/ports/in_/`](../../src/backend/src/core/ports/in_/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-04`) | Contratos `typing.Protocol` junto con sus comandos y proyecciones puras (`RegistrarEventoComando`, `PublicarEventoComando`, `EventoCartelera`, `CrearReservaComando`, `ReservaCreada`). |
| **`ConsultarDescuentoSIAPort`**, **`ProcesarPagoPort`**, **`EmitirYEntregarBoletasPort`** | Puertos de Entrada (`core/ports/in_/`) | [`specs/005/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md), [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md) | **Especificado** (`specs/005`, `specs/006`) | Contratos `typing.Protocol` para cálculo de tarifa diferencial SIA (`CU-05`), procesamiento/consulta de pagos (`CU-06`) y emisión post-*commit* de boletas QR (`CU-08`). |
| **`ProcesarConfirmacionTardiaPort`**, **`LiberarReservasYCerrarVentasPort`**, **`CancelarEventoPort`** | Puertos de Entrada (`core/ports/in_/`) | [`docs/drivers.md`](../drivers.md#1-lista-de-casos-de-uso) | **Proyectado** (`CU-07`, `CU-09`, `CU-10`) | Contratos `typing.Protocol` para webhook tardío con revalidación/reembolso, liberación periódica de reservas vencidas y cancelación masiva de evento. |
| **`RegistrarEvento`**, **`PublicarEvento`**, **`ConsultarCartelera`**, **`CrearReserva`** | Aplicación (`core/application/`) | [`src/backend/src/core/application/`](../../src/backend/src/core/application/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-04`) | Casos de uso puros que implementan los puertos de entrada, validan reglas temporales vía `Reloj` y coordinan transacciones ACID vía `GestorTransacciones`. `CrearReserva` deja listo el punto de acople `_calcular_tarifa_base()` para `CU-05`. |
| **`ConsultarDescuentoSIA`**, **`ProcesarPago`**, **`ProcesarConfirmacionTardia`**, **`EmitirYEntregarBoletas`**, **`LiberarReservasYCerrarVentas`**, **`CancelarEvento`** | Aplicación (`core/application/`) | [`specs/005/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md), [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md), [`docs/drivers.md`](../drivers.md) | **Especificado (`CU-05`–`CU-06`) / Proyectado (`CU-07`–`CU-10`)** | Orquestadores de lógica de aplicación. `CrearReserva` delega tarifa diferencial a `ConsultarDescuentoSIAPort`, y tanto `ProcesarPago` como `ProcesarConfirmacionTardia` delegan la emisión post-*commit* a `EmitirYEntregarBoletasPort`. |
| **`RepositorioEventos`**, **`RepositorioReservas`**, **`RepositorioBoletas`**, **`GestorTransacciones`**, **`Reloj`** | Puertos de Salida (`core/ports/out/`) | [`src/backend/src/core/ports/out/`](../../src/backend/src/core/ports/out/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-04`) | Interfaces `typing.Protocol` hacia persistencia transaccional (incluyendo `bloquear_comprador_evento`) y abstracción temporal UTC (`ahora() -> datetime`). |
| **`ServicioSIA`**, **`RepositorioPagos`**, **`PasarelaPago`**, **`ServicioMensajeria`**, **`GeneradorCodigoSeguro`**, **`GeneradorQR`** | Puertos de Salida (`core/ports/out/`) | [`specs/005/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md), [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md), [`ADR-004`](../adr/ADR-004-inyeccion-proveedores-externos.md), [`ADR-006`](../adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | **Especificado (`CU-05`–`CU-06`) / Proyectado (`CU-07`–`CU-10`)** | Interfaces agnósticas al proveedor con tipos propios del dominio (`EstadoVinculacionSIA`, `SolicitudCobro`, `ResultadoPago`, `MensajeNotificacion`, `ImagenQR`). |

### 2.3 Adaptadores de Salida (`adapters/out/`)

| Componente / Paquete | Capa hexagonal | Archivo(s) en el repo | Estado real | Responsabilidad |
| :--- | :--- | :--- | :--- | :--- |
| **`ConexionPostgres`**, **`GestorTransaccionesPostgres`**, **`RepositorioEventosPostgres`**, **`RepositorioReservasPostgres`**, **`RepositorioBoletasPostgres`** | Salida Persistencia (`adapters/out/persistence/`) | [`src/backend/src/adapters/out/persistence/`](../../src/backend/src/adapters/out/persistence/__init__.py) | **Implementado en `main`** (`CU-01`–`CU-04`) | Implementan persistencia relacional con `psycopg` v3 y SQL explícito parametrizado; gestionan conexión compartida por `ContextVar`, `READ COMMITTED`, `pg_advisory_xact_lock` sobre `(evento_id, documento)` y `SELECT ... FOR UPDATE` (`ADR-002`). |
| **`RepositorioPagosPostgres`** | Salida Persistencia (`adapters/out/persistence/`) | [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md) | **Especificado** (`specs/006`) | Implementa `RepositorioPagos` traduciendo violaciones de `uq_pago_pendiente_reserva` y `uq_pago_aprobado_reserva` en bloqueos controlados de doble cobro. |
| **`RelojSistema`**, **`RelojControlable`** | Salida Tiempo (`adapters/out/clock/`) | [`reloj_sistema.py`](../../src/backend/src/adapters/out/clock/reloj_sistema.py), [`reloj_controlable.py`](../../src/backend/src/adapters/out/clock/reloj_controlable.py) | **Implementado en `main`** (`CU-03`) | Implementan `Reloj` en UTC (`RELOJ_MODO=sistema|controlable`). `RelojControlable` usa `threading.Lock` y satisface estructuralmente a `ControlTiempoDemo` sin importar `adapters/in_/`. |
| **`SIASimulado`** | Salida SIA (`adapters/out/sia/`) | [`specs/005/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md) | **Especificado** (`specs/005`) | Implementa `ServicioSIA` (`SIA_PROVEEDOR=simulado`) con vinculaciones de prueba y bandera `SIA_SIMULAR_FALLA`. |
| **`PasarelaSimuladaA`**, **`PasarelaSimuladaB`** | Salida Pagos (`adapters/out/payments/`) | [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md) | **Especificado** (`specs/006`) | Dos implementaciones intercambiables de `PasarelaPago` (`PASARELA_PAGO=simulada_a|simulada_b`, `ADR-004`) para validar `EAC-02` sin tocar `core/`. |
| **`MensajeriaConsola`**, **`MensajeriaArchivo`** | Salida Mensajería (`adapters/out/messaging/`) | [`ADR-004`](../adr/ADR-004-inyeccion-proveedores-externos.md) | **Proyectado** (`CU-07`, `CU-08`, `CU-10`) | Dos implementaciones intercambiables de `ServicioMensajeria` (`MENSAJERIA_PROVEEDOR=consola|archivo`) para entrega de boletas y avisos de reembolso/cancelación. |
| **`GeneradorCodigoCSPRNG`**, **`GeneradorQRLibreria`** | Salida Seguridad y QR (`adapters/out/qr/`) | [`ADR-006`](../adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | **Proyectado** (`CU-08`) | Implementan `GeneradorCodigoSeguro` (`secrets`, ≥ 128 bits no consecutivos) y `GeneradorQR` (`qrcode` PNG/SVG Base64). |

### 2.4 Nota complementaria: Estructura modular del Frontend (`src/frontend/src/`)

Aunque el diagrama C4 Nivel 3 ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) abre exclusivamente el contenedor **`API de taquilla`**, la plataforma entrega dos módulos web en Vue 3 + TypeScript + Vite sobre el mismo núcleo (`RT-06`, `ADR-007`), estructurados dentro de [`src/frontend/src/`](../../src/frontend/src/router/index.ts):

* **Enrutamiento (`src/frontend/src/router/index.ts`):** Separa rutas de administración (`/organizador`, `/organizador/eventos/:eventoId`) y rutas públicas de comprador (`/cartelera`, `/cartelera/:eventoId` con `meta: { mostrarRelojDemo: true }`).
* **Clientes API (`src/frontend/src/api/`):** [`organizador.ts`](../../src/frontend/src/api/organizador.ts), [`comprador.ts`](../../src/frontend/src/api/comprador.ts) y [`demoReloj.ts`](../../src/frontend/src/api/demoReloj.ts) consumen los contratos REST/OpenAPI de `AdaptadorWebOrganizador`, `AdaptadorWebComprador` y `AdaptadorDemoReloj` sin duplicar invariantes del núcleo.
* **Módulo Organizador (`src/frontend/src/modules/organizador/`):** Implementado en `main` para `CU-01` y `CU-02` mediante [`store.ts`](../../src/frontend/src/modules/organizador/store.ts) (`useOrganizadorStore`), `OrganizadorEventosView.vue`, `EventoDetalleView.vue` y `components/LocalidadForm.vue` *(cancelación `CU-10` proyectada)*.
* **Módulo Comprador (`src/frontend/src/modules/comprador/`):** Implementado en `main` para `CU-03` y modo demo mediante [`store.ts`](../../src/frontend/src/modules/comprador/store.ts) (`useCompradorStore`), `CarteleraView.vue`, `EventoPublicoDetalleView.vue` y `components/DemoRelojBar.vue` *(en curso `ReservaForm.vue` y `ReservaConfirmadaPanel.vue` en `CU-04-T05`; especificado `PagoReservaPanel.vue` en `specs/006`; visualización/descarga QR proyectada en `CU-08`)*.

---

## 3. Justificación

### 3.1 Alineación con Drivers y ADRs

| Driver / ADR | Justificación en la Vista de Desarrollo |
| :--- | :--- |
| **`RT-01`, `PA-01`, `RI-01`, `ADR-001` (Arquitectura Hexagonal y núcleo puro)** | Separa estrictamente `src/backend/src/core/` (`domain/`, `ports/in_/`, `ports/out/`, `application/`) de `adapters/` y `config/`. Las entidades y casos de uso dependen únicamente de la librería estándar de Python (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `uuid`), mitigando `RI-01` al impedir importaciones de FastAPI, Pydantic o `psycopg` en `core/`. |
| **`RT-02`, `PA-05`, `EAC-02`, `ADR-004` (Intercambiabilidad por configuración)** | Todo proveedor externo (`PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`) se define tras un puerto en `core/ports/out/` con DTOs propios (`SolicitudCobro`, `ResultadoPago`, `MensajeNotificacion`, `EstadoVinculacionSIA`). `bootstrap.py` resuelve la implementación activa mediante variables de entorno (`.env`), permitiendo sustituir proveedores agregando un adaptador y editando configuración con **0 cambios en `core/`** en el historial de Git. |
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
2. `construir_dependencias()` evalúa `RELOJ_MODO` (`sistema` o `controlable`): si es `controlable`, crea una sola instancia de `RelojControlable` y la expone tanto como `Reloj` como `ControlTiempoDemo`; de lo contrario, instancia `RelojSistema` y deja `control_tiempo_demo = None`.
3. Instancia `ConexionPostgres(DATABASE_URL)`, los repositorios PostgreSQL (y `GestorTransaccionesPostgres` al integrar `CU-04-T04`, así como `SIASimulado`, `PasarelaSimuladaA`/`B`, `MensajeriaConsola`/`Archivo`, `GeneradorCodigoCSPRNG` y `GeneradorQRLibreria` al avanzar `CU-05`–`CU-10` según `SIA_PROVEEDOR`, `PASARELA_PAGO` y `MENSAJERIA_PROVEEDOR`).
4. Instancia cada caso de uso inyectándole únicamente sus puertos requeridos y los conecta en los *routers* FastAPI (`crear_router_organizador`, `crear_router_comprador` y, solo si `control_tiempo_demo is not None`, `crear_router_demo_reloj`).

### 4.3 Orquestación acíclica y manejo post-*commit* de `EmitirYEntregarBoletasPort`

* **Orquestación dentro de transacción (`CU-04` $\rightarrow$ `CU-05`):** Cuando se integre `CU-05`, `CrearReserva` abrirá la transacción en `GestorTransacciones` adquiriendo `pg_advisory_xact_lock` sobre `(evento_id, documento)` y `SELECT ... FOR UPDATE` sobre `localidades`, verificará si el beneficio SIA ya está ocupado en el evento e invocará `ConsultarDescuentoSIAPort` antes de persistir la `Reserva` con el monto definitivo en COP (`specs/005/plan.md`).
* **Frontera financiera vs. emisión post-*commit* (`CU-06`/`CU-07` $\rightarrow$ `CU-08`):** Conforme a `ADR-005`, `ADR-006` y [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md), `ProcesarPago` (y `ProcesarConfirmacionTardia` en `CU-07`) ejecuta dentro de `GestorTransacciones` únicamente el bloqueo de la reserva, la llamada a `PasarelaPago`, el registro del `Pago` y la transición de la `Reserva` a `confirmada`, cerrando el **`COMMIT` antes de emitir boletas**.
* **Aislamiento de fallas post-*commit* (`DT-03`):** Una vez confirmado el `COMMIT` financiero (o la confirmación de una reserva gratuita de `0 COP`), el caso de uso invoca `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, pago_o_none, comprador)` **fuera de la transacción**. Si la generación QR o `ServicioMensajeria` fallan, el cobro aprobado **no sufre *rollback*** y se retorna la confirmación junto con una `advertencia_emision` controlada. Mientras se implementa `CU-08`, `bootstrap.py` puede inyectar un adaptador puente temporal fuera de `core/` (`DT-03`) sin modificar `ProcesarPago`.

---

## 5. Vistas relacionadas

* **Contexto del sistema ([`../contexto.md`](../contexto.md) y [`../diagramas/contexto.puml`](../diagramas/contexto.puml)):** Delimita como caja negra la frontera externa (`Organizador`, `Comprador`, `Evaluador (Modo Demo)`, `SIA`, `Pasarela de pago` y `Servicio de mensajería`) que los adaptadores de `API de taquilla` traducen hacia `core/ports/`.
* **Vista Lógica ([`01-logica.md`](01-logica.md) y [`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)):** Define el modelo conceptual del dominio y las invariantes que materializan `src/backend/src/core/domain/` y los casos de uso de `src/backend/src/core/application/`.
* **Vista de Procesos / Contenedores ([`02-procesos.md`](02-procesos.md) y [`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)):** Sitúa al contenedor `API de taquilla` junto a `Aplicación web`, `PostgreSQL` y `Script de datos demo` en Nivel 2.
* **Vista Física / Despliegue ([`04-fisica.md`](04-fisica.md) y [`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)):** Documenta el despliegue local del src/backend/frontend, el contenedor Docker de PostgreSQL 16 y la configuración completa mediante `.env`.
* **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1) y `docs/diagramas/secuencias/`, *planificados*):** Detallan los flujos dinámicos (`ESC-01` a `ESC-06`) que recorren los puertos de entrada y salida aquí catalogados.
