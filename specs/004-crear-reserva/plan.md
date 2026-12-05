# Plan: 004 crear-reserva

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.puml`, `docs/vistas/03-desarrollo.puml`, los planes previos `specs/001` a `003` y `specs/004-crear-reserva/spec.md` (`docs/vistas/secuencias/cu04-crear-reserva.puml` aún pendiente de elaboración en `docs/vistas/`).

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica aislar completamente las entidades e invariantes de comprador y reserva temporal (`Comprador`, `Reserva`, `EstadoReserva`, `Evento`, `Localidad`, `Excepciones`), los puertos (`CrearReservaPort`, `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas`, `Reloj`) y el caso de uso (`CrearReserva`) dentro de `src/backend/src/core/`, sin importaciones hacia FastAPI, Pydantic, `psycopg` ni adaptadores externos. El adaptador HTTP `AdaptadorWebComprador` y los adaptadores de salida (`GestorTransaccionesPostgres`, repositorios PostgreSQL y `RelojSistema`/`RelojControlable`) se ensamblan exclusivamente en `src/backend/src/config/bootstrap.py`, garantizando la regla de dependencia verificada con `import-linter`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista para cero sobreventa:**
  Implica ejecutar toda la creación de una reserva dentro de una transacción ACID (`READ COMMITTED`) en PostgreSQL mediante `GestorTransaccionesPostgres` (`psycopg` v3 y SQL parametrizado), aplicando estrictamente el orden determinista de bloqueos para evitar *deadlocks* y garantizar `0%` de sobreventa (`EAC-01`, `RI-02`):
  1. Adquirir el bloqueo lógico transaccional `pg_advisory_xact_lock` sobre la clave determinista de `(evento_id, comprador_documento)` para serializar solicitudes concurrentes del mismo comprador entre cualquier localidad del evento (controlando el tope acumulado de 4 boletas y dejando listo el punto de serialización que reutilizará `CU-05` para el descuento único SIA).
  2. Insertar de forma segura o bloquear el registro de `compradores` por `documento` (`INSERT ... ON CONFLICT (documento) DO NOTHING` + `SELECT correo, celular FROM compradores WHERE documento = %s FOR UPDATE`) para validar la consistencia exacta de contacto ante compradores recurrentes.
  3. Bloquear la fila de la localidad con `SELECT ... FROM localidades WHERE id = %s AND evento_id = %s FOR UPDATE`, serializando solicitudes simultáneas de múltiples compradores sobre los últimos cupos disponibles y validando pertenencia al evento.
  4. Contar atómicamente en la transacción las boletas emitidas y las reservas con `estado = 'vigente' AND expira_en > ahora` (con `ahora` proveniente de `Reloj`, nunca `NOW()` de PostgreSQL), validando `cupo_ocupado + cantidad <= aforo` y `acumulado_comprador + cantidad <= 4`.
  Reutiliza el esquema de `002_reservas_pagos_boletas.sql` (`CU-03-T03`) y añade `003_cu04_compradores_indices.sql` con restricciones `CHECK` de formato en `compradores` e índices por `(evento_id, comprador_documento)` en `reservas` y `boletas`.

- **ADR-003 (`Aceptado`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-04` consume `Reloj.ahora() -> datetime` (UTC consciente de zona horaria) sin llamadas a reloj físico en el núcleo (`ruff` prohíbe `datetime.now()`/`time.time()` en `core/`):
  - Verifica cierre automático de ventas (`ahora < evento.fecha_hora_inicio`).
  - Evalúa expiración *lazy* (`expira_en > ahora`) tanto para el cupo ocupado en la localidad como para la liberación automática del tope de 4 boletas al vencer reservas anteriores (incluso con pago `pendiente`).
  - Asigna `creada_en = ahora` y `expira_en = ahora + timedelta(minutes=10)`.
  Permite validar vencimientos de 10 minutos y cierre a la hora de inicio en `< 2 minutos` con `RELOJ_MODO=controlable` y `AdaptadorDemoReloj` (`EAC-03`).

- **ADR-006 (`Aceptado`) — Flujo sin cuentas ni contraseñas:**
  Aplica el recorrido sin registro ni contraseñas (`EAC-06`), identificando al comprador únicamente mediante `documento`, `correo` y `celular`. La generación de `Boleta` y `CodigoQR` queda fuera de `CU-04` (pertenece a `CU-08` tras pago aprobado en `CU-06`/`CU-07`).

- **ADR-007 (`Aceptado`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`src/backend/src/core/`) en **Python 3.12+** con librería estándar (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `timedelta`, `uuid`, `re`).
  - Los endpoints HTTP en **FastAPI + Uvicorn** con DTOs **Pydantic** en `AdaptadorWebComprador`, sin duplicar reglas de negocio y garantizando tiempo de respuesta local `< 2 s` (`EAC-06`).
  - La persistencia transaccional y bloqueos con **`psycopg` (v3)** y SQL explícito parametrizado.
  - La interfaz web de reserva sin contraseña en **Vue 3 (Composition API) + TypeScript + Vite** (`vue-router` + `Pinia`), integrada en el **Módulo Web Comprador** (`src/frontend/src/modules/comprador/`).
  - Verificación estática (`import-linter`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), ampliación de `src/scripts/datos_demo.py` más utilidad de verificación concurrente para `EAC-01` (`ADR-002` línea 34) y validación escenario por escenario en `validacion.md` (`RT-07`, `SUP-05`).

- **ADRs que no aplican directamente a `CU-04`:**
  - **ADR-004 (`ServicioSIA`, `PasarelaPago`, `ServicioMensajeria`):** La integración con `ServicioSIA` (`SIASimulado`) y la aplicación del descuento institucional corresponden exclusivamente a **`CU-05`**, que se acoplará sobre `CrearReserva` mediante `ConsultarDescuentoSIAPort` sin duplicar tareas en `CU-04`. `PasarelaPago` y `ServicioMensajeria` intervienen a partir de `CU-06`, `CU-07`, `CU-08` y `CU-10`.
  - **ADR-005 (Máquina de estados de `Pago` y beneficio SIA):** La máquina de estados de pago pertenece a `CU-06`/`CU-07` y la gestión del beneficio SIA pertenece a `CU-05`; en `CU-04` toda reserva se crea con tarifa base (`monto_total_cop = precio_cop * cantidad`, `aplico_descuento_sia = False`, `porcentaje_descuento_sia = Decimal("0")`).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/vistas/03-desarrollo.puml` y `docs/vistas/01-logica.puml` (construyendo sobre la base de `CU-01`, `CU-02` y `CU-03`):

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`src/backend/src/core/domain/`):**
  - `Comprador` (`src/backend/src/core/domain/comprador.py`): `@dataclass` con `documento: str`, `correo: str`, `celular: str` y métodos `validar_documento()` y `validar_identificacion_sin_contrasena()`. Valida que ninguno sea vacío tras recorte de espacios, `documento` de `5` a `12` dígitos numéricos, `correo` con formato válido (`usuario@dominio.ext`), `celular` de `7` a `15` dígitos numéricos, y verifica coincidencia exacta de `correo` y `celular` cuando el documento ya existía previamente.
  - `EstadoReserva` (`enum`: `vigente`, `confirmada`, `vencida`, `anulada`) y `Reserva` (`src/backend/src/core/domain/reserva.py`): `@dataclass` con todos los atributos de `01-logica.puml` (`id`, `evento_id`, `localidad_id`, `comprador_documento`, `cantidad`, `monto_total_cop`, `aplico_descuento_sia`, `porcentaje_descuento_sia`, `estado`, `creada_en`, `expira_en`), validando `1 <= cantidad <= 4`, vigencia fija de 10 minutos (`expira_en = creada_en + timedelta(minutes=10)`), método `esta_vigente(ahora)` (`estado == EstadoReserva.vigente and expira_en > ahora`) y `puede_iniciar_pago(ahora, evento)`.
  - `Evento` y `Localidad` (`evento.py`, `localidad.py`): reutiliza `Evento.esta_abierto_para_ventas(ahora)` (`estado == publicado and ahora < fecha_hora_inicio`), `Localidad.calcular_cupo_disponible(...)` y `Localidad.tiene_cupo(cantidad, cupos_ocupados)`.
  - `Excepciones` (`excepciones.py`): agrega excepciones puras de dominio para datos inválidos de comprador/cantidad, inconsistencia de contacto en documento existente, evento no disponible para reservar / ventas cerradas, localidad no perteneciente al evento, cupo insuficiente y superación del tope de 4 boletas por evento.

- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `CrearReservaPort` (`crear_reserva_port.py`, `typing.Protocol`, `CU-04`): define el comando `CrearReservaComando` (`evento_id`, `localidad_id`, `cantidad`, `documento`, `correo`, `celular`) y la salida `ReservaCreada` (`id`, `evento_id`, `evento_nombre`, `localidad_id`, `localidad_nombre`, `comprador_documento`, `cantidad`, `monto_total_cop`, `aplico_descuento_sia`, `porcentaje_descuento_sia`, `estado`, `creada_en`, `expira_en`, omitiendo `aforo` total).

- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  *(Exactamente los puertos propios de `CU-04` según `docs/vistas/03-desarrollo.puml`, dejando `ConsultarDescuentoSIAPort` y `ServicioSIA` para `CU-05`)*:
  - `GestorTransacciones` (`gestor_transacciones.py`, `typing.Protocol`): expone la ejecución atómica transaccional y la adquisición del bloqueo lógico `bloquear_comprador_evento(evento_id: UUID, documento: str)` dentro de la transacción activa.
  - `RepositorioEventos` (`repositorio_eventos.py`): extiende con `obtener_evento_con_localidad_bloqueada(evento_id: UUID, localidad_id: UUID) -> tuple[Evento, Localidad] | tuple[Evento, None] | None` (bloqueo pesimista sobre la localidad en transacción).
  - `RepositorioReservas` (`repositorio_reservas.py`): extiende con `obtener_comprador_para_actualizacion(documento: str)`, `registrar_comprador(comprador: Comprador)`, `contar_cupos_vigentes_localidad(localidad_id: UUID, ahora: datetime)`, `contar_cupos_vigentes_comprador_evento(evento_id: UUID, documento: str, ahora: datetime)` y `guardar_reserva(reserva: Reserva)`.
  - `RepositorioBoletas` (`repositorio_boletas.py`): extiende con `contar_boletas_emitidas_localidad(localidad_id: UUID)` y `contar_boletas_comprador_evento(evento_id: UUID, documento: str)`.
  - `Reloj` (`reloj.py`): reutiliza `ahora() -> datetime` (UTC).

- **Casos de uso (`src/backend/src/core/application/`):**
  - `CrearReserva` (`crear_reserva.py`, `CU-04`): implementa `CrearReservaPort` orquestando `GestorTransacciones`, `RepositorioEventos`, `RepositorioReservas`, `RepositorioBoletas` y `Reloj` en el orden estricto de `ADR-002`:
    1. Valida `Comprador` (sin contraseña) y `1 <= cantidad <= 4`.
    2. Obtiene `ahora = reloj.ahora()`.
    3. Abre transacción vía `GestorTransacciones`:
       - Bloquea `(evento_id, comprador.documento)`.
       - Valida o registra `Comprador` (rechaza si ya existe y difiere `correo` o `celular`).
       - Carga `Evento` y bloquea `Localidad` perteneciente al evento; valida que el evento exista, esté `publicado` y `evento.esta_abierto_para_ventas(ahora)`.
       - Verifica disponibilidad real en `Localidad` (`boletas_emitidas + reservas_vigentes_no_expiradas + cantidad <= aforo`).
       - Verifica tope acumulado del comprador en el evento (`boletas_pagadas + reservas_vigentes_no_expiradas + cantidad <= 4`).
       - Calcula tarifa base `monto_total_cop = localidad.precio_cop * cantidad` (`aplico_descuento_sia = False`, `porcentaje_descuento_sia = Decimal("0")`), instancia `Reserva` (`estado = vigente`, `creada_en = ahora`, `expira_en = ahora + 10 min`) y persiste vía `RepositorioReservas`.

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Web (`src/backend/src/adapters/in_/http/` y `src/frontend/`):**
  - **Backend HTTP (`src/backend/src/adapters/in_/http/`):**
    - `AdaptadorWebComprador` (`adaptador_web_comprador.py`, `esquemas_comprador.py`, `errores_http.py`): añade `POST /api/comprador/reservas` (público, sin autenticación ni contraseña) validando la estructura del DTO Pydantic, invocando `CrearReservaPort`, devolviendo `ReservaCreadaDTO` (fechas formateadas en `America/Bogota`, monto total en COP y límite de 10 minutos, sin exponer `aforo` total) y mapeando excepciones de dominio a códigos HTTP claros (`422`/`400` formato o cantidad inválida, `404` evento o localidad no disponible, `409` cupo insuficiente, tope de 4 boletas, ventas cerradas o inconsistencia de datos del comprador).
    - `AdaptadorDemoReloj` (`adaptador_demo_reloj.py`): reutilizado de `CU-03` cuando `RELOJ_MODO=controlable`.
  - **Frontend Web (`src/frontend/`):**
    - `Cliente OpenAPI` (`src/frontend/src/api/comprador.ts`): agrega la operación tipada `crearReserva(...)` y el mapeo uniforme de mensajes de error.
    - `Módulo Web Comprador` (`src/frontend/src/modules/comprador/`, con `vue-router` y `Pinia`): extiende `store.ts` y `EventoPublicoDetalleView.vue` incorporando `ReservaForm.vue` (selección de localidad disponible y cantidad de 1 a 4, campos `documento`, `correo` y `celular` sin contraseña ni registro) y `ReservaConfirmadaPanel.vue` (resumen de reserva creada, identificador, monto total en COP, expiración de 10 minutos y actualización inmediata de cupos; al avanzar el reloj demo en `DemoRelojBar.vue`, refresca disponibilidad).
- **Persistencia relacional (`src/backend/src/adapters/out/persistence/`):**
  - `conexion.py`: incorpora gestión de conexión transaccional compartida por alcance de ejecución (`contextvars.ContextVar`) para que todos los repositorios participen en la misma transacción iniciada por `GestorTransaccionesPostgres`.
  - `GestorTransaccionesPostgres` (`gestor_transacciones_postgres.py`): implementa `GestorTransacciones` con `psycopg` v3 (`READ COMMITTED`, `COMMIT`/`ROLLBACK` explícitos y `pg_advisory_xact_lock` mediante hash determinista de 64 bits sobre `(evento_id, documento)`).
  - `RepositorioEventosPostgres`, `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`: implementan los métodos transaccionales y de bloqueo (`SELECT ... FROM localidades WHERE id = %s AND evento_id = %s FOR UPDATE`, `INSERT INTO compradores ... ON CONFLICT DO NOTHING` + `SELECT ... FOR UPDATE`, consultas filtradas con `expira_en > %s` usando `ahora` de `Reloj`, e `INSERT INTO reservas`).
- **Reloj (`src/backend/src/adapters/out/clock/`):**
  - Reutiliza `RelojSistema` y `RelojControlable` (`CU-03`).
- **SIA / Pasarela de pago / Mensajería / QR:** No aplican en `CU-04` (`ServicioSIA` se integra en `CU-05`).

### 3. Composición / Configuración e Infraestructura de Soporte

- **`src/backend/src/config/bootstrap.py` (*Composition Root*):** instancia `GestorTransaccionesPostgres` y `CrearReserva`, e inyecta `CrearReservaPort` en `AdaptadorWebComprador`.
- **`src/backend/db/migrations/003_cu04_compradores_indices.sql`:** agrega restricciones `CHECK` de formato en `compradores` (`documento ~ '^[0-9]{5,12}$'`, `celular ~ '^[0-9]{7,15}$'`, `length(btrim(correo)) > 0`) e índices compuestos sobre `(evento_id, comprador_documento)` en `reservas` y `boletas`.
- **`src/scripts/datos_demo.py` y `src/scripts/validar_concurrencia_reservas.py`:** cargan eventos con localidades de pago y gratuitas (`0 COP`), compradores con reservas/boletas previas para probar tope de 4 boletas, reservas vencidas/anuladas e inconsistencia de contacto, y proveen el script puntual de demostración de concurrencia (`ADR-002` línea 34) disparando 10 peticiones HTTP simultáneas sobre los últimos 2 cupos y 2 peticiones simultáneas del mismo comprador.
- **`README.md`:** documenta la ejecución de validación funcional y de concurrencia de `CU-04`.

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/004-crear-reserva/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Crear una reserva temporal sin cuenta ni contraseña dentro del plazo de 10 minutos | `Módulo Web Comprador` (`ReservaForm`, `ReservaConfirmadaPanel`), `Cliente OpenAPI`, `AdaptadorWebComprador`, `CrearReservaPort`, `CrearReserva`, `Comprador`, `Reserva`, `GestorTransaccionesPostgres`, `RepositorioEventosPostgres`/`ReservasPostgres`/`BoletasPostgres`, `Reloj` |
| 2. Crear una reserva temporal en una localidad gratuita de precio cero en COP dentro del tope acumulado | `CrearReserva`, `Reserva` (`monto_total_cop = 0`), `RepositorioReservasPostgres`, `ReservaConfirmadaPanel` |
| 3. Permitir múltiples reservas al mismo comprador en distintas localidades dentro del tope acumulado de 4 boletas | `CrearReserva`, `GestorTransaccionesPostgres` (`pg_advisory_xact_lock`), `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `Reserva` |
| 4. Contabilizar el tope acumulado de 4 boletas de forma independiente en cada evento publicado | `CrearReserva`, `RepositorioReservasPostgres`/`BoletasPostgres` (consultas filtradas por `evento_id`), `Reserva` |
| 5. Rechazar reserva cuando un comprador ya registrado ingresa un correo o celular distinto al asociado a su documento | `Comprador` (validación de consistencia de contacto), `CrearReserva`, `RepositorioReservasPostgres` (`SELECT ... FOR UPDATE`), `AdaptadorWebComprador` (`409`) |
| 6. Liberar cupos y el tope acumulado de 4 boletas cuando una reserva previa venció o fue anulada | `Reserva.esta_vigente()`, `Reloj`, `CrearReserva`, `RepositorioReservasPostgres` (`estado = 'vigente' AND expira_en > ahora`) |
| 7. Rechazar reserva cuando la cantidad solicitada es menor a una boleta | `Reserva` (`1 <= cantidad <= 4`), `CrearReserva`, `AdaptadorWebComprador`, `ReservaForm` |
| 8. Rechazar reserva cuando la cantidad solicitada en una reserva supera 4 boletas | `Reserva` (`1 <= cantidad <= 4`), `CrearReserva`, `AdaptadorWebComprador`, `ReservaForm` |
| 9. Rechazar reserva cuando supera el tope acumulado de 4 boletas por comprador y evento | `CrearReserva` (suma `boletas_pagadas + reservas_vigentes_no_expiradas + cantidad <= 4`), `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `AdaptadorWebComprador` (`409`) |
| 10. Rechazar reserva cuando la cantidad solicitada supera el cupo disponible de la localidad | `Localidad.tiene_cupo()`, `CrearReserva`, `RepositorioEventosPostgres` (`FOR UPDATE`), `RepositorioReservasPostgres`, `RepositorioBoletasPostgres`, `AdaptadorWebComprador` (`409`) |
| 11. Rechazar reserva cuando la localidad está agotada con cero cupos disponibles | `Localidad.tiene_cupo()`, `CrearReserva`, `AdaptadorWebComprador` (`409`), `ReservaForm` |
| 12. Rechazar reserva si la localidad indicada no pertenece al evento o no existe | `CrearReserva`, `RepositorioEventosPostgres` (`WHERE id = %s AND evento_id = %s FOR UPDATE`), `AdaptadorWebComprador` (`404`) |
| 13. Rechazar reserva sobre un evento inexistente | `CrearReserva`, `RepositorioEventosPostgres`, `AdaptadorWebComprador` (`404`) |
| 14. Rechazar reserva sobre un evento en estado borrador | `Evento.esta_abierto_para_ventas()`, `CrearReserva`, `AdaptadorWebComprador` (`404`) |
| 15. Rechazar reserva sobre un evento en estado cancelado | `Evento.esta_abierto_para_ventas()`, `CrearReserva`, `AdaptadorWebComprador` (`404`) |
| 16. Rechazar reserva cuando el evento alcanzó o superó su hora de inicio | `Evento.esta_abierto_para_ventas(ahora)`, `Reloj`, `CrearReserva`, `AdaptadorWebComprador` (`409`) |
| 17. Rechazar reserva cuando faltan datos obligatorios de identificación sin contraseña del comprador | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `ReservaForm` |
| 18. Rechazar reserva cuando el documento contiene caracteres no numéricos | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `003_cu04_compradores_indices.sql` (`CHECK`) |
| 19. Rechazar reserva cuando el documento tiene menos de 5 dígitos o más de 12 dígitos | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `003_cu04_compradores_indices.sql` (`CHECK`) |
| 20. Rechazar reserva cuando el correo electrónico no tiene un formato válido | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `ReservaForm` |
| 21. Rechazar reserva cuando el celular contiene caracteres no numéricos o longitud fuera de 7 a 15 dígitos | `Comprador.validar_identificacion_sin_contrasena()`, `AdaptadorWebComprador`, `003_cu04_compradores_indices.sql` (`CHECK`) |
| 22. EAC-01 - Garantizar cero sobreventa ante solicitudes concurrentes sobre los últimos cupos disponibles | `GestorTransaccionesPostgres`, `RepositorioEventosPostgres` (`SELECT ... FOR UPDATE` en `localidades`), `CrearReserva`, `Localidad.tiene_cupo()`, `src/scripts/validar_concurrencia_reservas.py` |
| 23. EAC-01 - Garantizar el tope acumulado de 4 boletas ante solicitudes concurrentes del mismo comprador | `GestorTransaccionesPostgres` (`pg_advisory_xact_lock` por `(evento_id, documento)`), `CrearReserva`, `src/scripts/validar_concurrencia_reservas.py` |
| 24. EAC-03 - Verificar de forma determinista el vencimiento de 10 minutos y el cierre de reservas al inicio del evento sin esperas reales | `Reloj`, `RelojControlable`, `AdaptadorDemoReloj` (`/api/demo/reloj`), `DemoRelojBar`, `CrearReserva`, `Evento.esta_abierto_para_ventas()`, `RepositorioReservasPostgres` (`expira_en > ahora`) |
| 25. EAC-06 - Crear reserva sin cuenta ni contraseña en menos de 2 segundos | `Módulo Web Comprador` (`ReservaForm`, `ReservaConfirmadaPanel`), `AdaptadorWebComprador` (ruta pública), `CrearReserva`, índices de `003_cu04_compradores_indices.sql` |

---

## Flujo

`CU-04` es un caso de uso primario en `docs/drivers.md` (`ESC-01`), aunque su diagrama `docs/vistas/secuencias/cu04-crear-reserva.puml` aún está pendiente de elaboración en `docs/vistas/`. Siguiendo `docs/vistas/03-desarrollo.puml`, `ADR-002` y `ADR-003`, el flujo base de `CU-04` atraviesa los puertos de entrada y salida de la siguiente manera *(y en `CU-05` se acoplará el cálculo de descuento SIA mediante `ConsultarDescuentoSIAPort` dentro de esta misma transacción)*:

1. El **Comprador** abre un evento publicado en el `Módulo Web Comprador` (`EventoPublicoDetalleView.vue`), elige una localidad y cantidad (`1` a `4`) en `ReservaForm.vue` e ingresa su `documento`, `correo` y `celular` sin crear cuenta ni contraseña.
2. El `Cliente OpenAPI` envía `POST /api/comprador/reservas` a `AdaptadorWebComprador` (`src/backend/src/adapters/in_/http/`), que valida la estructura del DTO Pydantic e invoca `CrearReservaPort`.
3. `CrearReserva` (`src/backend/src/core/application/`) valida `Comprador` y `1 <= cantidad <= 4`, consulta `ahora = reloj.ahora()` en UTC mediante el puerto `Reloj`, y abre una transacción ACID a través de `GestorTransacciones`:
   - Adquiere primero el bloqueo lógico por `(evento_id, comprador.documento)` (`pg_advisory_xact_lock` en `GestorTransaccionesPostgres`).
   - Verifica o registra el `Comprador` en `RepositorioReservas` (rechazando si el `documento` ya existe con distinto `correo` o `celular`).
   - Carga el `Evento` y bloquea la `Localidad` con `SELECT ... FOR UPDATE` en `RepositorioEventos`; valida que el evento exista, esté `publicado`, `esta_abierto_para_ventas(ahora)` y la localidad pertenezca al evento.
   - Consulta cupos ocupados en la localidad (`RepositorioBoletas` + `RepositorioReservas` con `expira_en > ahora`) y verifica disponibilidad real.
   - Consulta boletas pagadas y cupos en reservas vigentes no expiradas del comprador en ese evento y verifica el tope acumulado `<= 4`.
   - Calcula la tarifa base (`monto_total_cop = localidad.precio_cop * cantidad`, `aplico_descuento_sia = False`, `porcentaje_descuento_sia = 0`), crea la `Reserva` en estado `vigente` (`creada_en = ahora`, `expira_en = ahora + 10 minutos`) y la persiste mediante `RepositorioReservas` antes de confirmar la transacción (`COMMIT`).
4. `AdaptadorWebComprador` formatea la respuesta en `America/Bogota` y `Módulo Web Comprador` muestra `ReservaConfirmadaPanel.vue` con el resumen, monto total en COP y tiempo límite de 10 minutos, actualizando la disponibilidad de la localidad.

---

## Datos

### Entidades y enumeraciones del dominio (`docs/vistas/01-logica.puml`)

- `Comprador`: `documento: str` (`5` a `12` dígitos), `correo: str` (formato válido), `celular: str` (`7` a `15` dígitos).
- `EstadoReserva` (`enum`): `vigente`, `confirmada`, `vencida`, `anulada`.
- `Reserva`: `id: UUID`, `evento_id: UUID`, `localidad_id: UUID`, `comprador_documento: str`, `cantidad: int` (`1..4`), `monto_total_cop: Decimal` (entero COP `>= 0`), `aplico_descuento_sia: bool` (`False` por defecto en `CU-04`), `porcentaje_descuento_sia: Decimal` (`0` por defecto en `CU-04`), `estado: EstadoReserva`, `creada_en: datetime` (UTC), `expira_en: datetime` (`creada_en + 10 min`).
- `Evento` y `Localidad` reutilizados de `CU-01`–`CU-03` (`estado`, `fecha_hora_inicio`, `aforo`, `precio_cop`).

### Tablas del modelo relacional (`PostgreSQL`, `src/backend/db/migrations/`)

Reutiliza `organizadores`, `eventos`, `localidades`, `compradores`, `reservas` y `boletas` creadas en `001_esquema_inicial.sql` y `002_reservas_pagos_boletas.sql`, y añade `003_cu04_compradores_indices.sql`:

- **`compradores`**: añade restricciones `CHECK (documento ~ '^[0-9]{5,12}$')`, `CHECK (celular ~ '^[0-9]{7,15}$')` y `CHECK (length(btrim(correo)) > 0)`.
- **`reservas`** y **`boletas`**: añade índices compuestos `idx_reservas_evento_comprador ON reservas (evento_id, comprador_documento, estado, expira_en)` e `idx_boletas_evento_comprador ON boletas (evento_id, comprador_documento)` para sostener tiempos `< 2 s` (`EAC-06`) bajo bloqueos en transacciones concurrentes.

---

## Fuera de alcance

- Integración con `ServicioSIA` (`SIASimulado`), cálculo de descuento institucional (`EstadoVinculacionSIA`, `ConsultarDescuentoSIAPort`, `ConsultarDescuentoSIA`) y advertencia explícita por indisponibilidad del SIA (`CU-05`, que se acoplará sobre `CrearReserva` aprovechando la transacción y el bloqueo `(evento_id, documento)` implementados aquí).
- Procesamiento de pagos, reintentos y bloqueo de doble cobro sobre `Pago` `pendiente` (`CU-06`).
- Recepción de confirmaciones tardías, emisión de boletas con `CodigoQR` y envío por `ServicioMensajeria` (`CU-07`, `CU-08`).
- Proceso periódico `PlanificadorExpiracion` de expiración de reservas (`CU-09`), sin perjuicio de la evaluación *lazy* `expira_en > ahora` en cada lectura y creación de reserva.
- Cancelación de eventos (`CU-10`) o cancelación/edición manual de una reserva por parte del comprador.
- Reservas simultáneas de múltiples localidades o múltiples eventos en una misma reserva, cuentas con contraseña o suite de pruebas automatizadas (`docs/vision.md`, `AGENTS.md`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR para implementar `CU-04`: todas las reglas de negocio y validaciones de entrada de reserva quedaron cerradas en `specs/004-crear-reserva/spec.md` sin marcas `[NECESITA ACLARACIÓN]`, las decisiones de estilo hexagonal, bloqueos en PostgreSQL, puerto `Reloj`, flujo sin cuentas y stack FastAPI/Vue 3 están cubiertas en `ADR-001`, `ADR-002`, `ADR-003`, `ADR-006` y `ADR-007`, y todos los componentes coinciden con `docs/vistas/01-logica.puml` y `docs/vistas/03-desarrollo.puml`.

*(Nota de actualización: los ADRs y `docs/arquitectura.md` fueron consolidados en estado `Aceptado` el `01/12/2026`; `docs/vistas/secuencias/cu04-crear-reserva.puml` continúa pendiente en Iteración 1, y la implementación de `CU-04` parte sobre la base construida en `CU-01`, `CU-02` y `CU-03`.)*
