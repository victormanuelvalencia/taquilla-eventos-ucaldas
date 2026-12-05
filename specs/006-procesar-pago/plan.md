# Plan: 006 procesar-pago

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.puml`, `docs/vistas/03-desarrollo.puml`, los planes previos `specs/001` a `005` y `specs/006-procesar-pago/spec.md` (`docs/vistas/secuencias/cu06-procesar-pago.puml` aún pendiente de elaboración en `docs/vistas/`).

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores) e Inversión de Dependencias (DIP):**
  Implica aislar completamente las entidades e invariantes de pago y confirmación de reserva (`Pago`, `EstadoPago`, `Reserva`, `EstadoReserva`, `Evento`, `Excepciones`), los puertos (`ProcesarPagoPort`, `EmitirYEntregarBoletasPort`, `PasarelaPago`, `RepositorioPagos`, `RepositorioReservas`, `RepositorioEventos`, `GestorTransacciones`, `Reloj`) y el caso de uso (`ProcesarPago`) dentro de `src/backend/src/core/`, sin importaciones hacia FastAPI, Pydantic, `psycopg` ni proveedores de pago.
  Para respetar estrictamente el **Principio de Inversión de Dependencias (DIP)** y `RT-02`:
  - `ProcesarPagoComando` y `SolicitudCobro` contienen exclusivamente datos puros del negocio (`reserva_id`, `monto_cop`, datos del comprador), **sin parámetros de simulación ni detalles de adaptadores** (como `medio_pago_simulado`). Todo el comportamiento simulado queda encapsulado en los adaptadores `PasarelaSimuladaA`/`PasarelaSimuladaB` mediante configuración externa (`.env`).
  - `ProcesarPago` depende únicamente del puerto abstracto `EmitirYEntregarBoletasPort` (`CU-08`), cuya ejecución ocurre **fuera** de la transacción de `ProcesarPago` (post-*commit*), evitando acoplar el cierre financiero de `CU-06` con efectos secundarios de mensajería o generación de QR.
  `AdaptadorWebComprador`, `RepositorioPagosPostgres`, `PasarelaSimuladaA`/`PasarelaSimuladaB` y `RelojSistema`/`RelojControlable` se conectan exclusivamente a través de puertos en `src/backend/src/config/bootstrap.py`, bajo verificación de `import-linter`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Implica ejecutar la validación, el registro del intento de pago y la confirmación de la reserva (tanto en pagos electrónicos como en confirmaciones gratuitas de `0 COP` y consultas de actualización de pagos `pendiente`) dentro de una transacción ACID (`READ COMMITTED`) acotada en PostgreSQL mediante `GestorTransaccionesPostgres` (`psycopg` v3 y SQL parametrizado):
  1. Bloquear de forma pesimista la fila de la reserva (`SELECT ... FROM reservas WHERE id = %s FOR UPDATE`) para serializar peticiones concurrentes de pago sobre la misma `Reserva` (`0%` cobros duplicados, `EAC-04`), sin bloquear `localidades` ni afectar a otros compradores.
  2. Persistir el resultado del `Pago` y confirmar la `Reserva` (`COMMIT`) **antes** de invocar `EmitirYEntregarBoletasPort`, de modo que ningún fallo posterior en emisión QR o mensajería (`CU-08`) pueda provocar un *rollback* inconsistente tras un cobro ya aprobado en la pasarela.
  3. Reutilizar el esquema de `pagos` y `boletas` de `002_reservas_pagos_boletas.sql` (`CU-03-T03`, donde `boletas.pago_id` ya es anulable desde origen para localidades gratuitas de `0 COP`, sin deuda ni `ALTER TABLE` posterior) y añadir `004_cu06_pagos_indices.sql` con `uq_pago_aprobado_reserva ON pagos (reserva_id) WHERE estado = 'aprobado'`, índice único `(proveedor_pasarela, referencia_externa)` e índice de consulta por `(reserva_id, estado, creado_en DESC)`.

- **ADR-003 (`Aceptado`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-06` consume `Reloj.ahora() -> datetime` (UTC consciente de zona horaria, sin llamadas a `datetime.now()` ni `time.time()` en `core/` ni `NOW()` en SQL):
  - Verifica vigencia estricta de la reserva (`estado == vigente and ahora < expira_en`).
  - Verifica cierre automático de pagos al inicio del evento (`estado == publicado and ahora < fecha_hora_inicio`), rechazando incluso reservas cuya ventana de 10 minutos no haya terminado cuando llega la hora de inicio.
  - Conserva inalterada la `expira_en` original ante pagos `rechazado` o `pendiente` y asigna `creado_en`/`actualizado_en` de `Pago` desde `Reloj`.
  - Al consultar un pago `pendiente`, si `ahora >= expira_en` o `ahora >= fecha_hora_inicio`, `CU-06` no confirma la compra y delega cualquier aprobación tardía a `CU-07`.
  Permite demostrar determinísticamente vencimientos y cierres en `< 2 min` con `RELOJ_MODO=controlable` y `AdaptadorDemoReloj` (`EAC-03`).

- **ADR-004 (`Aceptado`) — Inyección por configuración de proveedores externos (`PasarelaPago`):**
  Define el puerto agnóstico `PasarelaPago` en `src/backend/src/core/ports/out/pasarela_pago.py` (`iniciar_pago(...)`, `consultar_estado(...)`, `solicitar_reembolso(...)`, `nombre_proveedor()` y excepción técnica `PasarelaPagoError`, usando tipos propios del dominio `SolicitudCobro` y `ResultadoPago`). Implementa al menos dos adaptadores intercambiables en `src/backend/src/adapters/out/payments/`: `PasarelaSimuladaA` (`simulada_a`) y `PasarelaSimuladaB` (`simulada_b`), seleccionados y configurados exclusivamente desde `bootstrap.py` y `.env` (`PASARELA_PAGO`, `PASARELA_ESTADO_DEFECTO`, `PASARELA_SIMULAR_FALLA` y reglas configurables en el adaptador para simular transiciones por documento/referencia) con **0 archivos modificados en el núcleo** (`RT-02`, `EAC-02`, `SUP-02`).

- **ADR-005 (`Aceptado`) — Máquina de estados de `Pago`, prevención de doble cobro y manejo de fallas:**
  Implementa la máquina de estados en `Pago`: `pendiente -> aprobado | rechazado | reembolsado`, `aprobado -> reembolsado` (solo en `CU-10`), con `rechazado` y `reembolsado` como estados terminales. Aplica las reglas acordadas en `specs/006-procesar-pago/spec.md`:
  - Bloquea nuevos cobros si existe un `Pago` `pendiente` (confirmado por la pasarela con `referencia_externa`) o `aprobado` (`EAC-04`), y permite múltiples reintentos si los intentos previos quedaron en `rechazado` mientras la reserva esté vigente y el evento abierto.
  - Mantiene intacto `monto_total_cop` fijado en la `Reserva` (incluyendo descuento SIA de `CU-05` sin recalcularlo).
  - En localidades gratuitas (`monto_total_cop == 0`), confirma la reserva en transacción y, tras confirmar (*commit*), ordena emitir boletas vía `EmitirYEntregarBoletasPort` sin invocar `PasarelaPago`.
  - Permite consultar/refrescar el estado de un pago `pendiente` vía `PasarelaPago.consultar_estado(...)` únicamente mientras `reserva.esta_vigente(ahora)` y `evento.esta_abierto_para_ventas(ahora)`.
  - Ante falla técnica o *timeout* de `PasarelaPago` al iniciar un cobro (sin respuesta válida ni `referencia_externa`), no registra un `Pago` `pendiente`, mantiene la reserva `vigente` hasta su `expira_en` original y retorna error controlado para reintento inmediato.

- **ADR-006 (`Aceptado`) — Flujo sin cuentas ni contraseñas e integración post-*commit* con emisión QR (`CU-08`):**
  Mantiene el acceso sin registro ni contraseñas desde la creación de la reserva hasta el pago (`EAC-06`). Cuando la transacción de `CU-06` confirma la reserva con pago `aprobado` (en primer intento, reintento o consulta de `pendiente`) o con monto `0 COP`, `ProcesarPago` invoca `EmitirYEntregarBoletasPort` (`CU-08`) **fuera de la transacción de `ProcesarPago`** entregándole `Reserva`, `Pago | None` y `Comprador` para generar y entregar las boletas con `CodigoQR` sin riesgo de revertir el cobro aprobado.

- **ADR-007 (`Aceptado`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`src/backend/src/core/`) en **Python 3.12+** stdlib pura (`@dataclass`, `typing.Protocol`, `enum.Enum`, `decimal.Decimal`, `datetime`, `uuid`).
  - Los endpoints HTTP en **FastAPI + Uvicorn** con DTOs **Pydantic** en `AdaptadorWebComprador`, manteniendo respuestas locales `< 2 s` (`EAC-06`).
  - La persistencia transaccional y bloqueos con **`psycopg` (v3)** y SQL explícito parametrizado.
  - La interfaz de pago, confirmación gratuita de `0 COP`, reintento y consulta de estado `pendiente` en **Vue 3 (Composition API) + TypeScript + Vite** (`vue-router` + `Pinia`) dentro del **Módulo Web Comprador** (`src/frontend/src/modules/comprador/`).
  - Verificación estática (`import-linter`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), ampliación de `src/scripts/datos_demo.py` más utilidad de concurrencia de pagos y validación escenario por escenario en `validacion.md` (`RT-07`, `SUP-05`).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/vistas/03-desarrollo.puml` y `docs/vistas/01-logica.puml` (construyendo sobre la base de `CU-01` a `CU-05`):

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`src/backend/src/core/domain/`):**
  - `EstadoPago` (`enum`: `pendiente`, `rechazado`, `aprobado`, `reembolsado`) y `Pago` (`src/backend/src/core/domain/pago.py`): `@dataclass` con atributos de `01-logica.puml` (`id`, `reserva_id`, `proveedor_pasarela`, `referencia_externa`, `monto_cop`, `estado`, `creado_en`, `actualizado_en`) y métodos `aprobar(ahora)`, `rechazar(ahora)`, `reembolsar(ahora)` y `bloquea_reintento()` (`estado in {pendiente, aprobado}`), validando transiciones permitidas y prohibiendo cambios sobre estados terminales (`rechazado`, `reembolsado`).
  - `Reserva` (`src/backend/src/core/domain/reserva.py`): completa `puede_iniciar_pago(ahora, evento) -> bool` (`self.esta_vigente(ahora) and evento.esta_abierto_para_ventas(ahora)`) y `confirmar() -> None` (transiciona `vigente` → `confirmada` sin alterar `expira_en` ni `monto_total_cop`).
  - `Evento` (`evento.py`): reutiliza `esta_abierto_para_ventas(ahora)` (`estado == publicado and ahora < fecha_hora_inicio`).
  - `Excepciones` (`excepciones.py`): agrega excepciones puras de dominio para reserva inexistente, reserva vencida/anulada/ya confirmada, pago bloqueado por intento `pendiente` o `aprobado`, evento cancelado o ventas/pagos cerrados por hora de inicio, y error de comunicación con pasarela de pago.

- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `ProcesarPagoPort` (`procesar_pago_port.py`, `typing.Protocol`, `CU-06`): define `ProcesarPagoComando` (`reserva_id: UUID` únicamente, sin datos simulados ni de adaptador), `ResultadoProcesoPago` (`reserva_id`, `reserva_estado`, `expira_en`, `monto_total_cop`, `pago_id`, `pago_estado`, `proveedor_pasarela`, `referencia_externa`, `boletas_emitidas`, `advertencia_emision`, `mensaje`) y operaciones:
    - `procesar_pago(comando: ProcesarPagoComando) -> ResultadoProcesoPago`
    - `consultar_estado_pago(reserva_id: UUID) -> ResultadoProcesoPago`
  - `EmitirYEntregarBoletasPort` (`emitir_y_entregar_boletas_port.py`, `typing.Protocol`, `CU-08`): declara el contrato puro de entrada `emitir_y_entregar(reserva: Reserva, pago: Pago | None, comprador: Comprador) -> list[BoletaEmitida]` (con la proyección/entidad mínima alineada a `Boleta`/`CodigoQR` en `01-logica.puml` y `03-desarrollo.puml`, dejando toda la lógica de generación criptográfica, render QR y entrega por mensajería exclusivamente para `CU-08`).

- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  *(Exactamente los indicados en `docs/vistas/03-desarrollo.puml` para `CU-06`)*:
  - `PasarelaPago` (`pasarela_pago.py`, `typing.Protocol`): define `SolicitudCobro` (solo datos de dominio: `reserva_id`, `monto_cop`, `comprador_documento`, `comprador_correo`, `descripcion`), `ResultadoPago` (`estado: EstadoPago`, `proveedor_pasarela: str`, `referencia_externa: str`, `detalle: str | None`), `PasarelaPagoError` (para fallas técnicas o *timeouts*) y operaciones `iniciar_pago(solicitud: SolicitudCobro) -> ResultadoPago`, `consultar_estado(referencia_externa: str) -> ResultadoPago`, `solicitar_reembolso(...)` y `nombre_proveedor() -> str`.
  - `RepositorioPagos` (`repositorio_pagos.py`, `typing.Protocol`): operaciones `listar_pagos_reserva(reserva_id: UUID) -> list[Pago]`, `obtener_pago_pendiente_reserva(reserva_id: UUID) -> Pago | None`, `guardar_pago(pago: Pago) -> None` y `actualizar_pago(pago: Pago) -> None`.
  - `RepositorioReservas` (`repositorio_reservas.py`): extiende con `obtener_reserva_para_actualizacion(reserva_id: UUID) -> tuple[Reserva, Comprador] | None` (`FOR UPDATE` en transacción) y `actualizar_reserva(reserva: Reserva) -> None`.
  - `RepositorioEventos`, `GestorTransacciones` y `Reloj`: reutilizan `obtener_evento`, `ejecutar_en_transaccion` y `ahora() -> datetime` (UTC).

- **Casos de uso (`src/backend/src/core/application/`):**
  - `ProcesarPago` (`procesar_pago.py`, `CU-06`): implementa `ProcesarPagoPort` orquestando `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioPagos`, `PasarelaPago`, `Reloj` y, fuera de la transacción, `EmitirYEntregarBoletasPort` (`CU-08`):
    - **En `procesar_pago(comando)`:**
      1. Obtiene `ahora = reloj.ahora()`.
      2. **Fase transaccional (`GestorTransacciones`):** abre transacción, bloquea la `Reserva` (`obtener_reserva_para_actualizacion`), valida existencia, consulta el `Evento` y pagos existentes (`listar_pagos_reserva`), y verifica reglas de estado y tiempo: si algún pago está `aprobado` o la reserva `confirmada`, bloquea; si algún pago está `pendiente`, bloquea (`EAC-04`); si el pago previo quedó `reembolsado` o la reserva `anulada`, rechaza; si `not reserva.esta_vigente(ahora)`, rechaza por vencimiento de 10 minutos; si `evento.estado == cancelado` o `not evento.esta_abierto_para_ventas(ahora)`, rechaza por cancelación o cierre de ventas.
         - Si `reserva.monto_total_cop == 0`: confirma la reserva (`reserva.confirmar()`), persiste la actualización **sin invocar `PasarelaPago`** y confirma la transacción (`COMMIT`).
         - Si `reserva.monto_total_cop > 0`: invoca `pasarela_pago.iniciar_pago(SolicitudCobro(...))` por el `monto_total_cop` exacto fijado en la reserva (sin consultar SIA):
           - Si `PasarelaPago` lanza `PasarelaPagoError`: no registra `Pago`, mantiene la `Reserva` `vigente` con su `expira_en` original y propaga el error controlado para reintento inmediato.
           - Si responde `rechazado`: crea `Pago(estado=rechazado, ...)`, persiste y confirma la transacción (`COMMIT`) manteniendo `Reserva` `vigente` con su `expira_en` original.
           - Si responde `pendiente`: crea `Pago(estado=pendiente, ...)` con su `referencia_externa`, persiste y confirma la transacción (`COMMIT`) manteniendo `Reserva` `vigente` con su `expira_en` original.
           - Si responde `aprobado`: crea `Pago(estado=aprobado, ...)`, confirma la reserva (`reserva.confirmar()`), persiste ambos y **confirma la transacción (`COMMIT`) antes de cualquier emisión o mensajería**.
      3. **Fase post-*commit* (fuera de `GestorTransacciones`):** únicamente si la transacción confirmó la `Reserva` (`monto_total_cop == 0` o pago `aprobado`), invoca `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, pago_o_none, comprador)` fuera de toda transacción de `ProcesarPago`. Si `EmitirYEntregarBoletasPort` falla por indisponibilidad de mensajería o emisión en `CU-08`, el pago aprobado y la reserva confirmada **permanecen persistidos sin *rollback***, retornando `ResultadoProcesoPago` con `reserva_estado = confirmada`, `pago_estado = aprobado` (o `None` en `0 COP`) y `advertencia_emision` controlada.
    - **En `consultar_estado_pago(reserva_id)`:**
      1. Obtiene `ahora = reloj.ahora()`.
      2. **Fase transaccional (`GestorTransacciones`):** bloquea la `Reserva` y consulta el `Evento` y los `Pago`s:
         - Si la reserva ya está `confirmada` (o existe `Pago` `aprobado`), retorna estado confirmado idempotente.
         - Si no existe `Pago` `pendiente`, retorna el estado actual sin consultar la pasarela.
         - Si existe `Pago` `pendiente`, verifica `reserva.esta_vigente(ahora)` y `evento.esta_abierto_para_ventas(ahora)`. Si la reserva ya venció (`ahora >= expira_en`), fue anulada, o el evento ya inició (`ahora >= fecha_hora_inicio`) o fue cancelado, **no confirma la compra** ni habilita reintentos, delegando cualquier aprobación posterior a `CU-07`.
         - Si sigue vigente y el evento abierto, consulta `pasarela_pago.consultar_estado(pago.referencia_externa)` (si falla técnicamente, mantiene el pago `pendiente` y retorna error controlado):
           - Si sigue `pendiente`: mantiene `Pago` `pendiente` y bloqueo de reintentos.
           - Si pasó a `rechazado`: llama `pago.rechazar(ahora)`, persiste y confirma (`COMMIT`), habilitando reintento hasta `expira_en`.
           - Si pasó a `aprobado`: llama `pago.aprobar(ahora)`, confirma la reserva (`reserva.confirmar()`), persiste ambos y **confirma la transacción (`COMMIT`)**.
      3. **Fase post-*commit* (fuera de `GestorTransacciones`):** si la consulta transicionó a `aprobado` y confirmó la reserva, invoca `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, pago, comprador)` fuera de la transacción de `ProcesarPago`, protegiendo igualmente contra *rollbacks* inconsistentes ante fallas de emisión/mensajería.

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Web (`src/backend/src/adapters/in_/http/` y `src/frontend/`):**
  - **Backend HTTP (`src/backend/src/adapters/in_/http/`):**
    - `AdaptadorWebComprador` (`adaptador_web_comprador.py`, `esquemas_comprador.py`, `errores_http.py`): agrega endpoints públicos sin contraseña:
      - `POST /api/comprador/reservas/{reserva_id}/pagos` (procesa/reintenta pago o confirma reserva gratuita de `0 COP`, construyendo `ProcesarPagoComando(reserva_id=reserva_id)` sin recibir ni propagar campos simulados al núcleo).
      - `POST /api/comprador/reservas/{reserva_id}/pagos/consultar` (refresca el estado del pago pendiente dentro de la vigencia).
      Traduce excepciones de dominio a códigos HTTP claros (`404` reserva inexistente, `409` pago pendiente/confirmado/reserva vencida/anulada/evento cerrado o cancelado, `502`/`503` falla técnica de pasarela permitiendo reintento) y formatea fechas en `America/Bogota`.
  - **Frontend Web (`src/frontend/`):**
    - `Cliente OpenAPI` (`src/frontend/src/api/comprador.ts`): agrega `procesarPagoReserva(...)` y `consultarEstadoPagoReserva(...)` con manejo uniforme de errores.
    - `Módulo Web Comprador` (`src/frontend/src/modules/comprador/`): extiende `store.ts`, `ReservaConfirmadaPanel.vue` y `EventoPublicoDetalleView.vue` incorporando `PagoReservaPanel.vue` (flujo sin contraseña: botón de confirmación gratuita si `monto_total_cop === 0` sin invocar pasarela; botón de pagar/reintentar cuando está `vigente` o `rechazado`; bloqueo de botón de pago y acción "Consultar estado del pago" cuando está `pendiente`; mensaje de error controlado ante falla técnica habilitando reintento inmediato; visualización del estado confirmado, boletas/confirmación recibida o `advertencia_emision`; y actualización de estado al mover `DemoRelojBar.vue`).
- **Persistencia relacional (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioPagosPostgres` (`repositorio_pagos_postgres.py`): implementa `RepositorioPagos` con `psycopg` v3 y SQL parametrizado, traduciendo colisiones sobre `uq_pago_pendiente_reserva` y `uq_pago_aprobado_reserva` a excepciones controladas de doble cobro (`EAC-04`).
  - `RepositorioReservasPostgres` (`repositorio_reservas_postgres.py`): implementa `obtener_reserva_para_actualizacion` (`SELECT ... FROM reservas r JOIN compradores c ... WHERE r.id = %s FOR UPDATE`) y `actualizar_reserva`.
- **Pasarelas de pago (`src/backend/src/adapters/out/payments/`):**
  - `PasarelaSimuladaA` (`pasarela_simulada_a.py`, `PASARELA_PAGO=simulada_a`): primera implementación simulada (por ejemplo, *WompiMock* con prefijo `REF-A-`) que encapsula toda la simulación por configuración externa (`.env`: `PASARELA_ESTADO_DEFECTO`, `PASARELA_SIMULAR_FALLA` y reglas configurables en el adaptador por documento/referencia/secuencia de intentos para devolver `aprobado`, `rechazado`, `pendiente`, lanzar `PasarelaPagoError` y resolver transiciones en `consultar_estado`).
  - `PasarelaSimuladaB` (`pasarela_simulada_b.py`, `PASARELA_PAGO=simulada_b`): segunda implementación independiente (por ejemplo, *PayUMock* con formato propio `REF-B-` y estructura interna distinta) implementando exactamente el mismo puerto `PasarelaPago` y las mismas capacidades de configuración externa para verificar `EAC-02` cambiando solo `.env`.
- **Reloj (`src/backend/src/adapters/out/clock/`):**
  - Reutiliza `RelojSistema` y `RelojControlable` (`CU-03`).
- **SIA / Mensajería / QR:**
  - `ServicioSIA` no interviene en `CU-06` (`monto_total_cop` ya viene fijado en `Reserva`).
  - `ServicioMensajeria`, `GeneradorCodigoSeguro` y `GeneradorQR` son consumidos por `CU-08` detrás de `EmitirYEntregarBoletasPort` fuera de la transacción de `ProcesarPago`.

### 3. Composición / Configuración e Infraestructura de Soporte

- **`src/backend/src/config/bootstrap.py` (*Composition Root*):** lee `PASARELA_PAGO` (`simulada_a` | `simulada_b`), `PASARELA_ESTADO_DEFECTO` y `PASARELA_SIMULAR_FALLA`, instancia la pasarela activa (manteniendo el registro de proveedores para futuras consultas/reembolsos según `ADR-004`), instancia `RepositorioPagosPostgres` y `ProcesarPago`, conecta `EmitirYEntregarBoletasPort` (integrando `EmitirYEntregarBoletas` al construirse `CU-08`, o un adaptador puente temporal fuera de `core/` mientras `CU-08` se implementa sin modificar `core/`) e inyecta `ProcesarPagoPort` en `AdaptadorWebComprador`.
- **`src/backend/db/migrations/004_cu06_pagos_indices.sql`:** añade `uq_pago_aprobado_reserva`, `uq_pagos_proveedor_referencia` e `idx_pagos_reserva_estado` (sin requerir `ALTER TABLE boletas` porque `boletas.pago_id` ya nace anulable en `002_reservas_pagos_boletas.sql` según `ADR-002`).
- **`src/scripts/datos_demo.py` y `src/scripts/validar_concurrencia_pagos.py`:** añaden reservas de demostración (vigente pagable, vigente gratuita `0 COP`, vigente con descuento SIA, con pago `rechazado`, con pago `pendiente`, `confirmada` con pago `aprobado`, `anulada`, con pago `reembolsado` y próxima a vencer respecto al inicio del evento) y script puntual de concurrencia disparando peticiones paralelas de pago sobre la misma reserva (`EAC-04`).
- **`.env.example` y `README.md`:** documentan `PASARELA_PAGO=simulada_a|simulada_b`, `PASARELA_ESTADO_DEFECTO`, `PASARELA_SIMULAR_FALLA` y las instrucciones de validación del intercambio de pasarela (`EAC-02`) y concurrencia (`EAC-04`).

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/006-procesar-pago/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Procesar pago aprobado en el primer intento y emitir boletas con código QR | `Módulo Web Comprador` (`PagoReservaPanel`), `Cliente OpenAPI`, `AdaptadorWebComprador`, `ProcesarPagoPort`, `ProcesarPago` (post-*commit*), `Pago`, `Reserva.confirmar()`, `PasarelaPago`, `PasarelaSimuladaA`/`B`, `EmitirYEntregarBoletasPort` (`CU-08`), `GestorTransaccionesPostgres`, `RepositorioPagosPostgres`, `RepositorioReservasPostgres`, `Reloj` |
| 2. Cobrar exactamente el monto fijado con descuento del SIA en la reserva sin recalcularlo al pagar | `ProcesarPago` (usa `reserva.monto_total_cop` sin invocar `ServicioSIA`), `PasarelaPago`, `Pago`, `Reserva`, `AdaptadorWebComprador` |
| 3. Confirmar reserva de una localidad gratuita de precio cero en COP sin invocar la pasarela de pago | `ProcesarPago` (atajo `monto_total_cop == 0`, *commit* + emisión post-*commit*), `Reserva.confirmar()`, `EmitirYEntregarBoletasPort` (`pago=None`), `002_reservas_pagos_boletas.sql` (`boletas.pago_id` anulable), `PagoReservaPanel` |
| 4. Registrar pago rechazado manteniendo la reserva vigente con su plazo original de 10 minutos | `Pago` (`EstadoPago.rechazado`), `ProcesarPago`, `PasarelaSimuladaA`/`B`, `RepositorioPagosPostgres`, `Reserva` (conserva `expira_en`), `PagoReservaPanel` |
| 5. Reintentar pago después de un intento rechazado y aprobar dentro del plazo vigente | `Pago.bloquea_reintento()`, `Reserva.puede_iniciar_pago()`, `ProcesarPago`, `PasarelaPago`, `RepositorioPagosPostgres`, `EmitirYEntregarBoletasPort` (post-*commit*), `PagoReservaPanel` |
| 6. Permitir múltiples reintentos mientras la reserva siga vigente y los intentos previos hayan sido rechazados | `ProcesarPago` (verifica ausencia de `pendiente`/`aprobado` sin tope arbitrario), `Pago.bloquea_reintento()`, `RepositorioPagosPostgres`, `PagoReservaPanel` |
| 7. Registrar pago pendiente manteniendo vigente el plazo original de 10 minutos sin emitir boletas | `Pago` (`EstadoPago.pendiente`), `ProcesarPago`, `PasarelaPago`, `RepositorioPagosPostgres`, `Reserva` (conserva `expira_en`), `PagoReservaPanel` |
| 8. Reintentar tras pago rechazado y quedar en estado pendiente conservando el plazo original y bloqueando futuros reintentos | `ProcesarPago`, `Pago.bloquea_reintento()`, `RepositorioPagosPostgres` (`uq_pago_pendiente_reserva`), `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 9. Consultar un pago pendiente que continúa pendiente mientras la reserva sigue vigente | `ProcesarPagoPort.consultar_estado_pago()`, `ProcesarPago`, `PasarelaPago.consultar_estado()`, `PasarelaSimuladaA`/`B`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 10. Consultar un pago pendiente que pasó a rechazado y habilitar reintento dentro del plazo vigente | `ProcesarPago.consultar_estado_pago()`, `Pago.rechazar()`, `PasarelaPago.consultar_estado()`, `RepositorioPagosPostgres`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 11. Consultar un pago pendiente que pasó a aprobado dentro del plazo vigente y emitir boletas con código QR | `ProcesarPago.consultar_estado_pago()`, `Pago.aprobar()`, `Reserva.confirmar()`, `PasarelaPago.consultar_estado()`, `EmitirYEntregarBoletasPort` (post-*commit*), `RepositorioPagosPostgres`, `RepositorioReservasPostgres` |
| 12. No confirmar compra al consultar un pago pendiente cuando la reserva ya venció | `ProcesarPago.consultar_estado_pago()`, `Reserva.esta_vigente(ahora)`, `Reloj`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 13. No confirmar compra al consultar un pago pendiente cuando el evento ya alcanzó su hora de inicio | `ProcesarPago.consultar_estado_pago()`, `Evento.esta_abierto_para_ventas(ahora)`, `Reloj`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 14. EAC-04 - Bloquear reintento de pago sobre una reserva con pago en estado pendiente evitando doble cobro | `Pago.bloquea_reintento()`, `ProcesarPago`, `GestorTransaccionesPostgres`, `RepositorioReservasPostgres` (`FOR UPDATE`), `RepositorioPagosPostgres`, `002` (`uq_pago_pendiente_reserva`), `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 15. EAC-04 - Evitar cobros duplicados ante solicitudes concurrentes de pago sobre la misma reserva | `GestorTransaccionesPostgres`, `RepositorioReservasPostgres` (`SELECT ... FROM reservas WHERE id = %s FOR UPDATE`), `uq_pago_pendiente_reserva`, `uq_pago_aprobado_reserva`, `ProcesarPago`, `src/scripts/validar_concurrencia_pagos.py` |
| 16. Bloquear nuevo intento de pago cuando la reserva ya está confirmada con un pago aprobado | `Pago.bloquea_reintento()`, `Reserva`, `ProcesarPago`, `uq_pago_aprobado_reserva`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 17. Rechazar pago de una reserva inexistente | `ProcesarPago`, `RepositorioReservasPostgres`, `Excepciones`, `AdaptadorWebComprador` (`404`) |
| 18. Rechazar pago cuando la reserva alcanzó o superó su plazo de vigencia de 10 minutos | `Reserva.esta_vigente(ahora)`, `Reloj`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 19. Rechazar reintento tras un pago rechazado cuando ya venció el plazo de 10 minutos | `Reserva.puede_iniciar_pago(ahora, evento)`, `Reloj`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 20. Rechazar pago de una reserva en estado anulada | `Reserva.esta_vigente(ahora)`, `ProcesarPago`, `Excepciones`, `AdaptadorWebComprador` (`409`) |
| 21. Rechazar pago de una reserva cuyo pago previo está en estado reembolsado | `Pago` (`reembolsado` terminal), `ProcesarPago`, `RepositorioPagosPostgres`, `AdaptadorWebComprador` (`409`) |
| 22. Rechazar pago desde la hora de inicio del evento aunque no hayan transcurrido los 10 minutos de la reserva | `Evento.esta_abierto_para_ventas(ahora)`, `Reserva.puede_iniciar_pago(ahora, evento)`, `Reloj`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 23. Rechazar pago cuando el evento asociado se encuentra en estado cancelado | `Evento.esta_abierto_para_ventas(ahora)`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 24. Manejar falla técnica o tiempo de espera agotado de la pasarela de pago sin bloquear el reintento inmediato | `PasarelaPagoError`, `PasarelaSimuladaA`/`B`, `ProcesarPago` (no registra `pendiente`, mantiene reserva `vigente`), `AdaptadorWebComprador` (`502`/`503`), `PagoReservaPanel` |
| 25. Permitir reintentar de inmediato tras una falla técnica de la pasarela y aprobar al restablecerse la comunicación | `ProcesarPago`, `PasarelaSimuladaA`/`B`, `RepositorioPagosPostgres` (sin `pendiente` previo), `EmitirYEntregarBoletasPort` (post-*commit*), `PagoReservaPanel` |
| 26. EAC-02 - Sustituir la pasarela de pago por configuración sin modificar el núcleo | `PasarelaPago`, `PasarelaSimuladaA`, `PasarelaSimuladaB`, `bootstrap.py` (`PASARELA_PAGO`), `.env.example`, verificación con `git log` |
| 27. EAC-03 - Verificar de forma determinista el vencimiento de 10 minutos y el cierre de pagos al inicio del evento con reloj controlable | `Reloj`, `RelojControlable`, `AdaptadorDemoReloj` (`/api/demo/reloj`), `DemoRelojBar`, `ProcesarPago`, `Reserva.puede_iniciar_pago()` |
| 28. EAC-06 - Completar pago aprobado sin contraseña y entregar boletas con código QR en menos de 2 segundos | `PagoReservaPanel`, `AdaptadorWebComprador` (ruta pública), `ProcesarPago`, `PasarelaSimuladaA`/`B`, `EmitirYEntregarBoletasPort` (post-*commit*), índices de `004_cu06_pagos_indices.sql` |

---

## Flujo

`CU-06` es un caso de uso primario en `docs/drivers.md` (`ESC-02`), aunque su diagrama `docs/vistas/secuencias/cu06-procesar-pago.puml` aún está pendiente de elaboración en `docs/vistas/`. Siguiendo `docs/vistas/03-desarrollo.puml`, `ADR-002`, `ADR-003`, `ADR-004`, `ADR-005` y `ADR-006`, el flujo desacopla la transacción de pago de la emisión post-*commit*:

1. **Inicio o reintento de pago (y confirmación de `0 COP`):**
   - El **Comprador** (sin contraseña) selecciona pagar o confirmar en `PagoReservaPanel.vue` (`Módulo Web Comprador`), enviando la petición vía `Cliente OpenAPI` a `AdaptadorWebComprador`.
   - `AdaptadorWebComprador` valida el DTO Pydantic e invoca `ProcesarPagoPort.procesar_pago(ProcesarPagoComando(reserva_id=reserva_id))`.
   - `ProcesarPago` consulta `ahora = reloj.ahora()` vía `Reloj` y ejecuta la **fase transaccional** en `GestorTransacciones`:
     - Adquiere bloqueo pesimista sobre la `Reserva` en `RepositorioReservas` (`SELECT ... FOR UPDATE`).
     - Verifica existencia de la reserva, consulta `Evento` en `RepositorioEventos` y pagos existentes en `RepositorioPagos`, validando: ausencia de pago `pendiente` o `aprobado`, ausencia de `reembolsado`/`anulada`, vigencia (`ahora < expira_en`) y evento `publicado` sin iniciar (`ahora < fecha_hora_inicio`).
     - Si `monto_total_cop == 0`: confirma la `Reserva`, la actualiza **sin invocar `PasarelaPago`** y confirma la transacción (`COMMIT`).
     - Si `monto_total_cop > 0`: invoca `PasarelaPago.iniciar_pago(...)` por `monto_total_cop` (sin reconsultar `ServicioSIA`). Si falla técnicamente (`PasarelaPagoError`), termina sin crear `Pago` `pendiente` y retorna error controlado. Si responde `rechazado` o `pendiente`, guarda el `Pago` y confirma la transacción (`COMMIT`) manteniendo `Reserva` `vigente` con su `expira_en` intacta. Si responde `aprobado`, guarda `Pago`, confirma `Reserva` y confirma la transacción (`COMMIT`).
   - En la **fase post-*commit*** (ya fuera de `GestorTransacciones`), únicamente cuando la reserva quedó confirmada (`aprobado` o `0 COP`), `ProcesarPago` invoca `EmitirYEntregarBoletasPort` (`CU-08`), preservando el cobro confirmado ante cualquier error de emisión o mensajería.
2. **Consulta de estado de pago `pendiente`:**
   - Desde `PagoReservaPanel.vue`, `AdaptadorWebComprador` invoca `ProcesarPagoPort.consultar_estado_pago(reserva_id)`.
   - `ProcesarPago` obtiene `ahora = reloj.ahora()`, abre transacción en `GestorTransacciones`, bloquea la `Reserva` y verifica si existe un `Pago` `pendiente`. Si la reserva ya venció o el evento ya inició/canceló, termina sin confirmar delegando cualquier aprobación tardía a `CU-07`. Si sigue vigente y el evento abierto, llama a `PasarelaPago.consultar_estado(pago.referencia_externa)`, actualiza el `Pago` (`pendiente`, `rechazado` habilitando reintento, o `aprobado` confirmando la reserva) y confirma la transacción (`COMMIT`).
   - En **fase post-*commit*** (fuera de `GestorTransacciones`), si la consulta pasó el pago a `aprobado`, invoca `EmitirYEntregarBoletasPort` (`CU-08`).

---

## Datos

### Entidades y enumeraciones del dominio (`docs/vistas/01-logica.puml`)

- `EstadoPago` (`enum`): `pendiente`, `rechazado`, `aprobado`, `reembolsado`.
- `Pago`: `id: UUID`, `reserva_id: UUID`, `proveedor_pasarela: str`, `referencia_externa: str`, `monto_cop: Decimal` (entero COP `> 0` para pasarela), `estado: EstadoPago`, `creado_en: datetime` (UTC), `actualizado_en: datetime` (UTC).
- `Reserva`: `estado: EstadoReserva` (`vigente` → `confirmada`), `monto_total_cop: Decimal`, `expira_en: datetime` (UTC, inmutable ante rechazos/pendientes).
- `Evento`: `estado: EstadoEvento`, `fecha_hora_inicio: datetime` (UTC).
- `Comprador`: `documento`, `correo`, `celular` (entregados a `EmitirYEntregarBoletasPort` junto con `Reserva` y `Pago | None`).

### Tablas del modelo relacional (`PostgreSQL`, `src/backend/db/migrations/`)

Reutiliza `eventos`, `compradores`, `reservas`, `pagos` (`uq_pago_pendiente_reserva`) y `boletas` (`pago_id` ya anulable según `002_reservas_pagos_boletas.sql` y `ADR-002`) definidas en `001`–`003`, añadiendo `004_cu06_pagos_indices.sql`:

- **`pagos`**:
  - `CREATE UNIQUE INDEX uq_pago_aprobado_reserva ON pagos (reserva_id) WHERE estado = 'aprobado'` (refuerzo en BD de `0%` cobros duplicados).
  - `CREATE UNIQUE INDEX uq_pagos_proveedor_referencia ON pagos (proveedor_pasarela, referencia_externa)` (unicidad por referencia externa de proveedor para `CU-06`/`CU-07`).
  - `CREATE INDEX idx_pagos_reserva_estado ON pagos (reserva_id, estado, creado_en DESC)`.

---

## Fuera de alcance

- Recepción asíncrona / *webhook* de confirmación tardía tras el vencimiento de los 10 minutos o tras el inicio del evento, revalidación atómica de cupo y reembolso automático (`CU-07`).
- Implementación completa de generación criptográfica de códigos CSPRNG, renderizado de imágenes `CodigoQR` y entrega por `ServicioMensajeria` (`CU-08`, más allá de declarar y consumir `EmitirYEntregarBoletasPort` fuera de la transacción de `CU-06`).
- Planificador periódico de liberación de reservas vencidas (`CU-09`) y cancelación de eventos con reembolsos masivos (`CU-10`).
- Integración real con pasarelas financieras productivas o almacenamiento de tarjetas/datos sensibles bancarios (`docs/vision.md`, `SUP-02`).
- Suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR ni en las reglas de negocio para implementar `CU-06`: las tres aclaraciones de `0 COP`, consulta de pagos `pendiente` y fallas técnicas de pasarela quedaron resueltas en `specs/006-procesar-pago/spec.md`, las decisiones de arquitectura hexagonal (DIP sin `medio_pago_simulado` en el núcleo y emisión post-*commit*), PostgreSQL/bloqueos, puerto `Reloj`, inyección por configuración de `PasarelaPago`, máquina de estados de `Pago`, flujo sin cuentas y stack FastAPI/Vue 3 están cubiertas en `ADR-001` a `ADR-007`, y los componentes coinciden con `docs/vistas/01-logica.puml` y `docs/vistas/03-desarrollo.puml`.

*(Nota de actualización: los ADRs y `docs/arquitectura.md` fueron consolidados en estado `Aceptado` el `01/12/2026`; `docs/vistas/secuencias/cu06-procesar-pago.puml` continúa pendiente en Iteración 1, y al implementar `CU-08` se conectará `EmitirYEntregarBoletas` al puerto `EmitirYEntregarBoletasPort` definido aquí sin modificar `ProcesarPago`.)*
