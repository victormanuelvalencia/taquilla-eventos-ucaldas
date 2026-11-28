# Plan: 006 procesar-pago

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.puml`, `docs/vistas/03-desarrollo.puml`, los planes previos `specs/001` a `005` y `specs/006-procesar-pago/spec.md` (`docs/arquitectura.md` continúa en construcción en Semana 0 y `docs/vistas/secuencias/cu06-procesar-pago.puml` aún no existe en `docs/vistas/`).

## Decisiones que aplican

- **ADR-001 (`Propuesto`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica aislar completamente las entidades e invariantes de pago y confirmación de reserva (`Pago`, `EstadoPago`, `Reserva`, `EstadoReserva`, `Evento`, `Excepciones`), los puertos (`ProcesarPagoPort`, `EmitirYEntregarBoletasPort`, `PasarelaPago`, `RepositorioPagos`, `RepositorioReservas`, `RepositorioEventos`, `GestorTransacciones`, `Reloj`) y el caso de uso (`ProcesarPago`) dentro de `backend/src/core/`, sin importaciones hacia FastAPI, Pydantic, `psycopg` ni proveedores de pago. `AdaptadorWebComprador`, `RepositorioPagosPostgres`, `PasarelaSimuladaA`/`PasarelaSimuladaB` y `RelojSistema`/`RelojControlable` se conectan exclusivamente a través de puertos en `backend/src/config/bootstrap.py`, bajo verificación de `import-linter`.

- **ADR-002 (`Propuesto`) — Base de datos PostgreSQL y bloqueo pesimista:**
  Implica ejecutar el inicio/reintento de pago, la confirmación gratuita de `0 COP` y la consulta de actualización de pagos `pendiente` dentro de una transacción ACID (`READ COMMITTED`) en PostgreSQL mediante `GestorTransaccionesPostgres` (`psycopg` v3 y SQL parametrizado):
  1. Bloquear de forma pesimista la fila de la reserva (`SELECT ... FROM reservas WHERE id = %s FOR UPDATE`) para serializar peticiones concurrentes de pago sobre la misma `Reserva` (`0%` cobros duplicados, `EAC-04`), sin bloquear `localidades` ni afectar a otros compradores.
  2. Reutilizar el esquema de `pagos` de `002_reservas_pagos_boletas.sql` (`CU-03-T03`) con el índice único parcial `uq_pago_pendiente_reserva ON pagos (reserva_id) WHERE estado = 'pendiente'` y añadir `004_cu06_pagos_indices_y_gratuitas.sql` con `uq_pago_aprobado_reserva ON pagos (reserva_id) WHERE estado = 'aprobado'`, índice único `(proveedor_pasarela, referencia_externa)` e índice de consulta por `(reserva_id, estado, creado_en DESC)`, además de hacer anulable `boletas.pago_id` para respaldar boletas de localidades gratuitas (`0 COP`) sin registrar pagos ficticios en pasarela.

- **ADR-003 (`Propuesto`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-06` consume `Reloj.ahora() -> datetime` (UTC consciente de zona horaria, sin llamadas a `datetime.now()` ni `time.time()` en `core/` ni `NOW()` en SQL):
  - Verifica vigencia estricta de la reserva (`estado == vigente and ahora < expira_en`).
  - Verifica cierre automático de pagos al inicio del evento (`estado == publicado and ahora < fecha_hora_inicio`), rechazando incluso reservas cuya ventana de 10 minutos no haya terminado cuando llega la hora de inicio.
  - Conserva inalterada la `expira_en` original ante pagos `rechazado` o `pendiente` y asigna `creado_en`/`actualizado_en` de `Pago` desde `Reloj`.
  - Al consultar un pago `pendiente`, si `ahora >= expira_en` o `ahora >= fecha_hora_inicio`, `CU-06` no confirma la compra y delega cualquier aprobación tardía a `CU-07`.
  Permite demostrar determinísticamente vencimientos y cierres en `< 2 min` con `RELOJ_MODO=controlable` y `AdaptadorDemoReloj` (`EAC-03`).

- **ADR-004 (`Propuesto`) — Inyección por configuración de proveedores externos (`PasarelaPago`):**
  Define el puerto agnóstico `PasarelaPago` en `backend/src/core/ports/out/pasarela_pago.py` (`iniciar_pago(...)`, `consultar_estado(...)`, `solicitar_reembolso(...)`, `nombre_proveedor()` y excepción técnica `PasarelaPagoError`, usando tipos propios del dominio `SolicitudCobro` y `ResultadoPago`). Implementa al menos dos adaptadores intercambiables en `backend/src/adapters/out/payments/`: `PasarelaSimuladaA` (`simulada_a`) y `PasarelaSimuladaB` (`simulada_b`), seleccionados en `bootstrap.py` mediante `PASARELA_PAGO` en `.env` con **0 archivos modificados en el núcleo** (`RT-02`, `EAC-02`, `SUP-02`).

- **ADR-005 (`Propuesto`) — Máquina de estados de `Pago`, prevención de doble cobro y manejo de fallas:**
  Implementa la máquina de estados en `Pago`: `pendiente -> aprobado | rechazado | reembolsado`, `aprobado -> reembolsado` (solo en `CU-10`), con `rechazado` y `reembolsado` como estados terminales. Aplica las reglas acordadas en `specs/006-procesar-pago/spec.md`:
  - Bloquea nuevos cobros si existe un `Pago` `pendiente` (confirmado por la pasarela con `referencia_externa`) o `aprobado` (`EAC-04`), y permite múltiples reintentos si los intentos previos quedaron en `rechazado` mientras la reserva esté vigente y el evento abierto.
  - Mantiene intacto `monto_total_cop` fijado en la `Reserva` (incluyendo descuento SIA de `CU-05` sin recalcularlo).
  - En localidades gratuitas (`monto_total_cop == 0`), confirma la reserva y ordena emitir boletas vía `EmitirYEntregarBoletasPort` sin invocar `PasarelaPago`.
  - Permite consultar/refrescar el estado de un pago `pendiente` vía `PasarelaPago.consultar_estado(...)` únicamente mientras `reserva.esta_vigente(ahora)` y `evento.esta_abierto_para_ventas(ahora)`.
  - Ante falla técnica o *timeout* de `PasarelaPago` al iniciar un cobro (sin respuesta válida ni `referencia_externa`), no registra un `Pago` `pendiente`, mantiene la reserva `vigente` hasta su `expira_en` original y retorna error controlado para reintento inmediato.

- **ADR-006 (`Propuesto`) — Flujo sin cuentas ni contraseñas e integración con emisión QR (`CU-08`):**
  Mantiene el acceso sin registro ni contraseñas desde la creación de la reserva hasta el pago (`EAC-06`). Cuando un pago pasa a `aprobado` (en primer intento, reintento o consulta de `pendiente`) o se confirma una reserva gratuita de `0 COP`, `ProcesarPago` invoca `EmitirYEntregarBoletasPort` (`CU-08`) entregándole `Reserva`, `Pago | None` y `Comprador` para generar y entregar las boletas con `CodigoQR`.

- **ADR-007 (`Propuesto`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`backend/src/core/`) en **Python 3.12+** stdlib pura (`@dataclass`, `typing.Protocol`, `enum.Enum`, `decimal.Decimal`, `datetime`, `uuid`).
  - Los endpoints HTTP en **FastAPI + Uvicorn** con DTOs **Pydantic** en `AdaptadorWebComprador`, manteniendo respuestas locales `< 2 s` (`EAC-06`).
  - La persistencia transaccional y bloqueos con **`psycopg` (v3)** y SQL explícito parametrizado.
  - La interfaz de pago, confirmación gratuita de `0 COP`, reintento y consulta de estado `pendiente` en **Vue 3 (Composition API) + TypeScript + Vite** (`vue-router` + `Pinia`) dentro del **Módulo Web Comprador** (`frontend/src/modules/comprador/`).
  - Verificación estática (`import-linter`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), ampliación de `scripts/datos_demo.py` más utilidad de concurrencia de pagos y validación escenario por escenario en `validacion.md` (`RT-07`, `SUP-05`).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/vistas/03-desarrollo.puml` y `docs/vistas/01-logica.puml` (construyendo sobre la base de `CU-01` a `CU-05`):

### 1. Núcleo (`backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`backend/src/core/domain/`):**
  - `EstadoPago` (`enum`: `pendiente`, `rechazado`, `aprobado`, `reembolsado`) y `Pago` (`backend/src/core/domain/pago.py`): `@dataclass` con atributos de `01-logica.puml` (`id`, `reserva_id`, `proveedor_pasarela`, `referencia_externa`, `monto_cop`, `estado`, `creado_en`, `actualizado_en`) y métodos `aprobar(ahora)`, `rechazar(ahora)`, `reembolsar(ahora)` y `bloquea_reintento()` (`estado in {pendiente, aprobado}`), validando transiciones permitidas y prohibiendo cambios sobre estados terminales (`rechazado`, `reembolsado`).
  - `Reserva` (`backend/src/core/domain/reserva.py`): completa `puede_iniciar_pago(ahora, evento) -> bool` (`self.esta_vigente(ahora) and evento.esta_abierto_para_ventas(ahora)`) y `confirmar() -> None` (transiciona `vigente` → `confirmada` sin alterar `expira_en` ni `monto_total_cop`).
  - `Evento` (`evento.py`): reutiliza `esta_abierto_para_ventas(ahora)` (`estado == publicado and ahora < fecha_hora_inicio`).
  - `Excepciones` (`excepciones.py`): agrega excepciones puras de dominio para reserva inexistente, reserva vencida/anulada/ya confirmada, pago bloqueado por intento `pendiente` o `aprobado`, evento cancelado o ventas/pagos cerrados por hora de inicio, y error de comunicación con pasarela de pago.

- **Puertos de entrada (`backend/src/core/ports/in_/`):**
  - `ProcesarPagoPort` (`procesar_pago_port.py`, `typing.Protocol`, `CU-06`): define `ProcesarPagoComando` (`reserva_id`, `medio_pago_simulado: str | None = None`), `ResultadoProcesoPago` (`reserva_id`, `reserva_estado`, `expira_en`, `monto_total_cop`, `pago_id`, `pago_estado`, `proveedor_pasarela`, `referencia_externa`, `boletas_emitidas`, `mensaje`) y operaciones:
    - `procesar_pago(comando: ProcesarPagoComando) -> ResultadoProcesoPago`
    - `consultar_estado_pago(reserva_id: UUID) -> ResultadoProcesoPago`
  - `EmitirYEntregarBoletasPort` (`emitir_y_entregar_boletas_port.py`, `typing.Protocol`, `CU-08`): declara el contrato de entrada `emitir_y_entregar(reserva: Reserva, pago: Pago | None, comprador: Comprador) -> list[Boleta]` (con la entidad mínima o contrato acordado de `Boleta`/`CodigoQR` conforme a `01-logica.puml` y `03-desarrollo.puml`, listo para ser implementado en `CU-08`).

- **Puertos de salida (`backend/src/core/ports/out/`):**
  *(Exactamente los indicados en `docs/vistas/03-desarrollo.puml` para `CU-06`)*:
  - `PasarelaPago` (`pasarela_pago.py`, `typing.Protocol`): define `SolicitudCobro`, `ResultadoPago` (`estado: EstadoPago`, `proveedor_pasarela: str`, `referencia_externa: str`, `detalle: str | None`), `PasarelaPagoError` (para fallas técnicas o *timeouts*) y operaciones `iniciar_pago(solicitud: SolicitudCobro) -> ResultadoPago`, `consultar_estado(referencia_externa: str) -> ResultadoPago`, `solicitar_reembolso(...)` y `nombre_proveedor() -> str`.
  - `RepositorioPagos` (`repositorio_pagos.py`, `typing.Protocol`): operaciones `listar_pagos_reserva(reserva_id: UUID) -> list[Pago]`, `obtener_pago_pendiente_reserva(reserva_id: UUID) -> Pago | None`, `guardar_pago(pago: Pago) -> None` y `actualizar_pago(pago: Pago) -> None`.
  - `RepositorioReservas` (`repositorio_reservas.py`): extiende con `obtener_reserva_para_actualizacion(reserva_id: UUID) -> tuple[Reserva, Comprador] | None` (`FOR UPDATE` en transacción) y `actualizar_reserva(reserva: Reserva) -> None`.
  - `RepositorioEventos`, `GestorTransacciones` y `Reloj`: reutilizan `obtener_evento`, `ejecutar_en_transaccion` y `ahora() -> datetime` (UTC).

- **Casos de uso (`backend/src/core/application/`):**
  - `ProcesarPago` (`procesar_pago.py`, `CU-06`): implementa `ProcesarPagoPort` orquestando `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioPagos`, `PasarelaPago`, `Reloj` y `EmitirYEntregarBoletasPort` (`CU-08`):
    - **En `procesar_pago(comando)`:**
      1. Obtiene `ahora = reloj.ahora()`.
      2. Abre transacción vía `GestorTransacciones` y bloquea la `Reserva` (`obtener_reserva_para_actualizacion`), validando que exista.
      3. Consulta el `Evento` y pagos existentes de la reserva (`listar_pagos_reserva`).
      4. Valida reglas de estado y tiempo: si algún pago está `aprobado` o la reserva `confirmada`, bloquea; si algún pago está `pendiente`, bloquea (`EAC-04`); si el pago previo quedó `reembolsado` o la reserva `anulada`, rechaza; si `not reserva.esta_vigente(ahora)`, rechaza por vencimiento de 10 minutos; si `evento.estado == cancelado` o `not evento.esta_abierto_para_ventas(ahora)`, rechaza por cancelación o cierre de ventas.
      5. Si `reserva.monto_total_cop == 0`: confirma la reserva (`reserva.confirmar()`), persiste la actualización y llama a `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, None, comprador)` **sin invocar `PasarelaPago`**.
      6. Si `reserva.monto_total_cop > 0`: invoca `pasarela_pago.iniciar_pago(SolicitudCobro(...))` por el `monto_total_cop` exacto fijado en la reserva (sin consultar SIA).
         - Si `PasarelaPago` lanza `PasarelaPagoError`: no registra `Pago`, mantiene la `Reserva` `vigente` con su `expira_en` original y propaga el error controlado para reintento inmediato.
         - Si responde `rechazado`: crea `Pago(estado=rechazado, ...)` y lo persiste manteniendo `Reserva` `vigente` con su `expira_en` original.
         - Si responde `pendiente`: crea `Pago(estado=pendiente, ...)` con su `referencia_externa` y lo persiste manteniendo `Reserva` `vigente` con su `expira_en` original.
         - Si responde `aprobado`: crea `Pago(estado=aprobado, ...)`, confirma la reserva (`reserva.confirmar()`), persiste ambos e invoca `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, pago, comprador)`.
    - **En `consultar_estado_pago(reserva_id)`:**
      1. Obtiene `ahora = reloj.ahora()`, bloquea la `Reserva` en transacción y consulta el `Evento` y los `Pago`s de la reserva.
      2. Si la reserva ya está `confirmada` (o existe `Pago` `aprobado`), retorna estado confirmado idempotente.
      3. Si no existe `Pago` `pendiente`, retorna el estado actual sin consultar la pasarela.
      4. Si existe `Pago` `pendiente`, verifica `reserva.esta_vigente(ahora)` y `evento.esta_abierto_para_ventas(ahora)`. Si la reserva ya venció (`ahora >= expira_en`), fue anulada, o el evento ya inició (`ahora >= fecha_hora_inicio`) o fue cancelado, **no confirma la compra** ni habilita reintentos, delegando cualquier aprobación posterior a `CU-07`.
      5. Si sigue vigente y el evento abierto, consulta `pasarela_pago.consultar_estado(pago.referencia_externa)` (si falla técnicamente, mantiene el pago `pendiente` y retorna error controlado):
         - Si sigue `pendiente`: mantiene `Pago` `pendiente` y bloqueo de reintentos.
         - Si pasó a `rechazado`: llama `pago.rechazar(ahora)` y persiste, habilitando reintento hasta `expira_en`.
         - Si pasó a `aprobado`: llama `pago.aprobar(ahora)`, confirma la reserva (`reserva.confirmar()`), persiste ambos e invoca `EmitirYEntregarBoletasPort.emitir_y_entregar(reserva, pago, comprador)`.

### 2. Adaptadores (`backend/src/adapters/` y `frontend/`)

- **Web (`backend/src/adapters/in_/http/` y `frontend/`):**
  - **Backend HTTP (`backend/src/adapters/in_/http/`):**
    - `AdaptadorWebComprador` (`adaptador_web_comprador.py`, `esquemas_comprador.py`, `errores_http.py`): agrega endpoints públicos sin contraseña:
      - `POST /api/comprador/reservas/{reserva_id}/pagos` (procesa/reintenta pago o confirma reserva gratuita de `0 COP`, recibiendo DTO opcional de simulación de medio de pago).
      - `POST /api/comprador/reservas/{reserva_id}/pagos/consultar` (o `GET` de estado con refresco ante pasarela cuando hay pago `pendiente`) para consultar/actualizar el estado del pago pendiente dentro de la vigencia.
      Traduce excepciones de dominio a códigos HTTP claros (`404` reserva inexistente, `409` pago pendiente/confirmado/reserva vencida/anulada/evento cerrado o cancelado, `502`/`503` falla técnica de pasarela permitiendo reintento) y formatea fechas en `America/Bogota`.
  - **Frontend Web (`frontend/`):**
    - `Cliente OpenAPI` (`frontend/src/api/comprador.ts`): agrega `procesarPagoReserva(...)` y `consultarEstadoPagoReserva(...)` con manejo uniforme de errores.
    - `Módulo Web Comprador` (`frontend/src/modules/comprador/`): extiende `store.ts`, `ReservaConfirmadaPanel.vue` y `EventoPublicoDetalleView.vue` incorporando `PagoReservaPanel.vue` (flujo sin contraseña: botón de confirmación gratuita si `monto_total_cop === 0` sin selector de pasarela; selección de resultado de pasarela simulada para demostración y botón de pago/reintento cuando está `vigente` o `rechazado`; bloqueo de botón de pago y acción "Consultar estado del pago" cuando está `pendiente`; mensaje de error controlado ante falla técnica habilitando reintento inmediato; visualización del estado confirmado y boletas/confirmación recibida; actualización de estado al mover `DemoRelojBar.vue`).
- **Persistencia relacional (`backend/src/adapters/out/persistence/`):**
  - `RepositorioPagosPostgres` (`repositorio_pagos_postgres.py`): implementa `RepositorioPagos` con `psycopg` v3 y SQL parametrizado, traduciendo colisiones sobre `uq_pago_pendiente_reserva` y `uq_pago_aprobado_reserva` a excepciones controladas de doble cobro (`EAC-04`).
  - `RepositorioReservasPostgres` (`repositorio_reservas_postgres.py`): implementa `obtener_reserva_para_actualizacion` (`SELECT ... FROM reservas r JOIN compradores c ... WHERE r.id = %s FOR UPDATE`) y `actualizar_reserva`.
- **Pasarelas de pago (`backend/src/adapters/out/payments/`):**
  - `PasarelaSimuladaA` (`pasarela_simulada_a.py`, `PASARELA_PAGO=simulada_a`): primera implementación simulada (por ejemplo, *WompiMock* con prefijo `REF-A-`) configurable por entorno y token de simulación en demo para devolver `aprobado`, `rechazado`, `pendiente`, lanzar `PasarelaPagoError` (falla/timeout) y resolver consultas de `consultar_estado`.
  - `PasarelaSimuladaB` (`pasarela_simulada_b.py`, `PASARELA_PAGO=simulada_b`): segunda implementación independiente (por ejemplo, *PayUMock* con formato propio `REF-B-` y estructura interna distinta) implementando exactamente el mismo puerto `PasarelaPago` para verificar `EAC-02` cambiando solo `.env`.
- **Reloj (`backend/src/adapters/out/clock/`):**
  - Reutiliza `RelojSistema` y `RelojControlable` (`CU-03`).
- **SIA / Mensajería / QR:**
  - `ServicioSIA` no interviene en `CU-06` (`monto_total_cop` ya viene fijado en `Reserva`).
  - `ServicioMensajeria`, `GeneradorCodigoSeguro` y `GeneradorQR` son consumidos por `CU-08` detrás de `EmitirYEntregarBoletasPort` (no directamente por `ProcesarPago`).

### 3. Composición / Configuración e Infraestructura de Soporte

- **`backend/src/config/bootstrap.py` (*Composition Root*):** lee `PASARELA_PAGO` (`simulada_a` | `simulada_b`), instancia la pasarela activa (y mantiene registro para futuras consultas/reembolsos según `ADR-004`), instancia `RepositorioPagosPostgres` y `ProcesarPago`, conecta `EmitirYEntregarBoletasPort` (integrando `EmitirYEntregarBoletas` al construirse `CU-08`, o un adaptador puente mínimo en `config/` mientras `CU-08` se implementa sin modificar `core/`) e inyecta `ProcesarPagoPort` en `AdaptadorWebComprador`.
- **`backend/db/migrations/004_cu06_pagos_indices_y_gratuitas.sql`:** añade `uq_pago_aprobado_reserva`, `uq_pagos_proveedor_referencia`, `idx_pagos_reserva_estado` y `ALTER TABLE boletas ALTER COLUMN pago_id DROP NOT NULL`.
- **`scripts/datos_demo.py` y `scripts/validar_concurrencia_pagos.py`:** añaden reservas de demostración (vigente pagable, vigente gratuita `0 COP`, vigente con descuento SIA, con pago `rechazado`, con pago `pendiente`, `confirmada` con pago `aprobado`, `anulada`, con pago `reembolsado` y próxima a vencer respecto al inicio del evento) y script puntual de concurrencia disparando peticiones paralelas de pago sobre la misma reserva (`EAC-04`).
- **`.env.example` y `README.md`:** documentan `PASARELA_PAGO=simulada_a|simulada_b`, `PASARELA_ESTADO_DEFECTO` y las instrucciones de validación del intercambio de pasarela (`EAC-02`) y concurrencia (`EAC-04`).

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/006-procesar-pago/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Procesar pago aprobado en el primer intento y emitir boletas con código QR | `Módulo Web Comprador` (`PagoReservaPanel`), `Cliente OpenAPI`, `AdaptadorWebComprador`, `ProcesarPagoPort`, `ProcesarPago`, `Pago`, `Reserva.confirmar()`, `PasarelaPago`, `PasarelaSimuladaA`/`B`, `EmitirYEntregarBoletasPort` (`CU-08`), `GestorTransaccionesPostgres`, `RepositorioPagosPostgres`, `RepositorioReservasPostgres`, `Reloj` |
| 2. Cobrar exactamente el monto fijado con descuento del SIA en la reserva sin recalcularlo al pagar | `ProcesarPago` (usa `reserva.monto_total_cop` sin invocar `ServicioSIA`), `PasarelaPago`, `Pago`, `Reserva`, `AdaptadorWebComprador` |
| 3. Confirmar reserva de una localidad gratuita de precio cero en COP sin invocar la pasarela de pago | `ProcesarPago` (atajo `monto_total_cop == 0`), `Reserva.confirmar()`, `EmitirYEntregarBoletasPort` (`pago=None`), `004_cu06_pagos_indices_y_gratuitas.sql` (`pago_id` anulable), `PagoReservaPanel` |
| 4. Registrar pago rechazado manteniendo la reserva vigente con su plazo original de 10 minutos | `Pago` (`EstadoPago.rechazado`), `ProcesarPago`, `PasarelaSimuladaA`/`B`, `RepositorioPagosPostgres`, `Reserva` (conserva `expira_en`), `PagoReservaPanel` |
| 5. Reintentar pago después de un intento rechazado y aprobar dentro del plazo vigente | `Pago.bloquea_reintento()`, `Reserva.puede_iniciar_pago()`, `ProcesarPago`, `PasarelaPago`, `RepositorioPagosPostgres`, `EmitirYEntregarBoletasPort`, `PagoReservaPanel` |
| 6. Permitir múltiples reintentos mientras la reserva siga vigente y los intentos previos hayan sido rechazados | `ProcesarPago` (verifica ausencia de `pendiente`/`aprobado` sin tope arbitrario), `Pago.bloquea_reintento()`, `RepositorioPagosPostgres`, `PagoReservaPanel` |
| 7. Registrar pago pendiente manteniendo vigente el plazo original de 10 minutos sin emitir boletas | `Pago` (`EstadoPago.pendiente`), `ProcesarPago`, `PasarelaPago`, `RepositorioPagosPostgres`, `Reserva` (conserva `expira_en`), `PagoReservaPanel` |
| 8. Reintentar tras pago rechazado y quedar en estado pendiente conservando el plazo original y bloqueando futuros reintentos | `ProcesarPago`, `Pago.bloquea_reintento()`, `RepositorioPagosPostgres` (`uq_pago_pendiente_reserva`), `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 9. Consultar un pago pendiente que continúa pendiente mientras la reserva sigue vigente | `ProcesarPagoPort.consultar_estado_pago()`, `ProcesarPago`, `PasarelaPago.consultar_estado()`, `PasarelaSimuladaA`/`B`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 10. Consultar un pago pendiente que pasó a rechazado y habilitar reintento dentro del plazo vigente | `ProcesarPago.consultar_estado_pago()`, `Pago.rechazar()`, `PasarelaPago.consultar_estado()`, `RepositorioPagosPostgres`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 11. Consultar un pago pendiente que pasó a aprobado dentro del plazo vigente y emitir boletas con código QR | `ProcesarPago.consultar_estado_pago()`, `Pago.aprobar()`, `Reserva.confirmar()`, `PasarelaPago.consultar_estado()`, `EmitirYEntregarBoletasPort`, `RepositorioPagosPostgres`, `RepositorioReservasPostgres` |
| 12. No confirmar compra al consultar un pago pendiente cuando la reserva ya venció | `ProcesarPago.consultar_estado_pago()`, `Reserva.esta_vigente(ahora)`, `Reloj`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 13. No confirmar compra al consultar un pago pendiente cuando el evento ya alcanzó su hora de inicio | `ProcesarPago.consultar_estado_pago()`, `Evento.esta_abierto_para_ventas(ahora)`, `Reloj`, `AdaptadorWebComprador`, `PagoReservaPanel` |
| 14. EAC-04 - Bloquear reintento de pago sobre una reserva con pago en estado pendiente evitando doble cobro | `Pago.bloquea_reintento()`, `ProcesarPago`, `GestorTransaccionesPostgres`, `RepositorioReservasPostgres` (`FOR UPDATE`), `RepositorioPagosPostgres`, `002` (`uq_pago_pendiente_reserva`), `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 15. EAC-04 - Evitar cobros duplicados ante solicitudes concurrentes de pago sobre la misma reserva | `GestorTransaccionesPostgres`, `RepositorioReservasPostgres` (`SELECT ... FROM reservas WHERE id = %s FOR UPDATE`), `uq_pago_pendiente_reserva`, `uq_pago_aprobado_reserva`, `ProcesarPago`, `scripts/validar_concurrencia_pagos.py` |
| 16. Bloquear nuevo intento de pago cuando la reserva ya está confirmada con un pago aprobado | `Pago.bloquea_reintento()`, `Reserva`, `ProcesarPago`, `uq_pago_aprobado_reserva`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 17. Rechazar pago de una reserva inexistente | `ProcesarPago`, `RepositorioReservasPostgres`, `Excepciones`, `AdaptadorWebComprador` (`404`) |
| 18. Rechazar pago cuando la reserva alcanzó o superó su plazo de vigencia de 10 minutos | `Reserva.esta_vigente(ahora)`, `Reloj`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 19. Rechazar reintento tras un pago rechazado cuando ya venció el plazo de 10 minutos | `Reserva.puede_iniciar_pago(ahora, evento)`, `Reloj`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 20. Rechazar pago de una reserva en estado anulada | `Reserva.esta_vigente(ahora)`, `ProcesarPago`, `Excepciones`, `AdaptadorWebComprador` (`409`) |
| 21. Rechazar pago de una reserva cuyo pago previo está en estado reembolsado | `Pago` (`reembolsado` terminal), `ProcesarPago`, `RepositorioPagosPostgres`, `AdaptadorWebComprador` (`409`) |
| 22. Rechazar pago desde la hora de inicio del evento aunque no hayan transcurrido los 10 minutos de la reserva | `Evento.esta_abierto_para_ventas(ahora)`, `Reserva.puede_iniciar_pago(ahora, evento)`, `Reloj`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 23. Rechazar pago cuando el evento asociado se encuentra en estado cancelado | `Evento.esta_abierto_para_ventas(ahora)`, `ProcesarPago`, `AdaptadorWebComprador` (`409`), `PagoReservaPanel` |
| 24. Manejar falla técnica o tiempo de espera agotado de la pasarela de pago sin bloquear el reintento inmediato | `PasarelaPagoError`, `PasarelaSimuladaA`/`B`, `ProcesarPago` (no registra `pendiente`, mantiene reserva `vigente`), `AdaptadorWebComprador` (`502`/`503`), `PagoReservaPanel` |
| 25. Permitir reintentar de inmediato tras una falla técnica de la pasarela y aprobar al restablecerse la comunicación | `ProcesarPago`, `PasarelaSimuladaA`/`B`, `RepositorioPagosPostgres` (sin `pendiente` previo), `EmitirYEntregarBoletasPort`, `PagoReservaPanel` |
| 26. EAC-02 - Sustituir la pasarela de pago por configuración sin modificar el núcleo | `PasarelaPago`, `PasarelaSimuladaA`, `PasarelaSimuladaB`, `bootstrap.py` (`PASARELA_PAGO`), `.env.example`, verificación con `git log` |
| 27. EAC-03 - Verificar de forma determinista el vencimiento de 10 minutos y el cierre de pagos al inicio del evento con reloj controlable | `Reloj`, `RelojControlable`, `AdaptadorDemoReloj` (`/api/demo/reloj`), `DemoRelojBar`, `ProcesarPago`, `Reserva.puede_iniciar_pago()` |
| 28. EAC-06 - Completar pago aprobado sin contraseña y entregar boletas con código QR en menos de 2 segundos | `PagoReservaPanel`, `AdaptadorWebComprador` (ruta pública), `ProcesarPago`, `PasarelaSimuladaA`/`B`, `EmitirYEntregarBoletasPort`, índices de `004_cu06_pagos_indices_y_gratuitas.sql` |

---

## Flujo

`CU-06` es un caso de uso primario en `docs/drivers.md` (`ESC-02`), aunque su diagrama `docs/vistas/secuencias/cu06-procesar-pago.puml` aún no existe en `docs/vistas/` en Semana 0. Siguiendo `docs/vistas/03-desarrollo.puml`, `ADR-002`, `ADR-003`, `ADR-004`, `ADR-005` y `ADR-006`, el flujo es:

1. **Inicio o reintento de pago (y confirmación de `0 COP`):**
   - El **Comprador** (sin contraseña) selecciona pagar o confirmar en `PagoReservaPanel.vue` (`Módulo Web Comprador`), enviando la petición vía `Cliente OpenAPI` a `AdaptadorWebComprador`.
   - `AdaptadorWebComprador` valida el DTO Pydantic e invoca `ProcesarPagoPort.procesar_pago(comando)`.
   - `ProcesarPago` consulta `ahora = reloj.ahora()` vía `Reloj`, abre transacción con `GestorTransacciones` y adquiere bloqueo pesimista sobre la fila de la `Reserva` en `RepositorioReservas` (`SELECT ... FOR UPDATE`).
   - Verifica existencia de la reserva, consulta `Evento` en `RepositorioEventos` y pagos existentes en `RepositorioPagos`, validando: ausencia de pago `pendiente` o `aprobado`, ausencia de `reembolsado`/`anulada`, vigencia (`ahora < expira_en`) y evento `publicado` sin iniciar (`ahora < fecha_hora_inicio`).
   - Si `monto_total_cop == 0`: confirma la `Reserva`, la actualiza y llama directamente a `EmitirYEntregarBoletasPort` (`CU-08`) con `pago=None` sin invocar `PasarelaPago`.
   - Si `monto_total_cop > 0`: invoca `PasarelaPago.iniciar_pago(...)` por `monto_total_cop` (sin reconsultar `ServicioSIA`). Si falla técnicamente (`PasarelaPagoError`), termina sin crear `Pago` `pendiente` y retorna error controlado. Si responde `rechazado` o `pendiente`, guarda el `Pago` manteniendo `Reserva` `vigente` con su `expira_en` intacta. Si responde `aprobado`, guarda `Pago`, confirma `Reserva` e invoca `EmitirYEntregarBoletasPort` (`CU-08`).
2. **Consulta de estado de pago `pendiente`:**
   - Desde `PagoReservaPanel.vue`, `AdaptadorWebComprador` invoca `ProcesarPagoPort.consultar_estado_pago(reserva_id)`.
   - `ProcesarPago` obtiene `ahora = reloj.ahora()`, bloquea la `Reserva` en transacción y verifica si existe un `Pago` `pendiente`. Si la reserva ya venció o el evento ya inició/canceló, responde sin confirmar delegando cualquier aprobación tardía a `CU-07`. Si sigue vigente y el evento abierto, llama a `PasarelaPago.consultar_estado(pago.referencia_externa)` y actualiza el `Pago` (`pendiente`, `rechazado` habilitando reintento, o `aprobado` confirmando la reserva y llamando a `EmitirYEntregarBoletasPort`).

---

## Datos

### Entidades y enumeraciones del dominio (`docs/vistas/01-logica.puml`)

- `EstadoPago` (`enum`): `pendiente`, `rechazado`, `aprobado`, `reembolsado`.
- `Pago`: `id: UUID`, `reserva_id: UUID`, `proveedor_pasarela: str`, `referencia_externa: str`, `monto_cop: Decimal` (entero COP `> 0` para pasarela), `estado: EstadoPago`, `creado_en: datetime` (UTC), `actualizado_en: datetime` (UTC).
- `Reserva`: `estado: EstadoReserva` (`vigente` → `confirmada`), `monto_total_cop: Decimal`, `expira_en: datetime` (UTC, inmutable ante rechazos/pendientes).
- `Evento`: `estado: EstadoEvento`, `fecha_hora_inicio: datetime` (UTC).
- `Comprador`: `documento`, `correo`, `celular` (entregados a `EmitirYEntregarBoletasPort` junto con `Reserva` y `Pago | None`).

### Tablas del modelo relacional (`PostgreSQL`, `backend/db/migrations/`)

Reutiliza `eventos`, `compradores`, `reservas`, `pagos` (`uq_pago_pendiente_reserva`) y `boletas` definidas en `001_esquema_inicial.sql`, `002_reservas_pagos_boletas.sql` y `003_cu04_compradores_indices.sql`, añadiendo `004_cu06_pagos_indices_y_gratuitas.sql`:

- **`pagos`**:
  - `CREATE UNIQUE INDEX uq_pago_aprobado_reserva ON pagos (reserva_id) WHERE estado = 'aprobado'` (refuerzo en BD de `0%` cobros duplicados).
  - `CREATE UNIQUE INDEX uq_pagos_proveedor_referencia ON pagos (proveedor_pasarela, referencia_externa)` (unicidad por referencia externa de proveedor para `CU-06`/`CU-07`).
  - `CREATE INDEX idx_pagos_reserva_estado ON pagos (reserva_id, estado, creado_en DESC)`.
- **`boletas`**:
  - `ALTER TABLE boletas ALTER COLUMN pago_id DROP NOT NULL` (permite emitir boletas gratuitas de `0 COP` sin requerir registro de pago en pasarela).

---

## Fuera de alcance

- Recepción asíncrona / *webhook* de confirmación tardía tras el vencimiento de los 10 minutos o tras el inicio del evento, revalidación atómica de cupo y reembolso automático (`CU-07`).
- Implementación completa de generación criptográfica de códigos CSPRNG, renderizado de imágenes `CodigoQR` y entrega por `ServicioMensajeria` (`CU-08`, más allá de declarar y consumir `EmitirYEntregarBoletasPort`).
- Planificador periódico de liberación de reservas vencidas (`CU-09`) y cancelación de eventos con reembolsos masivos (`CU-10`).
- Integración real con pasarelas financieras productivas o almacenamiento de tarjetas/datos sensibles bancarios (`docs/vision.md`, `SUP-02`).
- Suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR ni en las reglas de negocio para implementar `CU-06`: las tres aclaraciones de `0 COP`, consulta de pagos `pendiente` y fallas técnicas de pasarela quedaron resueltas en `specs/006-procesar-pago/spec.md`, las decisiones de arquitectura hexagonal, PostgreSQL/bloqueos, puerto `Reloj`, inyección por configuración de `PasarelaPago`, máquina de estados de `Pago`, flujo sin cuentas y stack FastAPI/Vue 3 están cubiertas en `ADR-001` a `ADR-007`, y los componentes coinciden con `docs/vistas/01-logica.puml` y `docs/vistas/03-desarrollo.puml`.

*(Nota de proceso de Semana 0: los ADRs permanecen en estado `Propuesto` pendientes de consolidación al iniciar la Iteración 1, `docs/arquitectura.md` y `docs/vistas/secuencias/cu06-procesar-pago.puml` continúan pendientes en Semana 0, y al implementar `CU-08` se conectará `EmitirYEntregarBoletas` al puerto `EmitirYEntregarBoletasPort` definido aquí sin modificar `ProcesarPago`.)*
