# Vista de Procesos / Contenedores (C4 - Nivel 2)

## 1. Presentación principal

* **Diagrama:** [`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)
* **Propósito:** Abre la caja negra presentada en [`contexto.md`](../contexto.md) al **Nivel 2 del modelo C4 (Contenedores)** y la **Vista de Procesos (4+1)**. Muestra los contenedores en ejecución dentro de **Taquilla Eventos UCaldas**, sus responsabilidades de tiempo de ejecución, los protocolos de comunicación síncronos y asíncronos, las fronteras transaccionales en base de datos relacional y el modelo temporal, sin descender a clases internas (ver [`03-desarrollo.md`](03-desarrollo.md) y [`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) ni a nodos físicos/Docker (ver [`04-fisica.md`](04-fisica.md)).
* **Público objetivo:** Equipo de desarrollo (`4` integrantes TSPi), Docente evaluador, Administración cultural de la universidad y responsables de operación o mantenimiento del despliegue.
* **Leyenda y convenciones del diagrama:**
  * **Actores azules (`[Persona]`):** Usuarios de negocio en operación normal (`Organizador` y `Comprador`), conservando exactamente los nombres de [`contexto.puml`](../diagramas/contexto.puml).
  * **Actor ámbar (`[Persona — condicional]`):** `Evaluador (Modo Demo)`, habilitado exclusivamente cuando `RELOJ_MODO=controlable` (`ADR-003`).
  * **Cajas azules (`[Contenedor]`):** Procesos y aplicaciones ejecutables dentro del límite del sistema (`Aplicación web`, `API de taquilla` y `Script de datos demo`).
  * **Cilindro verde azulado (`[Base de datos]`):** Contenedor de almacenamiento relacional (`PostgreSQL`).
  * **Cajas grises (`[Sistema externo]`):** `SIA`, `Pasarela de pago` y `Servicio de mensajería`, idénticos a [`contexto.puml`](../diagramas/contexto.puml) y consumidos tras puertos de salida agnósticos (`ADR-004`).
  * **Trazabilidad de estado real:** Cada contenedor y flujo distingue explícitamente lo que ya se encuentra implementado en `main` frente a lo especificado o proyectado en las Iteraciones 1 y 2.

---

## 2. Catálogo de elementos

> **Fidelidad al estado real del repositorio:** La rama `main` cuenta con `CU-01` a `CU-03` implementados y validados de principio a fin, el núcleo y la persistencia transaccional de `CU-04` (`T01`–`T03`), las migraciones `001`–`003` y el script `datos_demo.py`. Los adaptadores HTTP/web de `CU-04` (`T04`–`T06`), `CU-05` (`specs/005`), `CU-06` (`specs/006`) y `CU-07` a `CU-10` se encuentran especificados o proyectados para las Iteraciones 1 y 2.

### 2.1 Contenedores internos del sistema

| Contenedor | Tipo / Tecnología | Responsabilidad | Estado actual en el repositorio | Interfaces y protocolos |
| :--- | :--- | :--- | :--- | :--- |
| **Aplicación web** | SPA (`Vue 3` `^3.5.13` + `TypeScript` + `Vite 6`, `vue-router`, `Pinia`) en [`src/frontend/`](../../src/frontend/package.json) | Entrega dos módulos web sobre el mismo núcleo (`RT-06`): **Organizador** (`/organizador`, `/organizador/eventos/:eventoId`) y **Comprador** (`/cartelera`, `/cartelera/:eventoId`), más la barra condicional `DemoRelojBar.vue` en rutas de comprador cuando el reloj demo está activo. Consume OpenAPI sin duplicar reglas de negocio. | **Parcialmente implementado en `main`:** rutas, *stores* y vistas para `CU-01`, `CU-02`, `CU-03` y `DemoRelojBar.vue` operativas ([`router/index.ts`](../../src/frontend/src/router/index.ts), `api/organizador.ts`, `api/comprador.ts`, `api/demoReloj.ts`). **En curso / proyectado:** formularios de reserva (`CU-04`), descuento SIA (`CU-05`), `PagoReservaPanel.vue` (`CU-06`), visualización/descarga QR (`CU-08`) y cancelación (`CU-10`). | Entrada: `HTTPS` desde navegadores (`HTTP` en desarrollo local). Salida: `HTTPS / JSON` hacia `API de taquilla` (`HTTP` directo por CORS o proxy local `/api` en desarrollo). |
| **API de taquilla** | Monolito modular hexagonal (`Python 3.12+` / `FastAPI` + `Uvicorn` + `Pydantic`) en [`src/backend/`](../../src/backend/src/config/bootstrap.py) | Expone los adaptadores de entrada HTTP y coordina la ejecución del núcleo puro (`core/`). En [`bootstrap.py`](../../src/backend/src/config/bootstrap.py) lee `.env`, selecciona implementaciones (`RELOJ_MODO`, y en Iteración 1–2 `PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`, `SIA_PROVEEDOR`), maneja transacciones, webhook de confirmación tardía y disparo temporal de expiración. | **Parcialmente implementado en `main`:** `bootstrap.py`, `AdaptadorWebOrganizador` (`CU-01`, `CU-02`), `AdaptadorWebComprador` (`CU-03`), `AdaptadorDemoReloj` (`/api/demo/reloj`), `RelojSistema`/`RelojControlable`, repositorios PostgreSQL y núcleo `CrearReserva` (`CU-04-T01`–`T03`). **En curso / proyectado:** endpoint de reserva (`CU-04-T04`), `ConsultarDescuentoSIA`/`SIASimulado` (`CU-05`), `ProcesarPago`/`PasarelaSimuladaA`/`B` (`CU-06`), `ReceptorConfirmacionPago` (`CU-07`), `EmitirYEntregarBoletas`/QR/mensajería (`CU-08`), `PlanificadorExpiracion` (`CU-09`) y `CancelarEvento` (`CU-10`). | Entrada: `HTTPS / JSON` desde `Aplicación web` y `Webhook / HTTPS` desde `Pasarela de pago`. Salida: `SQL / TCP (psycopg v3)` hacia `PostgreSQL`, `HTTPS / REST` hacia `SIA` y `Pasarela de pago`, `SMTP / API HTTPS` hacia `Servicio de mensajería`. |
| **PostgreSQL** | Base de datos relacional (`PostgreSQL 16`, imagen `postgres:16-alpine` con `TZ=UTC`) en [`docker-compose.yml`](../../docker-compose.yml) | Almacén transaccional ACID único del sistema. Guarda `organizadores`, `eventos`, `localidades`, `compradores`, `reservas`, `pagos` y `boletas` (`pago_id` anulable para `0 COP`). Resguarda el aforo y las transiciones de pago con `CHECK`, llaves únicas parciales, `pg_advisory_xact_lock` y `SELECT ... FOR UPDATE`. | **Implementado en `main`:** migraciones `001_esquema_inicial.sql`, `002_reservas_pagos_boletas.sql` y `003_cu04_compradores_indices.sql`. **Especificado para `CU-06`:** migración `004_cu06_pagos_indices.sql` (`uq_pago_aprobado_reserva`, `uq_pagos_proveedor_referencia`, `idx_pagos_reserva_estado`). | Entrada: `SQL / TCP (psycopg v3)` desde `API de taquilla` y `Script de datos demo`. |
| **Script de datos demo** | Proceso CLI (`Python 3.12+`) en [`src/scripts/datos_demo.py`](../../src/scripts/datos_demo.py) | Puebla de forma idempotente escenarios de demostración completos (organizadores, eventos `borrador`/`publicado`/`cancelado`, localidades gratuitas y agotadas, compradores de prueba, reservas en múltiples estados, pagos y boletas emitidas) y alinea los documentos semilla del SIA simulado. | **Implementado en `main`:** carga idempotente en PostgreSQL para `CU-01` a `CU-04` (`2` organizadores, `16` eventos semilla, `4` compradores, `21` reservas con pagos y boletas semilla). **Proyectado en `CU-05`–`CU-06`:** carga de vinculaciones en `SIASimulado` y reservas adicionales para máquina de estados de pago. | Salida: `SQL / TCP (psycopg v3)` hacia `PostgreSQL`; configuración local en Python hacia `SIASimulado` *(proyectado en `CU-05`)*. |

### 2.2 Actores y sistemas externos (alineados con `contexto.puml`)

| Elemento | Tipo | Rol en la vista de procesos | Estado en el MVP | Protocolo de interacción |
| :--- | :--- | :--- | :--- | :--- |
| **Organizador** | Persona (Actor de negocio) | Gestiona borradores (`CU-01`), publica eventos (`CU-02`) y ordena cancelaciones (`CU-10`) desde el módulo web de administración. | `CU-01`–`CU-02` activos en `main`; `CU-10` proyectado. | `HTTPS` hacia `Aplicación web`. |
| **Comprador** | Persona (Actor de negocio) | Opera sin cuentas ni contraseñas (`documento`, `correo`, `celular`); consulta cartelera (`CU-03`), reserva (`CU-04`), paga/reintenta (`CU-06`) y descarga boletas QR (`CU-08`). | `CU-03` activo en `main`; `CU-04` en curso; `CU-06`/`CU-08` proyectados. | `HTTPS` hacia `Aplicación web`. |
| **Evaluador (Modo Demo)** | Persona (Actor condicional) | Activo solo si `RELOJ_MODO=controlable`; ajusta la hora simulada desde `DemoRelojBar.vue` (o directo contra `/api/demo/reloj`) para probar vencimientos y cierres (`EAC-03`, `CU-09`). | **Implementado en `main`** (`AdaptadorDemoReloj` + `DemoRelojBar.vue`); disparo automático de `CU-09` proyectado. | `HTTPS` hacia `Aplicación web` (`HTTPS / JSON` hacia `/api/demo/reloj`). |
| **SIA** | Sistema externo *(simulado)* | Responde vinculación académica (`es_estudiante`, `es_egresado`) tras `ServicioSIA` para descuento en `1` boleta por evento (`CU-05`). | **Especificado en `specs/005`** (`SIASimulado` con `SIA_PROVEEDOR` y `SIA_SIMULAR_FALLA`). | `HTTPS / REST` desde `API de taquilla` *(simulado en memoria en MVP)*. |
| **Pasarela de pago** | Sistema externo *(simulado)* | Ejecuta cobros, consulta de estados y reembolsos tras `PasarelaPago` (`CU-06`, `CU-07`, `CU-10`) y emite confirmaciones asíncronas tardías (`CU-07`). | **Especificado en `specs/006`** (`PasarelaSimuladaA` y `PasarelaSimuladaB` vía `PASARELA_PAGO`); webhook `CU-07` proyectado. | `HTTPS / REST` saliente y `Webhook / HTTPS` entrante con `API de taquilla` *(simulado en MVP)*. |
| **Servicio de mensajería** | Sistema externo *(simulado)* | Entrega boletas con `CodigoQR` (`CU-08`) y notifica reembolsos o cancelaciones (`CU-07`, `CU-10`) tras `ServicioMensajeria`. | **Proyectado en `CU-07`, `CU-08` y `CU-10`** (`MensajeriaConsola` y `MensajeriaArchivo` vía `MENSAJERIA_PROVEEDOR`). | `SMTP / API HTTPS` desde `API de taquilla` *(consola o archivo en MVP)*. |

---

## 3. Justificación

La descomposición en cuatro contenedores internos atiende directamente los drivers, atributos de calidad y ADRs del proyecto:

| Driver / ADR | Justificación en la Vista de Procesos / Contenedores |
| :--- | :--- |
| **`OB-02`, `OB-05`, `RT-06`, `ADR-007` (Plataforma web dual y desempeño `< 2 s`)** | Separa la presentación reactiva (`Aplicación web` en Vue 3 + TypeScript + Vite) de la lógica transaccional (`API de taquilla` en FastAPI + Uvicorn ASGI), permitiendo que los módulos de **Organizador** y **Comprador** converjan en un único servidor y núcleo compartido con respuestas locales `< 100 ms` (muy por debajo de la meta de `< 2 s` de `EAC-06`). |
| **`OB-03`, `RT-02`, `RT-07`, `ADR-001`, `ADR-004`, `EAC-02` (Aislamiento e intercambiabilidad)** | `API de taquilla` concentra el núcleo puro (`src/backend/src/core/`) y el *Composition Root* (`bootstrap.py`). Cambiar de `PasarelaPago` (`PASARELA_PAGO`), `ServicioMensajeria` (`MENSAJERIA_PROVEEDOR`) o `ServicioSIA` (`SIA_PROVEEDOR`) ocurre en la frontera de este único contenedor backend mediante variables de entorno y nuevos adaptadores, con **0 cambios en el núcleo**. |
| **`OB-01`, `RT-03`, `EAC-01`, `EAC-04`, `ADR-002`, `ADR-005` (Cero sobreventa e idempotencia)** | Centralizar la persistencia en un único contenedor **`PostgreSQL 16`** accedido vía `psycopg` v3 y transacciones ACID (`READ COMMITTED`) evita contadores distribuidos en memoria y habilita `pg_advisory_xact_lock` + `SELECT ... FOR UPDATE` sobre `localidades` y `reservas`, además de índices únicos parciales (`uq_pago_pendiente_reserva`, `uq_pago_aprobado_reserva`, `uq_pagos_proveedor_referencia`) para `0%` sobreventa y `0%` doble cobro. |
| **`OB-04`, `RT-05`, `EAC-03`, `ADR-003` (Tiempo determinista)** | El tiempo no reside en el frontend ni en `NOW()` de PostgreSQL: `API de taquilla` resuelve todo instante mediante el puerto `Reloj` (`RELOJ_MODO=sistema` o `controlable`), habilitando condicionalmente `/api/demo/reloj` y `DemoRelojBar.vue` sin contaminar la operación normal ni el dominio. |
| **`EAC-05`, `ADR-006` (Boletas QR sin contraseñas)** | `Aplicación web` no gestiona sesiones ni contraseñas para el `Comprador`, y `API de taquilla` genera códigos CSPRNG y `CodigoQR` tras `GeneradorCodigoSeguro` y `GeneradorQR` entregándolos por respuesta HTTP y `ServicioMensajeria`. |
| **`RT-07` (`Script de datos demo`)** | Aislar `src/scripts/datos_demo.py` como contenedor CLI separado mantiene el arranque de `API de taquilla` limpio y determinista, permitiendo cargar escenarios reproducibles en `PostgreSQL` (y `SIASimulado` en `CU-05`) bajo demanda antes de validar `validacion.md`. |

### Decisión explícita sobre ausencia de broker externo (`DT-03`)

El sistema **no introduce un broker de mensajería ni cola asíncrona externa** (como RabbitMQ, Redis Streams o Kafka) en el MVP por cuatro razones trazables a [`docs/arquitectura.md#9-riesgos-y-deuda-técnica`](../arquitectura.md#9-riesgos-y-deuda-técnica) (`DT-03`) y [`docs/drivers.md`](../drivers.md):
1. **Alcance y capacidad (`RN-02`, `RI-04`):** El MVP debe entregarse en dos iteraciones de una semana con 4 integrantes; operar un broker distribuido introduciría complejidad de despliegue, monitoreo e idempotencia adicional sin ser requerido por ningún driver.
2. **Desacoplamiento financiero mediante fase post-*commit* (`ADR-005`, `specs/006/plan.md`):** En lugar de una cola externa, `ProcesarPago` cierra el `COMMIT` del pago aprobado y la confirmación de reserva en `PostgreSQL` **antes** de invocar en memoria el puerto `EmitirYEntregarBoletasPort` (`CU-08`). Si la emisión QR o la mensajería fallan externamente, el cobro aprobado nunca sufre *rollback* y el sistema retorna una advertencia controlada (`advertencia_emision`) sin perder consistencia financiera.
3. **Compensaciones trazables sin estado extra (`ADR-005`, `DT-03`):** Si `PasarelaPago` o `ServicioMensajeria` fallan durante una confirmación tardía (`CU-07`) o cancelación (`CU-10`), `API de taquilla` registra bitácora/advertencia explícita para reintento controlado sin requerir infraestructura de colas.
4. **Evolución futura sin impacto al núcleo:** Si en un escenario post-MVP el volumen exigiera encolado asíncrono para notificaciones o reintentos, basta agregar adaptadores tras `ServicioMensajeria` o `EmitirYEntregarBoletasPort` sin alterar `src/backend/src/core/`.

---

## 4. Comportamiento

### 4.1 Flujos síncronos HTTP/JSON y SQL/TCP

1. **Administración de eventos (`Organizador` — `CU-01` y `CU-02` implementados; `CU-10` proyectado):**
   * El `Organizador` opera las vistas `OrganizadorEventosView.vue` y `EventoDetalleView.vue` en `Aplicación web` (`HTTPS`), enviando peticiones `HTTPS / JSON` con cabecera `X-Organizador-Id` hacia `/api/organizador/...` en `API de taquilla`.
   * `AdaptadorWebOrganizador` valida los DTOs Pydantic e invoca `RegistrarEventoPort` o `PublicarEventoPort`. La persistencia ejecuta transacciones ACID en `PostgreSQL` (`SQL / TCP` vía `psycopg` v3) con `SELECT ... FOR UPDATE` al editar o publicar, bloqueando cambios posteriores en `localidades`.
   * En `CU-10` *(proyectado)*, `CancelarEvento` marcará el evento como `cancelado`, anulará reservas en `PostgreSQL`, invocará reembolsos síncronos en `Pasarela de pago` por cada pago `aprobado` y notificará a cada comprador vía `Servicio de mensajería`.

2. **Cartelera y reserva temporal con descuento SIA (`Comprador` — `CU-03` implementado; `CU-04` núcleo/BD en `main` y HTTP/UI en curso; `CU-05` especificado):**
   * El `Comprador` navega `CarteleraView.vue` y `EventoPublicoDetalleView.vue` sin autenticación ni contraseña (`HTTPS`), consultando `GET /api/comprador/cartelera` y `/cartelera/{evento_id}` (`HTTPS / JSON`). `ConsultarCartelera` evalúa `reloj.ahora()` y descuenta en `PostgreSQL` boletas emitidas y reservas con `estado = 'vigente' AND expira_en > ahora`.
   * Al reservar (`CU-04` / `CU-05`), `API de taquilla` abre una transacción `READ COMMITTED` en `PostgreSQL`, adquiere en orden determinista `pg_advisory_xact_lock` sobre `(evento_id, documento)`, sincroniza/bloquea `compradores` y bloquea la fila de `localidades` (`SELECT ... FOR UPDATE`). Dentro de esa misma frontera consulta al puerto `ServicioSIA` (`SIASimulado`, `CU-05`) para fijar el descuento (`50%` estudiante o ambos, `30%` egresado en `1` boleta con `ROUND_HALF_EVEN`, o respaldo `0%` con advertencia si falla SIA), fija `expira_en = ahora + 10 min` y confirma (`COMMIT`), garantizando `0%` sobreventa (`EAC-01`).

### 4.2 Flujos de pago, webhook de confirmación tardía y emisión post-*commit*

1. **Pago, reintentos y consulta de estado (`CU-06` especificado en `specs/006`):**
   * Desde `PagoReservaPanel.vue`, el comprador envía `POST /api/comprador/reservas/{reserva_id}/pagos` o `.../pagos/consultar` (`HTTPS / JSON`).
   * **Fase transaccional en `API de taquilla` + `PostgreSQL`:** `ProcesarPago` adquiere `SELECT ... FOR UPDATE` sobre la fila en `reservas`, verifica vigencia (`ahora < expira_en`), apertura del evento (`ahora < fecha_hora_inicio`) y ausencia de pagos `pendiente` o `aprobado` (`EAC-04`).
     * Si `monto_total_cop == 0`, confirma la reserva sin llamar a `Pasarela de pago` y ejecuta `COMMIT`.
     * Si `monto_total_cop > 0`, invoca `PasarelaPago` (`HTTPS / REST`, simulada en MVP): ante falla técnica (`PasarelaPagoError`) no persiste `Pago` y permite reintento inmediato; ante `rechazado` o `pendiente` guarda el `Pago` y hace `COMMIT` preservando la `expira_en` original; ante `aprobado` persiste el `Pago` aprobado, marca la reserva `confirmada` y ejecuta **`COMMIT` antes de emitir boletas**.
   * **Fase post-*commit* (`CU-06` → `CU-08`):** ya fuera de la transacción de `PostgreSQL`, si la reserva quedó `confirmada`, `ProcesarPago` invoca `EmitirYEntregarBoletasPort` (`CU-08`, o adaptador puente temporal fuera de `core/` hasta completar `CU-08` según `DT-03`) para generar códigos CSPRNG, renderizar `CodigoQR`, persistir en `boletas` y despachar vía `Servicio de mensajería`, retornando las boletas en `HTTPS / JSON` sin riesgo de revertir un cobro aprobado.

2. **Confirmación tardía asíncrona por webhook (`CU-07` proyectado):**
   * Cuando un `Pago` que quedó `pendiente` supera los `10` minutos o la hora de inicio y luego es aprobado externamente, `Pasarela de pago` envía una notificación `Webhook / HTTPS` al adaptador `ReceptorConfirmacionPago` en `API de taquilla`.
   * `ProcesarConfirmacionTardia` aplica idempotencia por `(proveedor_pasarela, referencia_externa)` y abre transacción en `PostgreSQL` (`pg_advisory_xact_lock` + `FOR UPDATE`):
     * Si el evento sigue `publicado` y sin iniciar, hay cupo suficiente en la localidad, no supera el tope acumulado de `4` boletas y no duplica descuento SIA (`ADR-005`), confirma la reserva, marca el pago `aprobado`, cierra `COMMIT` y ejecuta emisión + entrega post-*commit* (`CU-08`).
     * Si alguna validación falla, solicita reembolso automático vía `PasarelaPago.solicitar_reembolso(...)`, marca el pago como `reembolsado` y notifica al comprador vía `Servicio de mensajería`.

### 4.3 Ejecución temporal: `PlanificadorExpiracion` (`sistema`) vs. `RelojControlable` (`controlable`)

Toda regla dependiente del tiempo consume exclusivamente `Reloj.ahora() -> datetime` en UTC (`ADR-003`):

* **Expiración *lazy* transversal (activa en ambos modos):** En `CU-03`, `CU-04`, `CU-05`, `CU-06`, `CU-07` y `CU-10`, los casos de uso y consultas SQL comparan `expira_en > reloj.ahora()` y `reloj.ahora() < evento.fecha_hora_inicio`. Así, una reserva cuyo plazo de `10` minutos expiró deja de restar cupo inmediatamente en la siguiente lectura o escritura, incluso si su transición persistida a `vencida` ocurre después.
* **Modo operación normal (`RELOJ_MODO=sistema`):**
  * `bootstrap.py` inyecta `RelojSistema` (hora real UTC del servidor) y **no registra** `AdaptadorDemoReloj` (`/api/demo/reloj` queda deshabilitado).
  * `PlanificadorExpiracion` *(proyectado en `src/backend/src/adapters/in_/scheduler/` para `CU-09`)* ejecuta periódicamente en segundo plano dentro de `API de taquilla` el caso de uso `LiberarReservasYCerrarVentasPort`, pasando a `vencida` en `PostgreSQL` las reservas cuyo `expira_en <= reloj.ahora()` (incluyendo aquellas con `Pago` en estado `pendiente`).
* **Modo demostración y validación (`RELOJ_MODO=controlable`):**
  * `bootstrap.py` inyecta `RelojControlable` y monta `AdaptadorDemoReloj` en `/api/demo/reloj` (`GET`, `PUT`, `POST /avanzar`, `POST /restablecer` — **ya implementado en `main`** en [`adaptador_demo_reloj.py`](../../src/backend/src/adapters/in_/http/adaptador_demo_reloj.py)).
  * `Evaluador (Modo Demo)` interactúa mediante `DemoRelojBar.vue` en `Aplicación web` (`HTTPS` → `HTTPS / JSON` hacia `API de taquilla`). Al fijar o avanzar minutos, `AdaptadorDemoReloj` actualiza el instante en memoria protegido por `threading.Lock` y dispara el callback `al_cambiar_tiempo` (preparado en su constructor para invocar `LiberarReservasYCerrarVentasPort` al implementar `CU-09`), validando en segundos vencimientos de `10` minutos y cierres de venta sin esperas reales (`EAC-03`).

### 4.4 Carga de datos semilla (`Script de datos demo`)

* El proceso CLI `src/scripts/datos_demo.py` se ejecuta manualmente bajo demanda fuera del tráfico HTTP de `Aplicación web`, abriendo transacciones idempotentes (`ON CONFLICT DO NOTHING` / `UPSERT`) hacia `PostgreSQL` (`SQL / TCP`) y poblando los datos de prueba del SIA simulado proyectados en `CU-05`.

---

## 5. Vistas relacionadas

* **Contexto del sistema ([`../contexto.md`](../contexto.md) y [`../diagramas/contexto.puml`](../diagramas/contexto.puml)):** Define la frontera de caja negra, los actores (`Organizador`, `Comprador`, `Evaluador (Modo Demo)`) y los sistemas externos (`SIA`, `Pasarela de pago`, `Servicio de mensajería`) preservados exactamente en esta vista.
* **Vista Lógica ([`01-logica.md`](01-logica.md) y [`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)):** Modela las entidades de dominio, invariantes y máquinas de estado (`Evento`, `Reserva`, `Pago`, `Boleta`) que `API de taquilla` y `PostgreSQL` garantizan en ejecución.
* **Vista de Desarrollo ([`03-desarrollo.md`](03-desarrollo.md) y [`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)):** Descompone el interior del contenedor `API de taquilla` en su estructura hexagonal (`core/domain`, `core/ports`, `core/application`, `adapters/in_`, `adapters/out`, `config/bootstrap.py`) y la estructura modular de `Aplicación web`.
* **Vista Física / Despliegue ([`04-fisica.md`](04-fisica.md) y [`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)):** Mapea los contenedores de esta vista sobre el host local de desarrollo y el contenedor Docker `postgres:16-alpine`, detallando puertos de red y variables de entorno.
* **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1) y `docs/diagramas/secuencias/`, *planificados*):** Detallan paso a paso las interacciones entre estos contenedores para los escenarios críticos `ESC-01` (`cu04-crear-reserva.puml`), `ESC-02` (`cu06-procesar-pago.puml`), `ESC-03` (`cu07-confirmacion-tardia.puml`), `ESC-04` (`cu08-emitir-entregar-boletas.puml`), `ESC-05` (`cu09-liberar-reservas-cerrar-ventas.puml`) y `ESC-06` (`cu10-cancelar-evento.puml`).
