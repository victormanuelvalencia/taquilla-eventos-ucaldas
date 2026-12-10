# Plan: 005 aplicar-descuento-sia

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md`, `docs/adr/ADR-001` a `ADR-007`, `docs/diagramas/01-logica.puml`, `docs/diagramas/03-desarrollo.puml`, `specs/004-crear-reserva/plan.md` y `specs/005-aplicar-descuento-sia/spec.md`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Implica introducir y mantener las reglas del beneficio institucional (`EstadoVinculacionSIA`, `ConsultarDescuentoSIAPort`, `ServicioSIA`, `ConsultarDescuentoSIA`) completamente aisladas dentro de `src/backend/src/core/`, sin dependencias hacia FastAPI, Pydantic, `psycopg` ni adaptadores externos. `CrearReserva` (`CU-04`) consume `CU-05` exclusivamente mediante `ConsultarDescuentoSIAPort`, y `ConsultarDescuentoSIA` consulta el exterior exclusivamente mediante `ServicioSIA`, ensamblándose con `SIASimulado` en `src/backend/src/config/bootstrap.py` bajo verificación de `import-linter`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL y bloqueo pesimista:**
  `CU-05` no accede directamente a la base de datos según `docs/diagramas/03-desarrollo.puml` (su único puerto de salida es `ServicioSIA`), pero la verificación previa de elegibilidad en el evento se acopla dentro de la transacción ACID de `CU-04` (`GestorTransaccionesPostgres`, `READ COMMITTED`) bajo el bloqueo `pg_advisory_xact_lock` sobre `(evento_id, comprador_documento)` construido en `CU-04`. Para ello `CU-05` extiende `RepositorioReservas` y `RepositorioBoletas` con las consultas parametrizadas de ocupación del beneficio SIA, garantizando que solicitudes simultáneas del mismo comprador en distintas localidades no apliquen el descuento institucional más de una vez en el mismo evento (`EAC-01`).

- **ADR-003 (`Aceptado`) — Modelado del tiempo mediante el puerto `Reloj`:**
  `CU-05` no consulta directamente el puerto `Reloj`; recibe de `CU-04` el estado de ocupación del beneficio en el evento evaluado con `ahora = reloj.ahora()`. Así, una reserva previa con descuento cuya vigencia de 10 minutos haya expirado (`expira_en <= ahora`, aun con pago `pendiente`) deja de ocupar el beneficio institucional de forma inmediata y determinista usando `RelojSistema` o `RelojControlable`.

- **ADR-004 (`Aceptado`) — Inyección por configuración de proveedores externos (`ServicioSIA`):**
  Define el puerto agnóstico `ServicioSIA` en `src/backend/src/core/ports/out/servicio_sia.py` (`consultar_vinculacion(documento: str) -> EstadoVinculacionSIA` y excepción de puerto `ServicioSIAError`) y su implementación simulada `SIASimulado` en `src/backend/src/adapters/out/sia/`, inyectada por configuración (`SIA_PROVEEDOR=simulado`) desde `bootstrap.py`. Permite sustituir el SIA simulado por un adaptador real futuro sin modificar archivos del núcleo (`PA-05`, `SUP-01`), así como simular indisponibilidad y recuperación del SIA (`SIA_SIMULAR_FALLA`) para validar los escenarios de respaldo con advertencia explícita y preservación del derecho al descuento.

- **ADR-005 (`Aceptado`) — Cobertura, fijación y liberación del beneficio institucional SIA:**
  Aplica la regla de reserva del beneficio SIA (`SUP-04`): el derecho al descuento en 1 boleta por evento se considera ocupado mientras exista una reserva `vigente` no expirada (`expira_en > ahora`, sin importar si su pago está sin iniciar, `pendiente` o `rechazado`) o `confirmada`, o una boleta pagada con `tiene_descuento_sia = TRUE` para ese `(evento_id, comprador_documento)`. Se libera automáticamente si la reserva previa venció (`CU-09`) o fue `anulada` (`CU-10`), no se consume en localidades gratuitas (`0 COP`) ni cuando ocurre falla técnica del SIA (`0%`), es independiente por `evento_id` y queda fijado en `Reserva` al crearse sin recalcularse antes del pago (`CU-06`) aunque cambie la vinculación en el SIA.

- **ADR-007 (`Aceptado`) — Stack tecnológico de Backend (FastAPI) y Frontend (Vue 3):**
  Implica implementar:
  - El núcleo (`src/backend/src/core/`) en **Python 3.12+** con librería estándar, empleando `decimal.Decimal` con `quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)` para ejecutar **redondeo bancario al entero par más cercano** en COP (`specs/005-aplicar-descuento-sia/spec.md`, escenarios 6, 7 y 8) sin errores de punto flotante.
  - La propagación de `aplico_descuento_sia`, `porcentaje_descuento_sia` y `advertencia_sia` en `AdaptadorWebComprador` (FastAPI + Pydantic) y en el **Módulo Web Comprador** (`Vue 3 + TypeScript + Pinia`) con flujo sin contraseña y tiempos locales `< 2 s` por operación (`EAC-06`).
  - Carga de registros SIA de demostración en `src/scripts/datos_demo.py` (`RT-07`), verificación concurrente de unicidad SIA en `src/scripts/validar_concurrencia_reservas.py` (`EAC-01`) y validación escenario por escenario en `validacion.md` (`SUP-05`).

- **ADR que no aplica directamente:** `ADR-006` (generación criptográfica de `Boleta` y `CodigoQR`, que corresponde a `CU-08`, aunque la compra sin cuentas se apoya en `Comprador` ya definido en `CU-04` y `EAC-06`).

---

## Componentes

Todos los componentes corresponden estrictamente a los definidos en `docs/diagramas/03-desarrollo.puml` y `docs/diagramas/01-logica.puml`, construyendo de forma incremental sobre `CU-04` sin duplicar sus artefactos:

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura, 0 dependencias externas)

- **Dominio (`src/backend/src/core/domain/`):**
  - `EstadoVinculacionSIA` (`estado_vinculacion_sia.py`, introducido en `CU-05`): objeto de valor `@dataclass(frozen=True)` con `es_estudiante: bool` y `es_egresado: bool`, y métodos de `01-logica.puml`:
    - `porcentaje_descuento() -> Decimal`: retorna `Decimal("50")` si `es_estudiante` (incluyendo cuando ambos son `True`, sin acumular), `Decimal("30")` si solo `es_egresado`, y `Decimal("0")` en público general.
    - `calcular_descuento_una_boleta(precio_cop: Decimal) -> Decimal`: si `precio_cop <= 0` retorna `Decimal("0")`; en caso contrario calcula `(precio_cop * porcentaje_descuento()) / Decimal("100")` y redondea al entero COP usando **redondeo bancario al par más cercano (`ROUND_HALF_EVEN`)**.
  - `Comprador` (`comprador.py`): reutiliza `validar_documento()` creado en `CU-04` sin duplicar reglas ni excepciones.

- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `ConsultarDescuentoSIAPort` (`consultar_descuento_sia_port.py`, `typing.Protocol`, `CU-05`, introducido aquí): define la entrada (`documento: str`, `precio_cop: Decimal`, `cantidad: int`, `beneficio_ya_ocupado_en_evento: bool`) y el resultado puro `ResultadoDescuentoSIA` (`porcentaje_descuento_sia: Decimal`, `descuento_cop: Decimal`, `monto_total_cop: Decimal`, `aplico_descuento_sia: bool`, `advertencia_sia: str | None`).
  - `CrearReservaPort` (`crear_reserva_port.py`, de `CU-04`): amplía `ReservaCreada` con `advertencia_sia: str | None = None` para transmitir la advertencia explícita al comprador cuando falle el SIA.

- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  - `ServicioSIA` (`servicio_sia.py`, `typing.Protocol`, introducido en `CU-05`): único puerto de salida propio de `CU-05` según `docs/diagramas/03-desarrollo.puml`, con `consultar_vinculacion(documento: str) -> EstadoVinculacionSIA` y la excepción `ServicioSIAError` para fallas técnicas o indisponibilidad.
  - `RepositorioReservas` y `RepositorioBoletas` (`repositorio_reservas.py`, `repositorio_boletas.py`, extendidos desde `CU-04`): añaden `existe_reserva_con_descuento_sia_activa_o_confirmada(evento_id: UUID, documento: str, ahora: datetime) -> bool` y `existe_boleta_con_descuento_sia(evento_id: UUID, documento: str) -> bool`.

- **Casos de uso (`src/backend/src/core/application/`):**
  - `ConsultarDescuentoSIA` (`consultar_descuento_sia.py`, `CU-05`, introducido aquí): implementa `ConsultarDescuentoSIAPort` orquestando `Comprador` (`validar_documento`), `EstadoVinculacionSIA` y `ServicioSIA`:
    1. Valida que `documento` no esté vacío y cumpla de `5` a `12` dígitos numéricos antes de invocar `ServicioSIA` (escenario 19).
    2. Si `precio_cop <= 0` o `beneficio_ya_ocupado_en_evento` es `True`, retorna `0%`, `descuento_cop = 0`, `monto_total_cop = precio_cop * cantidad`, `aplico_descuento_sia = False` y `advertencia_sia = None` sin consumir ni repetir el beneficio (escenarios 9, 10, 11, 12).
    3. Consulta `ServicioSIA.consultar_vinculacion(documento)`.
    4. Si `ServicioSIA` lanza `ServicioSIAError`, aplica respaldo a tarifa de público general (`0%`, `monto_total_cop = precio_cop * cantidad`), `aplico_descuento_sia = False` y retorna `advertencia_sia` explícita informando que no fue posible validar el descuento en el SIA y se aplicó tarifa completa (escenarios 17 y 18).
    5. Si responde con vinculación válida (`porcentaje > 0`), calcula el descuento sobre `1` boleta con `EstadoVinculacionSIA.calcular_descuento_una_boleta(precio_cop)` (`ROUND_HALF_EVEN`), fija `monto_total_cop = (precio_cop * cantidad) - descuento_cop` y marca `aplico_descuento_sia = True` (escenarios 1 a 8, 13, 14, 15).
  - `CrearReserva` (`crear_reserva.py`, integrado desde `CU-04`): dentro de su transacción ya protegida por `pg_advisory_xact_lock` sobre `(evento_id, documento)`, consulta `existe_reserva_con_descuento_sia_activa_o_confirmada` y `existe_boleta_con_descuento_sia`, invoca `ConsultarDescuentoSIAPort` y fija `monto_total_cop`, `aplico_descuento_sia` y `porcentaje_descuento_sia` en la `Reserva` persistida junto con `advertencia_sia` en `ReservaCreada` (escenarios 11 a 18, 20 y 21).

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **SIA (`src/backend/src/adapters/out/sia/`, introducido en `CU-05`):**
  - `SIASimulado` (`sia_simulado.py`): implementa `ServicioSIA` con un diccionario configurable en memoria/datos demo de documentos vinculados (`es_estudiante`, `es_egresado`), retornando `EstadoVinculacionSIA(False, False)` para público general y permitiendo activar o desactivar falla técnica simulada (`SIA_SIMULAR_FALLA`) para probar caída y recuperación sin tocar el núcleo.
- **Persistencia relacional (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioReservasPostgres` y `RepositorioBoletasPostgres`: implementan las consultas SQL parametrizadas de ocupación del beneficio SIA filtradas por `(evento_id, comprador_documento)` usando `ahora` del puerto `Reloj` (`estado = 'vigente' AND expira_en > %s AND aplico_descuento_sia = TRUE`, o `estado = 'confirmada' AND aplico_descuento_sia = TRUE`, excluyendo `vencida` y `anulada`, más `boletas` con `tiene_descuento_sia = TRUE`).
- **Web (`src/backend/src/adapters/in_/http/` y `src/frontend/`):**
  - `AdaptadorWebComprador` (`esquemas_comprador.py`, `adaptador_web_comprador.py`): extiende `ReservaCreadaDTO` con `aplico_descuento_sia`, `porcentaje_descuento_sia` y `advertencia_sia` opcional manteniendo la respuesta en `< 2 s` sin cuentas ni contraseñas (`EAC-06`).
  - `Cliente OpenAPI` (`src/frontend/src/api/comprador.ts`) y `Módulo Web Comprador` (`src/frontend/src/modules/comprador/store.ts`, `ReservaConfirmadaPanel.vue`): muestran el detalle del descuento SIA aplicado en 1 boleta y, cuando `advertencia_sia` venga presente, despliegan un aviso destacado al comprador informando que no se pudo validar en el SIA y se aplicó tarifa completa.
- **Pasarela de pago / Mensajería / QR:** No aplican directamente en `CU-05` (`CU-06` usa `Reserva.monto_total_cop` ya fijado).

### 3. Composición / Configuración e Infraestructura de Soporte

- **`src/backend/src/config/bootstrap.py` (*Composition Root*) y `.env.example`:** lee `SIA_PROVEEDOR=simulado` y `SIA_SIMULAR_FALLA=false|true`, instancia `SIASimulado`, lo inyecta en `ConsultarDescuentoSIA` y conecta `ConsultarDescuentoSIAPort` con `CrearReserva`.
- **`src/scripts/datos_demo.py` y `src/scripts/validar_concurrencia_reservas.py`:** cargan en `SIASimulado` un estudiante (`1053800101`), un egresado (`1053800102`), un usuario con doble vinculación (`1053800103`) y documentos de público general (`1053800001`), además de localidades con precios `45000`, `40000`, `30000`, `25000`, `10001`, `10002`, `10003` y `0 COP` y reservas de ejemplo (`vigente`, vencida con pago `pendiente`, `anulada` y `confirmada`) para validar todos los escenarios, ampliando `validar_concurrencia_reservas.py` para comprobar la unicidad concurrente del beneficio SIA (`EAC-01`).

### Cobertura de escenarios de `spec.md`

| Escenario(s) de `specs/005-aplicar-descuento-sia/spec.md` | Componentes que lo cubren |
|---|---|
| 1. Aplicar 50% de descuento del SIA al reservar una boleta para un comprador estudiante | `EstadoVinculacionSIA`, `ConsultarDescuentoSIAPort`, `ConsultarDescuentoSIA`, `ServicioSIA`, `SIASimulado`, `CrearReserva`, `AdaptadorWebComprador`, `ReservaConfirmadaPanel` |
| 2. Aplicar 50% de descuento del SIA únicamente a una boleta y precio completo a las demás para un comprador estudiante | `EstadoVinculacionSIA.calcular_descuento_una_boleta()`, `ConsultarDescuentoSIA` (`monto_total_cop` sobre `cantidad`), `SIASimulado`, `CrearReserva` |
| 3. Aplicar 30% de descuento del SIA únicamente a una boleta y precio completo a las demás para un comprador egresado | `EstadoVinculacionSIA`, `ConsultarDescuentoSIA`, `SIASimulado`, `CrearReserva`, `ReservaConfirmadaPanel` |
| 4. Aplicar 50% de descuento del SIA sin acumular porcentajes cuando el comprador es estudiante y egresado simultáneamente | `EstadoVinculacionSIA.porcentaje_descuento()`, `ConsultarDescuentoSIA`, `SIASimulado`, `CrearReserva` |
| 5. Aplicar tarifa completa de público general cuando el documento no figura como estudiante ni egresado en el SIA | `EstadoVinculacionSIA` (`0%`), `ConsultarDescuentoSIA`, `SIASimulado`, `CrearReserva` |
| 6. Redondear al entero en COP más cercano cuando el cálculo del descuento SIA produce decimales | `EstadoVinculacionSIA.calcular_descuento_una_boleta()` (`Decimal` + `ROUND_HALF_EVEN`), `ConsultarDescuentoSIA` |
| 7. Aplicar redondeo bancario al entero par inferior cuando el descuento SIA en COP termina en .5 tras un número par | `EstadoVinculacionSIA.calcular_descuento_una_boleta()` (`ROUND_HALF_EVEN` en `10001 COP` → `5000 COP` descuento), `ConsultarDescuentoSIA` |
| 8. Aplicar redondeo bancario al entero par superior cuando el descuento SIA en COP termina en .5 tras un número impar | `EstadoVinculacionSIA.calcular_descuento_una_boleta()` (`ROUND_HALF_EVEN` en `10003 COP` → `5002 COP` descuento), `ConsultarDescuentoSIA` |
| 9. No aplicar ni consumir el beneficio de descuento SIA en una localidad gratuita de precio cero en COP | `EstadoVinculacionSIA.calcular_descuento_una_boleta()` (`precio_cop <= 0`), `ConsultarDescuentoSIA` (`aplico_descuento_sia = False`), `CrearReserva` |
| 10. Conservar el derecho al descuento SIA en una localidad pagada tras reservar en una localidad gratuita del mismo evento | `ConsultarDescuentoSIA`, `CrearReserva`, `RepositorioReservasPostgres` (`aplico_descuento_sia = TRUE`), `RepositorioBoletasPostgres` |
| 11. No repetir el descuento SIA cuando el comprador ya tiene una boleta pagada o reserva confirmada con descuento en el mismo evento | `CrearReserva`, `ConsultarDescuentoSIA`, `RepositorioReservasPostgres` (`estado = 'confirmada'`), `RepositorioBoletasPostgres` (`tiene_descuento_sia = TRUE`) |
| 12. No repetir el descuento SIA mientras exista una reserva vigente con descuento en el mismo evento | `CrearReserva`, `ConsultarDescuentoSIA`, `GestorTransaccionesPostgres` (`pg_advisory_xact_lock`), `RepositorioReservasPostgres` (`estado = 'vigente' AND expira_en > ahora`) |
| 13. Liberar el derecho al descuento SIA cuando una reserva previa del mismo evento venció por plazo de 10 minutos | `Reloj`, `CrearReserva`, `ConsultarDescuentoSIA`, `RepositorioReservasPostgres` (`expira_en > ahora`) |
| 14. Liberar el derecho al descuento SIA cuando una reserva previa del mismo evento fue anulada | `CrearReserva`, `ConsultarDescuentoSIA`, `RepositorioReservasPostgres` (excluye `anulada`) |
| 15. Aplicar el descuento del SIA de forma independiente en otro evento publicado distinto | `CrearReserva`, `ConsultarDescuentoSIA`, `RepositorioReservasPostgres`, `RepositorioBoletasPostgres` (filtrado por `evento_id`) |
| 16. Mantener fijo el descuento SIA aplicado a una reserva vigente aunque cambie la vinculación en el SIA antes del pago | `Reserva` (`monto_total_cop`, `porcentaje_descuento_sia` persistidos al crear), `ConsultarDescuentoSIA` (solo invocado al crear reserva) |
| 17. Aplicar tarifa de público general con advertencia explícita ante indisponibilidad técnica del servicio SIA | `ServicioSIA` (`ServicioSIAError`), `SIASimulado`, `ConsultarDescuentoSIA` (`0%`, `aplico_descuento_sia = False`, `advertencia_sia`), `CrearReserva`, `AdaptadorWebComprador`, `ReservaConfirmadaPanel` |
| 18. Conservar el derecho al descuento SIA en una nueva reserva tras recuperarse el servicio SIA sin modificar la reserva previa | `ConsultarDescuentoSIA` (`aplico_descuento_sia = False` en reserva fallida no ocupa beneficio), `SIASimulado`, `CrearReserva`, `RepositorioReservasPostgres` |
| 19. Rechazar la consulta de descuento SIA cuando el documento del comprador está vacío o tiene formato inválido | `Comprador` (validación 5–12 dígitos numéricos), `ConsultarDescuentoSIA`, `Excepciones`, `AdaptadorWebComprador` |
| 20. EAC-01 - Garantizar aplicación única del descuento del SIA ante solicitudes concurrentes del mismo comprador | `GestorTransaccionesPostgres` (`pg_advisory_xact_lock` sobre `(evento_id, documento)`), `CrearReserva`, `ConsultarDescuentoSIA`, `src/scripts/validar_concurrencia_reservas.py` |
| 21. EAC-06 - Consultar el SIA y aplicar el descuento institucional automáticamente sin contraseña en menos de 2 segundos | `AdaptadorWebComprador` (ruta pública), `CrearReserva`, `ConsultarDescuentoSIA`, `SIASimulado`, `Módulo Web Comprador` (`ReservaConfirmadaPanel`) |

---

## Flujo

`CU-05` **no es un caso de uso primario** en `docs/drivers.md` (por ello no tiene diagrama propio en `docs/diagramas/secuencias/`); conforme a `docs/drivers.md` y `docs/diagramas/03-desarrollo.puml`, se acopla sobre `CU-04` (`CrearReserva --> ConsultarDescuentoSIAPort`):

1. Durante la creación de una reserva en `CU-04` (ya dentro de la transacción con bloqueo por `(evento_id, documento)` y verificación de tope `<= 4`), `CrearReserva` consulta si el comprador ya ocupó el descuento SIA en el evento (`RepositorioReservas` con `estado = 'vigente' AND expira_en > ahora` o `estado = 'confirmada'`, y `RepositorioBoletas` con `tiene_descuento_sia = TRUE`) e invoca `ConsultarDescuentoSIAPort` con `documento`, `precio_cop`, `cantidad` y `beneficio_ya_ocupado_en_evento`.
2. `ConsultarDescuentoSIA` valida que `documento` cumpla `5` a `12` dígitos numéricos mediante la validación compartida de `Comprador`.
3. Si `precio_cop <= 0` o `beneficio_ya_ocupado_en_evento` es verdadero, devuelve `0%` sin marcar consumo del beneficio ni advertencia.
4. En caso contrario, llama a `ServicioSIA.consultar_vinculacion(documento)` (`SIASimulado`):
   - Si el servicio falla (`ServicioSIAError`), responde con tarifa de público general (`0%`), `aplico_descuento_sia = False` y una `advertencia_sia` explícita.
   - Si el servicio responde, `EstadoVinculacionSIA` determina el porcentaje (`50%` si `es_estudiante`, `30%` si solo `es_egresado`, `0%` si ninguno) y calcula el descuento sobre `1` boleta con redondeo bancario (`ROUND_HALF_EVEN`), fijando `monto_total_cop` y `aplico_descuento_sia = True` cuando el porcentaje es `> 0`.
5. `CrearReserva` guarda la `Reserva` con los valores fijados (inmutables hasta el pago en `CU-06`) y `AdaptadorWebComprador` / `Módulo Web Comprador` muestran al comprador el total en COP, el descuento aplicado o la advertencia explícita si falló el SIA.

---

## Datos

### Entidades y objetos de valor del dominio (`docs/diagramas/01-logica.puml`)

- `EstadoVinculacionSIA` (*value object*, creado en `CU-05`): `es_estudiante: bool`, `es_egresado: bool`.
- `Reserva` (de `CU-04`): `monto_total_cop: Decimal` (entero COP `>= 0`), `aplico_descuento_sia: bool`, `porcentaje_descuento_sia: Decimal` (`0`, `30` o `50`), `estado: EstadoReserva`, `expira_en: datetime` (UTC).
- `Boleta`: `precio_pagado_cop: Decimal`, `tiene_descuento_sia: bool`.
- `Comprador` (de `CU-04`): `documento: str` (`5` a `12` dígitos numéricos).

### Tablas del modelo relacional (`PostgreSQL`, `src/backend/db/migrations/`)

No requiere nuevas tablas ni columnas: reutiliza las columnas `aplico_descuento_sia` y `porcentaje_descuento_sia` en `reservas` y `tiene_descuento_sia` en `boletas` creadas en `002_reservas_pagos_boletas.sql`, junto con los índices compuestos por `(evento_id, comprador_documento)` previstos en `003_cu04_compradores_indices.sql`. Los datos de vinculación SIA residen en el adaptador `SIASimulado` cargado por `src/scripts/datos_demo.py` (`SUP-01`).

---

## Fuera de alcance

- Consulta o previsualización independiente de descuento SIA fuera del flujo de reserva en `CU-04` (la vista `docs/diagramas/03-desarrollo.puml` conecta `CU-05` exclusivamente desde `CrearReserva`).
- Integración en producción con el SIA real de la Universidad de Caldas (`docs/vision.md`, `SUP-01`).
- Validación de tope máximo de 4 boletas, control de cupo en localidad, máquina de estados de pago, confirmación tardía, emisión QR o expiración periódica (`CU-04`, `CU-06`, `CU-07`, `CU-08`, `CU-09`).
- Modificación retroactiva del monto de una reserva ya creada cuando el SIA se recupere o cambie la vinculación del comprador.

---

## Decisiones pendientes

Ninguna decisión arquitectónica faltante en los ADR para implementar `CU-05`: las reglas de redondeo bancario (`ROUND_HALF_EVEN`) y advertencia explícita + preservación ante indisponibilidad técnica del SIA quedaron cerradas en `specs/005-aplicar-descuento-sia/spec.md`, y el diseño hexagonal, puerto `ServicioSIA`, inyección por configuración, cobertura del beneficio y stack tecnológico están cubiertos en `ADR-001` a `ADR-005` y `ADR-007`.

*(Nota de actualización v1.0: ADRs aceptados el `01/12/2026`; el diagrama `docs/diagramas/secuencias/cu06-procesar-pago.puml` existe y `bootstrap.py` inyecta `EmitirYEntregarBoletas` (`CU-08`) en `ProcesarPago`; no se usó adaptador puente.)*
