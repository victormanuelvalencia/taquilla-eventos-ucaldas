# Plan: 004 crear-reserva

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.puml`, `docs/vistas/03-desarrollo.puml`, los planes previos `specs/001` a `003` y `specs/004-crear-reserva/spec.md` (`docs/arquitectura.md` continúa en construcción en Semana 0 y `docs/vistas/secuencias/cu04-crear-reserva.puml` aún no existe en `docs/vistas/`).

## Decisiones que aplican

- **ADR-001 (`Propuesto`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica aislar completamente las entidades e invariantes de reserva, comprador y beneficio institucional (`Comprador`, `EstadoVinculacionSIA`, `Reserva`, `EstadoReserva`, `Evento`, `Localidad`, `Excepciones`), los puertos (`CrearReservaPort`, `ConsultarDescuentoSIAPort`, `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas`, `ServicioSIA`, `Reloj`) y los casos de uso (`CrearReserva`, `ConsultarDescuentoSIA`) dentro de `backend/src/core/`, sin importaciones hacia FastAPI, Pydantic, `psycopg` ni adaptadores externos. El adaptador HTTP `AdaptadorWebComprador` y los adaptadores de salida (`GestorTransaccionesPostgres`, repositorios PostgreSQL, `SIASimulado`, `RelojSistema`/`RelojControlable`) se ensamblan exclusivamente en `backend/src/config/bootstrap.py`, garantizando la regla de dependencia verificada con `import-linter`.

- **ADR-002 (`Propuesto`) — Base de datos PostgreSQL y bloqueo pesimista para cero sobreventa:**
  Implica ejecutar toda la creación de una reserva dentro de una transacción ACID (`READ COMMITTED`) en PostgreSQL mediante `GestorTransaccionesPostgres` (`psycopg` v3 y SQL parametrizado), aplicando estrictamente el orden determinista de bloqueos para evitar *deadlocks* y garantizar `0%` de sobreventa (`EAC-01`, `RI-02`):
  1. Adquirir el bloqueo lógico transaccional `pg_advisory_xact_lock` sobre la clave determinista de `(evento_id, comprador_documento)` para serializar solicitudes concurrentes del mismo comprador entre cualquier localidad del evento (controlando el tope acumulado de 4 boletas y la unicidad del descuento SIA).
  2. Insertar de forma segura o bloquear el registro de `compradores` por `documento` (`INSERT ... ON CONFLICT (documento) DO NOTHING` + `SELECT correo, celular FROM compradores WHERE documento = %s FOR UPDATE`) para validar la consistencia exacta de contacto ante compradores recurrentes.
  3. Bloquear la fila de la localidad con `SELECT ... FROM localidades WHERE id = %s AND evento_id = %s FOR UPDATE`, serializando solicitudes simultáneas de múltiples compradores sobre los últimos cupos disponibles y validando pertenencia al evento.
  4. Contar atómicamente en la transacción las boletas emitidas y las reservas con `estado = 'vigente' AND expira_en > ahora` (con `ahora` proveniente de `Reloj`, nunca `NOW()` de PostgreSQL), validando `cupo_ocupado + cantidad <= aforo` y `acumulado_comprador + cantidad <= 4`.
  Reutiliza el esquema de `002_reservas_pagos_boletas.sql` (`CU-03-T03`) y añade `003_cu04_compradores_indices.sql` con restricciones `CHECK` de formato en `compradores` e índices por `(evento_id, comprador_documento)` en `reservas` y `boletas`.

- **ADR-003 (`Propuesto`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-04` consume `Reloj.ahora() -> datetime` (UTC consciente de zona horaria) sin llamadas a reloj físico en el núcleo (`ruff` prohíbe `datetime.now()`/`time.time()` en `core/`):
  - Verifica cierre automático de ventas (`ahora < evento.fecha_hora_inicio`).
  - Evalúa expiración *lazy* (`expira_en > ahora`) tanto para el cupo ocupado en la localidad como para el tope de 4 boletas y la liberación automática del beneficio SIA al vencer reservas anteriores (incluso con pago `pendiente`).
  - Asigna `creada_en = ahora` y `expira_en = ahora + timedelta(minutes=10)`.
  Permite validar vencimientos de 10 minutos y cierre a la hora de inicio en `< 2 minutos` con `RELOJ_MODO=controlable` y `AdaptadorDemoReloj` (`EAC-03`).

- **ADR-004 (`Propuesto`) — Inyección por configuración de proveedores externos (`ServicioSIA`):**
  Define el puerto `ServicioSIA` en `backend/src/core/ports/out/servicio_sia.py` (`consultar_vinculacion(documento: str) -> EstadoVinculacionSIA`) e implementa `SIASimulado` en `backend/src/adapters/out/sia/`, seleccionado mediante `SIA_PROVEEDOR=simulado` en `bootstrap.py` (con capacidad configurable de simular indisponibilidad técnica del SIA en demostración para verificar el respaldo a tarifa de público general sin modificar el núcleo). `PasarelaPago` y `ServicioMensajeria` no intervienen en `CU-04`.

- **ADR-005 (`Propuesto`) — Cobertura y liberación del beneficio institucional SIA:**
  Aplica la regla de `ADR-005`: el beneficio del descuento SIA en 1 boleta por evento se considera ocupado mientras exista una reserva `vigente` no expirada (`expira_en > ahora`) o `confirmada`, o una boleta pagada con descuento SIA para ese `(evento_id, comprador_documento)` cuando el precio de la localidad es `> 0 COP`. Si la reserva previa venció o fue `anulada`, el derecho al descuento SIA y los cupos del tope de 4 boletas quedan disponibles nuevamente para el mismo evento.

- **ADR-006 (`Propuesto`) — Flujo sin cuentas ni contraseñas:**
  Aplica el recorrido sin registro ni contraseñas (`EAC-06`), identificando al comprador únicamente mediante `documento`, `correo` y `celular`. La generación de `Boleta` y `CodigoQR` queda fuera de `CU-04` (pertenece a `CU-08` tras pago aprobado en `CU-06`/`CU-07`).

- **ADR-007 (`Propuesto`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`backend/src/core/`) en **Python 3.12+** con librería estándar (`@dataclass`, `typing.Protocol`, `decimal.Decimal` con `ROUND_HALF_EVEN` —redondeo bancario al entero par más cercano en COP—, `datetime`, `timedelta`, `uuid`, `re`).
  - Los endpoints HTTP en **FastAPI + Uvicorn** con DTOs **Pydantic** en `AdaptadorWebComprador`, sin duplicar reglas de negocio y garantizando tiempo de respuesta local `< 2 s` (`EAC-06`).
  - La persistencia transaccional y bloqueos con **`psycopg` (v3)** y SQL explícito parametrizado.
  - La interfaz web de reserva sin contraseña en **Vue 3 (Composition API) + TypeScript + Vite** (`vue-router` + `Pinia`), integrada en el **Módulo Web Comprador** (`frontend/src/modules/comprador/`).
  - Verificación estática (`import-linter`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), ampliación de `scripts/datos_demo.py` más utilidad de verificación concurrente para `EAC-01` (`ADR-002` línea 34) y validación escenario por escenario en `validacion.md` (`RT-07`, `SUP-05`).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/vistas/03-desarrollo.puml` y `docs/vistas/01-logica.puml` (construyendo sobre la base de `CU-01`, `CU-02` y `CU-03`):

### 1. Núcleo (`backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`backend/src/core/domain/`):**
  - `Comprador` (`backend/src/core/domain/comprador.py`): `@dataclass` con `documento: str`, `correo: str`, `celular: str` y método `validar_identificacion_sin_contrasena()`. Valida que ninguno sea vacío tras recorte de espacios, `documento` de `5` a `12` dígitos numéricos, `correo` con formato válido (`usuario@dominio.ext`), `celular` de `7` a `15` dígitos numéricos, y verifica coincidencia exacta de `correo` y `celular` cuando el documento ya existía previamente.
  - `EstadoVinculacionSIA` (`backend/src/core/domain/estado_vinculacion_sia.py`): objeto de valor con `es_estudiante: bool`, `es_egresado: bool` y métodos `porcentaje_descuento() -> Decimal` (`50` si `es_estudiante`, `30` si solo `es_egresado`, `0` si ninguno — sin acumular) y `calcular_descuento_una_boleta(precio_cop: Decimal) -> Decimal` (solo si `precio_cop > 0`, calculado sobre `1` boleta y redondeado al entero par más cercano en COP con `ROUND_HALF_EVEN`).
  - `EstadoReserva` (`enum`: `vigente`, `confirmada`, `vencida`, `anulada`) y `Reserva` (`backend/src/core/domain/reserva.py`): `@dataclass` con todos los atributos de `01-logica.puml` (`id`, `evento_id`, `localidad_id`, `comprador_documento`, `cantidad`, `monto_total_cop`, `aplico_descuento_sia`, `porcentaje_descuento_sia`, `estado`, `creada_en`, `expira_en`), validando `1 <= cantidad <= 4`, vigencia fija de 10 minutos (`expira_en = creada_en + timedelta(minutes=10)`), método `esta_vigente(ahora)` (`estado == EstadoReserva.vigente and expira_en > ahora`) y `puede_iniciar_pago(ahora, evento)`.
  - `Evento` y `Localidad` (`evento.py`, `localidad.py`): reutiliza `Evento.esta_abierto_para_ventas(ahora)` (`estado == publicado and ahora < fecha_hora_inicio`), `Localidad.calcular_cupo_disponible(...)` y `Localidad.tiene_cupo(cantidad, cupos_ocupados)`.
  - `Excepciones` (`excepciones.py`): agrega excepciones puras de dominio para datos inválidos de comprador/cantidad, inconsistencia de contacto en documento existente, evento no disponible para reservar / ventas cerradas, localidad no perteneciente al evento, cupo insuficiente y superación del tope de 4 boletas por evento.

- **Puertos de entrada (`backend/src/core/ports/in_/`):**
  - `ConsultarDescuentoSIAPort` (`consultar_descuento_sia_port.py`, `typing.Protocol`, `CU-05`): define la consulta y cálculo del descuento institucional para un `documento`, `precio_cop` y bandera de si el comprador ya consumió el beneficio en el evento (retornando `porcentaje_descuento`, `descuento_cop` y `aplico_descuento_sia`).
  - `CrearReservaPort` (`crear_reserva_port.py`, `typing.Protocol`, `CU-04`): define el comando `CrearReservaComando` (`evento_id`, `localidad_id`, `cantidad`, `documento`, `correo`, `celular`) y la salida `ReservaCreada` (`id`, `evento_id`, `evento_nombre`, `localidad_id`, `localidad_nombre`, `comprador_documento`, `cantidad`, `monto_total_cop`, `aplico_descuento_sia`, `porcentaje_descuento_sia`, `advertencia_sia`, `estado`, `creada_en`, `expira_en`, omitiendo `aforo` total).

- **Puertos de salida (`backend/src/core/ports/out/`):**
  *(Exactamente los indicados en `docs/vistas/03-desarrollo.puml` para `CU-04` y `CU-05`)*:
  - `GestorTransacciones` (`gestor_transacciones.py`, `typing.Protocol`): expone la ejecución atómica transaccional y la adquisición del bloqueo lógico `bloquear_comprador_evento(evento_id: UUID, documento: str)` dentro de la transacción activa.
  - `ServicioSIA` (`servicio_sia.py`, `typing.Protocol`): `consultar_vinculacion(documento: str) -> EstadoVinculacionSIA` más error de puerto `ServicioSIAError` para capturar fallas técnicas externas.
  - `RepositorioEventos` (`repositorio_eventos.py`): extiende con `obtener_evento_con_localidad_bloqueada(evento_id: UUID, localidad_id: UUID) -> tuple[Evento, Localidad] | tuple[Evento, None] | None` (bloqueo pesimista sobre la localidad en transacción).
  - `RepositorioReservas` (`repositorio_reservas.py`): extiende con `obtener_comprador_para_actualizacion(documento: str)`, `registrar_comprador(comprador: Comprador)`, `contar_cupos_vigentes_localidad(localidad_id: UUID, ahora: datetime)`, `contar_cupos_vigentes_comprador_evento(evento_id: UUID, documento: str, ahora: datetime)`, `existe_reserva_con_descuento_sia_activa_o_confirmada(evento_id: UUID, documento: str, ahora: datetime)` y `guardar_reserva(reserva: Reserva)`.
  - `RepositorioBoletas` (`repositorio_boletas.py`): extiende con `contar_boletas_emitidas_localidad(localidad_id: UUID)`, `contar_boletas_comprador_evento(evento_id: UUID, documento: str)` y `existe_boleta_con_descuento_sia(evento_id: UUID, documento: str)`.
  - `Reloj` (`reloj.py`): reutiliza `ahora() -> datetime` (UTC).

- **Casos de uso (`backend/src/core/application/`):**
  - `ConsultarDescuentoSIA` (`consultar_descuento_sia.py`, `CU-05`): implementa `ConsultarDescuentoSIAPort` invocando `ServicioSIA`; si `precio_cop <= 0` o ya existe beneficio usado en el evento, retorna `0%` (`aplico_descuento_sia = False`); si `ServicioSIA` falla o está indisponible (`ServicioSIAError`), hace respaldo a `EstadoVinculacionSIA(False, False)` (`0%` tarifa público general) y retorna `advertencia_sia` explícita; de lo contrario calcula el descuento sobre `1` boleta con `ROUND_HALF_EVEN` (redondeo bancario al entero par más cercano en COP).
  - `CrearReserva` (`crear_reserva.py`, `CU-04`): implementa `CrearReservaPort` orquestando `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas`, `ConsultarDescuentoSIAPort` y `Reloj` en el orden estricto de `ADR-002`:
    1. Valida `Comprador` (sin contraseña) y `1 <= cantidad <= 4`.
    2. Obtiene `ahora = reloj.ahora()`.
    3. Abre transacción vía `GestorTransacciones`:
       - Bloquea `(evento_id, comprador.documento)`.
       - Valida o registra `Comprador` (rechaza si ya existe y difiere `correo` o `celular`).
       - Carga `Evento` y bloquea `Localidad` perteneciente al evento; valida que el evento exista, esté `publicado` y `evento.esta_abierto_para_ventas(ahora)`.
       - Verifica disponibilidad real en `Localidad` (`boletas_emitidas + reservas_vigentes_no_expiradas + cantidad <= aforo`).
       - Verifica tope acumulado del comprador en el evento (`boletas_pagadas + reservas_vigentes_no_expiradas + cantidad <= 4`).
       - Consulta uso previo del descuento SIA en el evento (`reservas vigentes no expiradas o confirmadas` y `boletas` con descuento SIA) y llama a `ConsultarDescuentoSIAPort` (`CU-05`).
       - Calcula `monto_total_cop = (precio_cop * cantidad) - descuento_cop`, instancia `Reserva` (`estado = vigente`, `creada_en = ahora`, `expira_en = ahora + 10 min`) y persiste vía `RepositorioReservas`.

### 2. Adaptadores (`backend/src/adapters/` y `frontend/`)

- **Web (`backend/src/adapters/in_/http/` y `frontend/`):**
  - **Backend HTTP (`backend/src/adapters/in_/http/`):**
    - `AdaptadorWebComprador` (`adaptador_web_comprador.py`, `esquemas_comprador.py`, `errores_http.py`): añade `POST /api/comprador/reservas` (público, sin autenticación ni contraseña) validando la estructura del DTO Pydantic, invocando `CrearReservaPort`, devolviendo `ReservaCreadaDTO` (fechas formateadas en `America/Bogota`, límite de 10 minutos y `advertencia_sia` opcional ante falla del SIA, sin exponer `aforo` total) y mapeando excepciones de dominio a códigos HTTP claros (`422`/`400` formato o cantidad inválida, `404` evento o localidad no disponible, `409` cupo insuficiente, tope de 4 boletas, ventas cerradas o inconsistencia de datos del comprador).
    - `AdaptadorDemoReloj` (`adaptador_demo_reloj.py`): reutilizado de `CU-03` cuando `RELOJ_MODO=controlable`.
  - **Frontend Web (`frontend/`):**
    - `Cliente OpenAPI` (`frontend/src/api/comprador.ts`): agrega la operación tipada `crearReserva(...)` y el mapeo uniforme de mensajes de error.
    - `Módulo Web Comprador` (`frontend/src/modules/comprador/`, con `vue-router` y `Pinia`): extiende `store.ts` y `EventoPublicoDetalleView.vue` incorporando `ReservaForm.vue` (selección de localidad disponible y cantidad de 1 a 4, campos `documento`, `correo` y `celular` sin contraseña ni registro) y `ReservaConfirmadaPanel.vue` (resumen de reserva creada, identificador, descuento SIA aplicado, advertencia explícita cuando `advertencia_sia` esté presente, monto total en COP, expiración de 10 minutos y actualización inmediata de cupos; al avanzar el reloj demo en `DemoRelojBar.vue`, refresca disponibilidad).
- **Persistencia relacional (`backend/src/adapters/out/persistence/`):**
  - `conexion.py`: incorpora gestión de conexión transaccional compartida por alcance de ejecución (`contextvars.ContextVar`) para que todos los repositorios participen en la misma transacción iniciada por `GestorTransaccionesPostgres`.
  - `GestorTransaccionesPostgres` (`gestor_transacciones_postgres.py`): implementa `GestorTransacciones` con `psycopg` v3 (`READ COMMITTED`, `COMMIT`/`ROLLBACK` explícitos y `pg_advisory_xact_lock` mediante hash determinista de 64 bits sobre `(evento_id, documento)`).
  - `RepositorioEventosPostgres`, `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`: implementan los métodos transaccionales y de bloqueo (`SELECT ... FROM localidades WHERE id = %s AND evento_id = %s FOR UPDATE`, `INSERT INTO compradores ... ON CONFLICT DO NOTHING` + `SELECT ... FOR UPDATE`, consultas filtradas con `expira_en > %s` usando `ahora` de `Reloj`, e `INSERT INTO reservas`).
- **SIA (`backend/src/adapters/out/sia/`):**
  - `SIASimulado` (`sia_simulado.py`): implementa `ServicioSIA` manteniendo el registro de estudiantes y egresados (cargado desde configuración/datos demo, con bandera configurable `SIA_SIMULAR_FALLA` para demostrar el escenario de indisponibilidad técnica en `validacion.md` sin alterar el núcleo).
- **Reloj (`backend/src/adapters/out/clock/`):**
  - Reutiliza `RelojSistema` y `RelojControlable` (`CU-03`).
- **Pasarela de pago / Mensajería / QR:** No aplican en `CU-04`.

### 3. Composición / Configuración e Infraestructura de Soporte

- **`backend/src/config/bootstrap.py` (*Composition Root*):** lee `SIA_PROVEEDOR` (`simulado`), instancia `SIASimulado`, `GestorTransaccionesPostgres`, `ConsultarDescuentoSIA` y `CrearReserva`, e inyecta `CrearReservaPort` en `AdaptadorWebComprador`.
- **`backend/db/migrations/003_cu04_compradores_indices.sql`:** agrega restricciones `CHECK` de formato en `compradores` (`documento ~ '^[0-9]{5,12}$'`, `celular ~ '^[0-9]{7,15}$'`, `length(btrim(correo)) > 0`) e índices compuestos sobre `(evento_id, comprador_documento)` en `reservas` y `boletas`.
- **`scripts/datos_demo.py` y `scripts/validar_concurrencia_reservas.py`:** cargan registros SIA simulados (estudiante único, egresado único, ambos simultáneamente, público general), eventos con localidad de precio `10002 COP` y `0 COP`, compradores con reservas/boletas previas para probar tope de 4 boletas e inconsistencia de contacto, y proveen el script puntual de demostración de concurrencia (`ADR-002` línea 34) disparando 10 peticiones HTTP simultáneas sobre los últimos 2 cupos y 2 peticiones simultáneas del mismo comprador.
- **`.env.example` y `README.md`:** documentan `SIA_PROVEEDOR=simulado` y la ejecución de validación funcional y de concurrencia de `CU-04`.

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/004-crear-reserva/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Crear una reserva temporal para público general sin cuenta ni contraseña | `Módulo Web Comprador` (`ReservaForm`, `ReservaConfirmadaPanel`), `Cliente OpenAPI`, `AdaptadorWebComprador`, `CrearReservaPort`, `CrearReserva`, `ConsultarDescuentoSIA`, `Comprador`, `Reserva`, `EstadoVinculacionSIA`, `GestorTransaccionesPostgres`, `RepositorioEventosPostgres`/`ReservasPostgres`/`BoletasPostgres`, `SIASimulado`, `Reloj` |
| 2. Aplicar 50% de descuento del SIA en una sola boleta para un comprador estudiante | `ConsultarDescuentoSIAPort`, `ConsultarDescuentoSIA`, `EstadoVinculacionSIA`, `ServicioSIA`, `SIASimulado`, `CrearReserva`, `Reserva`, `AdaptadorWebComprador`, `ReservaConfirmadaPanel` |
| 3. Aplicar 30% de descuento del SIA en una sola boleta para un comprador egresado | `ConsultarDescuentoSIA`, `EstadoVinculacionSIA`, `SIASimulado`, `CrearReserva`, `Reserva`, `AdaptadorWebComprador`, `ReservaConfirmadaPanel` |
| 4. Aplicar 50% de descuento del SIA sin acumular porcentajes cuando el comprador es estudiante y egresado | `EstadoVinculacionSIA.porcentaje_descuento()`, `ConsultarDescuentoSIA`, `SIASimulado`, `CrearReserva`, `Reserva` |
| 5. Redondear al entero en COP más cercano con redondeo bancario cuando el descuento del SIA produce decimales | `EstadoVinculacionSIA.calcular_descuento_una_boleta()` (`ROUND_HALF_EVEN`), `ConsultarDescuentoSIA`, `CrearReserva`, `Reserva` |
| 6. Crear una reserva temporal en una localidad gratuita de precio cero en COP sin consumir el descuento SIA | `ConsultarDescuentoSIA` (`precio_cop > 0`), `CrearReserva`, `Reserva` (`aplico_descuento_sia = False`), `RepositorioReservasPostgres` |
| 7. Conservar el beneficio de descuento SIA tras reservar en una localidad gratuita de precio cero en COP | `ConsultarDescuentoSIA`, `CrearReserva`, `RepositorioReservasPostgres` (`aplico_descuento_sia = TRUE`), `RepositorioBoletasPostgres` |
| 8. Permitir una segunda reserva al mismo comprador dentro del tope de 4 boletas sin repetir el descuento del SIA | `CrearReserva`, `ConsultarDescuentoSIA`, `GestorTransaccionesPostgres` (`pg_advisory_xact_lock`), `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `Reserva` |
| 9. Rechazar reserva cuando un comprador ya registrado ingresa un correo o celular distinto al asociado a su documento | `Comprador` (validación de consistencia de contacto), `CrearReserva`, `RepositorioReservasPostgres` (`SELECT ... FOR UPDATE`), `AdaptadorWebComprador` (`409`) |
| 10. Liberar el tope de 4 boletas y el derecho al descuento SIA cuando una reserva previa venció o fue anulada | `Reserva.esta_vigente()`, `Reloj`, `CrearReserva`, `RepositorioReservasPostgres` (`estado = 'vigente' AND expira_en > ahora`) |
| 11. Aplicar el descuento institucional del SIA de forma independiente en otro evento publicado | `CrearReserva`, `ConsultarDescuentoSIA`, `RepositorioReservasPostgres`/`BoletasPostgres` (consultas filtradas por `evento_id`), `SIASimulado` |
| 12. Rechazar reserva cuando la cantidad solicitada es menor a una boleta | `Reserva` (`1 <= cantidad <= 4`), `CrearReserva`, `AdaptadorWebComprador`, `ReservaForm` |
| 13. Rechazar reserva cuando la cantidad solicitada en una reserva supera 4 boletas | `Reserva` (`1 <= cantidad <= 4`), `CrearReserva`, `AdaptadorWebComprador`, `ReservaForm` |
| 14. Rechazar reserva cuando supera el tope acumulado de 4 boletas por comprador y evento | `CrearReserva` (suma `boletas_pagadas + reservas_vigentes_no_expiradas + cantidad <= 4`), `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `AdaptadorWebComprador` (`409`) |
| 15. Rechazar reserva cuando la cantidad solicitada supera el cupo disponible de la localidad | `Localidad.tiene_cupo()`, `CrearReserva`, `RepositorioEventosPostgres` (`FOR UPDATE`), `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `AdaptadorWebComprador` (`409`) |
| 16. Rechazar reserva cuando la localidad está agotada con cero cupos disponibles | `Localidad.tiene_cupo()`, `CrearReserva`, `AdaptadorWebComprador` (`409`), `ReservaForm` |
| 17. Rechazar reserva si la localidad indicada no pertenece al evento o no existe | `CrearReserva`, `RepositorioEventosPostgres` (`WHERE id = %s AND evento_id = %s FOR UPDATE`), `AdaptadorWebComprador` (`404`) |
| 18. Rechazar reserva sobre un evento inexistente | `CrearReserva`, `RepositorioEventosPostgres`, `AdaptadorWebComprador` (`404`) |
| 19. Rechazar reserva sobre un evento en estado borrador | `Evento.esta_abierto_para_ventas()`, `CrearReserva`, `AdaptadorWebComprador` (`404`) |
| 20. Rechazar reserva sobre un evento en estado cancelado | `Evento.esta_abierto_para_ventas()`, `CrearReserva`, `AdaptadorWebComprador` (`404`) |
| 21. Rechazar reserva cuando el evento alcanzó o superó su hora de inicio | `Evento.esta_abierto_para_ventas(ahora)`, `Reloj`, `CrearReserva`, `AdaptadorWebComprador` (`409`) |
| 22. Rechazar reserva cuando faltan datos obligatorios de identificación sin contraseña del comprador | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `ReservaForm` |
| 23. Rechazar reserva cuando el documento contiene caracteres no numéricos | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `003_cu04_compradores_indices.sql` (`CHECK`) |
| 24. Rechazar reserva cuando el documento tiene menos de 5 dígitos o más de 12 dígitos | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `003_cu04_compradores_indices.sql` (`CHECK`) |
| 25. Rechazar reserva cuando el correo electrónico no tiene un formato válido | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `ReservaForm` |
| 26. Rechazar reserva cuando el celular contiene caracteres no numéricos o longitud fuera de 7 a 15 dígitos | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `003_cu04_compradores_indices.sql` (`CHECK`) |
| 27. Permitir crear reserva con tarifa de público general y advertencia explícita ante indisponibilidad técnica del SIA | `ConsultarDescuentoSIA` (respaldo ante `ServicioSIAError` con `advertencia_sia`), `ServicioSIA`, `SIASimulado`, `CrearReserva`, `AdaptadorWebComprador`, `ReservaConfirmadaPanel` |
| 28. EAC-01 - Garantizar cero sobreventa ante solicitudes concurrentes sobre los últimos cupos disponibles | `GestorTransaccionesPostgres`, `RepositorioEventosPostgres` (`SELECT ... FOR UPDATE` en `localidades`), `CrearReserva`, `Localidad.tiene_cupo()`, `scripts/validar_concurrencia_reservas.py` |
| 29. EAC-01 - Garantizar el tope de 4 boletas y el descuento único SIA ante solicitudes concurrentes del mismo comprador | `GestorTransaccionesPostgres` (`pg_advisory_xact_lock` por `(evento_id, documento)`), `CrearReserva`, `ConsultarDescuentoSIA`, `scripts/validar_concurrencia_reservas.py` |
| 30. EAC-03 - Verificar de forma determinista el vencimiento de 10 minutos y el cierre de reservas al inicio del evento sin esperas reales | `Reloj`, `RelojControlable`, `AdaptadorDemoReloj` (`/api/demo/reloj`), `DemoRelojBar`, `CrearReserva`, `Evento.esta_abierto_para_ventas()`, `RepositorioReservasPostgres` (`expira_en > ahora`) |
| 31. EAC-06 - Crear reserva sin cuenta ni contraseña con descuento SIA automático en menos de 2 segundos | `Módulo Web Comprador` (`ReservaForm`, `ReservaConfirmadaPanel`), `AdaptadorWebComprador` (ruta pública), `CrearReserva`, `ConsultarDescuentoSIA`, `SIASimulado`, índices de `003_cu04_compradores_indices.sql` |

---

## Flujo

`CU-04` es un caso de uso primario en `docs/drivers.md` (`ESC-01`), aunque su diagrama `docs/vistas/secuencias/cu04-crear-reserva.puml` aún no existe creado en `docs/vistas/` en Semana 0. Siguiendo `docs/vistas/03-desarrollo.puml`, `ADR-002`, `ADR-003`, `ADR-004` y `ADR-005`, el flujo atraviesa los puertos de entrada y salida de la siguiente manera:

1. El **Comprador** abre un evento publicado en el `Módulo Web Comprador` (`EventoPublicoDetalleView.vue`), elige una localidad y cantidad (`1` a `4`) en `ReservaForm.vue` e ingresa su `documento`, `correo` y `celular` sin crear cuenta ni contraseña.
2. El `Cliente OpenAPI` envía `POST /api/comprador/reservas` a `AdaptadorWebComprador` (`backend/src/adapters/in_/http/`), que valida la estructura del DTO Pydantic e invoca `CrearReservaPort`.
3. `CrearReserva` (`backend/src/core/application/`) valida `Comprador` y `1 <= cantidad <= 4`, consulta `ahora = reloj.ahora()` en UTC mediante el puerto `Reloj`, y abre una transacción ACID a través de `GestorTransacciones`:
   - Adquiere primero el bloqueo lógico por `(evento_id, comprador.documento)` (`pg_advisory_xact_lock` en `GestorTransaccionesPostgres`).
   - Verifica o registra el `Comprador` en `RepositorioReservas` (rechazando si el `documento` ya existe con distinto `correo` o `celular`).
   - Carga el `Evento` y bloquea la `Localidad` con `SELECT ... FOR UPDATE` en `RepositorioEventos`; valida que el evento exista, esté `publicado`, `esta_abierto_para_ventas(ahora)` y la localidad pertenezca al evento.
   - Consulta cupos ocupados en la localidad (`RepositorioBoletas` + `RepositorioReservas` con `expira_en > ahora`) y verifica disponibilidad real.
   - Consulta boletas pagadas y cupos en reservas vigentes no expiradas del comprador en ese evento y verifica el tope acumulado `<= 4`.
   - Verifica en `RepositorioReservas` y `RepositorioBoletas` si el comprador ya utilizó el descuento SIA en el evento (solo reservas vigentes no expiradas o confirmadas y boletas con descuento SIA cuando `precio_cop > 0`).
   - Invoca `ConsultarDescuentoSIAPort` (`ConsultarDescuentoSIA`, `CU-05`), que consulta `ServicioSIA` (`SIASimulado`) —haciendo respaldo a público general `0%` con `advertencia_sia` explícita ante falla técnica sin consumir el beneficio— y calcula el descuento en `1` boleta con redondeo bancario al entero par más cercano en COP (`ROUND_HALF_EVEN`).
   - Crea la `Reserva` en estado `vigente` (`creada_en = ahora`, `expira_en = ahora + 10 minutos`) y la persiste mediante `RepositorioReservas` antes de confirmar la transacción (`COMMIT`).
4. `AdaptadorWebComprador` formatea la respuesta en `America/Bogota` y `Módulo Web Comprador` muestra `ReservaConfirmadaPanel.vue` con el resumen, monto total en COP, descuento aplicado (o advertencia si falló el SIA) y tiempo límite de 10 minutos, actualizando la disponibilidad de la localidad.

---

## Datos

### Entidades y enumeraciones del dominio (`docs/vistas/01-logica.puml`)

- `Comprador`: `documento: str` (`5` a `12` dígitos), `correo: str` (formato válido), `celular: str` (`7` a `15` dígitos).
- `EstadoVinculacionSIA` (*value object*): `es_estudiante: bool`, `es_egresado: bool`.
- `EstadoReserva` (`enum`): `vigente`, `confirmada`, `vencida`, `anulada`.
- `Reserva`: `id: UUID`, `evento_id: UUID`, `localidad_id: UUID`, `comprador_documento: str`, `cantidad: int` (`1..4`), `monto_total_cop: Decimal` (entero COP `>= 0`), `aplico_descuento_sia: bool`, `porcentaje_descuento_sia: Decimal` (`0`, `30` o `50`), `estado: EstadoReserva`, `creada_en: datetime` (UTC), `expira_en: datetime` (`creada_en + 10 min`).
- `Evento` y `Localidad` reutilizados de `CU-01`–`CU-03` (`estado`, `fecha_hora_inicio`, `aforo`, `precio_cop`).

### Tablas del modelo relacional (`PostgreSQL`, `backend/db/migrations/`)

Reutiliza `organizadores`, `eventos`, `localidades`, `compradores`, `reservas` y `boletas` creadas en `001_esquema_inicial.sql` y `002_reservas_pagos_boletas.sql`, y añade `003_cu04_compradores_indices.sql`:

- **`compradores`**: añade restricciones `CHECK (documento ~ '^[0-9]{5,12}$')`, `CHECK (celular ~ '^[0-9]{7,15}$')` y `CHECK (length(btrim(correo)) > 0)`.
- **`reservas`** y **`boletas`**: añade índices compuestos `idx_reservas_evento_comprador ON reservas (evento_id, comprador_documento, estado, expira_en)` e `idx_boletas_evento_comprador ON boletas (evento_id, comprador_documento)` para sostener tiempos `< 2 s` (`EAC-06`) bajo bloqueos en transacciones concurrentes.

---

## Fuera de alcance

- Procesamiento de pagos, reintentos y bloqueo de doble cobro sobre `Pago` `pendiente` (`CU-06`).
- Recepción de confirmaciones tardías, emisión de boletas con `CodigoQR` y envío por `ServicioMensajeria` (`CU-07`, `CU-08`).
- Proceso periódico `PlanificadorExpiracion` de expiración de reservas (`CU-09`), sin perjuicio de la evaluación *lazy* `expira_en > ahora` en cada lectura y creación de reserva.
- Cancelación de eventos (`CU-10`) o cancelación/edición manual de una reserva por parte del comprador.
- Reservas simultáneas de múltiples localidades o múltiples eventos en una misma reserva, cuentas con contraseña o suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR para implementar `CU-04`: todas las reglas de negocio y validaciones de entrada quedaron cerradas en `specs/004-crear-reserva/spec.md` sin marcas `[NECESITA ACLARACIÓN]`, las decisiones de estilo hexagonal, bloqueos en PostgreSQL, puerto `Reloj`, inyección de `ServicioSIA`, cobertura del beneficio SIA, flujo sin cuentas y stack FastAPI/Vue 3 están cubiertas en `ADR-001` a `ADR-007`, y todos los componentes coinciden con `docs/vistas/01-logica.puml` y `docs/vistas/03-desarrollo.puml`.

*(Nota de proceso de Semana 0: los ADRs permanecen en estado `Propuesto` pendientes de consolidación al iniciar la Iteración 1, `docs/arquitectura.md` y `docs/vistas/secuencias/cu04-crear-reserva.puml` continúan pendientes de elaboración en Semana 0, y la implementación de `CU-04` parte sobre la base construida en `CU-01`, `CU-02` y `CU-03`.)*
