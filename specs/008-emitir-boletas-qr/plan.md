# Plan: 008 emitir-boletas-qr

> **Estado de referencia documental:** Basado en `AGENTS.md`, `docs/arquitectura.md`, `docs/vision.md`, `docs/drivers.md` (`CU-08`, `ESC-04`), `docs/adr/ADR-001` a `ADR-007`, `docs/vistas/01-logica.md` a `04-fisica.md`, `docs/diagramas/03-desarrollo.puml`, `docs/diagramas/secuencias/cu08-emitir-entregar-boletas.puml`, `src/backend/db/migrations/002_reservas_pagos_boletas.sql` y `specs/006-procesar-pago/plan.md`.

## Decisiones que aplican

- **ADR-001 (`Aceptado`) — Arquitectura Hexagonal (Puertos y Adaptadores):**
  Aísla `Boleta`, `CodigoQR`, `EmitirYEntregarBoletas` y los puertos `GeneradorCodigoSeguro`, `GeneradorQR`, `ServicioMensajeria` y `RepositorioBoletas` dentro de `src/backend/src/core/` sin importar `qrcode`, `secrets` (encapsulado en adaptador), `psycopg` ni FastAPI. `EmitirYEntregarBoletas` actúa como nodo sumidero del DAG (`CU-06 -> CU-08`, `CU-07 -> CU-08`, ver `03-desarrollo.puml`), cableado en `src/backend/src/config/bootstrap.py` como implementación de `EmitirYEntregarBoletasPort` (reemplazando el puente temporal `_PuenteEmisionBoletasTemporal` de `CU-06-T05`) sin modificar `ProcesarPago` ni alterar la firma de `EmitirYEntregarBoletasPort`.

- **ADR-002 (`Aceptado`) — Base de datos PostgreSQL:**
  Reutiliza directamente la tabla `boletas` creada en `src/backend/db/migrations/002_reservas_pagos_boletas.sql` (sin requerir nuevas migraciones): restricción `UNIQUE (codigo)` contra colisiones, `pago_id UUID REFERENCES pagos(id)` **anulable** para localidades gratuitas de `0 COP`, `CHECK` de integridad (`precio_pagado_cop >= 0` entero, campos QR no vacíos) e índices existentes por `(evento_id, localidad_id)` y `(evento_id, comprador_documento)`.

- **ADR-003 (`Aceptado`) — Puerto `Reloj`:**
  Obtiene `emitida_en = reloj.ahora()` en UTC consciente de zona horaria sin invocar `datetime.now()` en `core/` ni `NOW()` en SQL.

- **ADR-004 (`Aceptado`) — Inyección por configuración de `ServicioMensajeria`:**
  Define `ServicioMensajeria` en `src/backend/src/core/ports/out/servicio_mensajeria.py` con las operaciones `enviar_boletas(...)`, `notificar_reembolso(...)`, `notificar_cancelacion_evento(...)` y excepción técnica `ServicioMensajeriaError`. Implementa dos adaptadores intercambiables en `src/backend/src/adapters/out/messaging/`: `MensajeriaConsola` (`MENSAJERIA_PROVEEDOR=consola`) y `MensajeriaArchivo` (`MENSAJERIA_PROVEEDOR=archivo`, ruta configurable vía `MENSAJERIA_ARCHIVO_RUTA` y bandera `MENSAJERIA_SIMULAR_FALLA=false|true`), ensamblados en `src/backend/src/config/bootstrap.py` con `0` cambios en `core/` (`EAC-02`, `RT-02`, `SUP-02`).

- **ADR-005 (`Aceptado`) — Resiliencia post-*commit* (`DT-03`):**
  `EmitirYEntregarBoletas` se ejecuta **fuera** de la transacción financiera de `CU-06` y `CU-07`. Si `ServicioMensajeria` falla tras persistir las boletas, el pago aprobado, la reserva confirmada y las boletas persistidas **no sufren *rollback***: `EmitirYEntregarBoletas` propaga una excepción controlada de entrega que transporta las `boletas_emitidas: list[BoletaEmitida]` ya persistidas y el detalle de advertencia para que `CU-06` / `CU-07` informen `advertencia_emision` sin alterar el retorno `list[BoletaEmitida]` del puerto.

- **ADR-006 (`Aceptado`) — Generación segura de boletas con código CSPRNG, `CodigoQR` y flujo sin cuentas:**
  - `GeneradorCodigoSeguro` (`GeneradorCodigoCSPRNG` en `src/backend/src/adapters/out/qr/`) emplea `secrets` (CSPRNG nativo, mínimo `128` bits de entropía codificados sin caracteres ambiguos, ej. `UCAL-9F4K-2M8X-7Q3P-W6R1`), independiente de llaves primarias UUID (`EAC-05`).
  - `GeneradorQR` (`GeneradorQRLibreria` en `src/backend/src/adapters/out/qr/`) genera la imagen individual en formato **`SVG` puro (sin Pillow)** codificada en Base64 (`formato="SVG"`, mediante `qrcode.image.svg.SvgPathImage`), encapsulando código de boleta, `evento_id` y `localidad_id` (mientras el dominio `CodigoQR` mantiene compatibilidad con `SVG` | `PNG` detrás del puerto según `ADR-006`).
  - Entrega directa sin cuentas ni contraseñas en la interfaz web (`CU-06`) y por `ServicioMensajeria` (`CU-06` y `CU-07`).

- **ADR-007 (`Aceptado`) — Stack tecnológico:**
  Incorpora únicamente la librería `qrcode` pura (sin extra `[pil]` ni dependencia nativa de Pillow, ya justificada en `ADR-007` y listada como prohibida en `core/` por `import-linter` en `src/backend/pyproject.toml`) exclusivamente en `src/backend/src/adapters/out/qr/` para renderizado `SVG` en Base64, y expone la visualización y descarga de imágenes QR en el `Módulo Web Comprador` (Vue 3 + TypeScript + Pinia) manteniendo respuestas locales `< 2 s` (`EAC-06`).

---

## Componentes

### 1. Núcleo (`src/backend/src/core/` — Python 3.12+ stdlib pura)

- **Dominio (`src/backend/src/core/domain/`):**
  - `CodigoQR` (`codigo_qr.py`): `@dataclass(frozen=True)` con `contenido: str`, `imagen_base64: str`, `formato: str` (admite `SVG` | `PNG` en el dominio para respetar `ADR-006`; la implementación `GeneradorQRLibreria` produce `SVG`), validando campos no vacíos.
  - `Boleta` (`boleta.py`): `@dataclass(frozen=True)` con `id: UUID`, `codigo: str`, `evento_id: UUID`, `localidad_id: UUID`, `reserva_id: UUID`, `pago_id: UUID | None`, `comprador_documento: str`, `precio_pagado_cop: Decimal`, `tiene_descuento_sia: bool`, `codigo_qr: CodigoQR`, `emitida_en: datetime`.
  - `Excepciones` (`excepciones.py`): excepciones puras para emisión sobre reserva no confirmada, pago no aprobado faltante en monto `> 0`, agotamiento de reintentos de unicidad y fallo controlado de entrega post-*commit* (portando las boletas ya persistidas y la advertencia de mensajería para `CU-06`/`CU-07`).
- **Puertos de entrada (`src/backend/src/core/ports/in_/`):**
  - `EmitirYEntregarBoletasPort` (`emitir_y_entregar_boletas_port.py`): reutiliza **exactamente** el contrato declarado en `specs/006-procesar-pago/plan.md`: `emitir_y_entregar(reserva: Reserva, pago: Pago | None, comprador: Comprador) -> list[BoletaEmitida]`, manteniendo `0` cambios en `ProcesarPago` dentro de `src/backend/src/core/` al conectar `CU-08`.
- **Puertos de salida (`src/backend/src/core/ports/out/`):**
  - `GeneradorCodigoSeguro` (`generador_codigo_seguro.py`): `generar_codigo() -> str`.
  - `GeneradorQR` (`generador_qr.py`): `generar_imagen(contenido: str) -> CodigoQR`.
  - `ServicioMensajeria` (`servicio_mensajeria.py`): `enviar_boletas(comprador, evento, localidad, boletas)`, `notificar_reembolso(...)`, `notificar_cancelacion_evento(...)` y `ServicioMensajeriaError`.
  - `RepositorioBoletas` (`repositorio_boletas.py`): extiende con `listar_boletas_reserva(reserva_id: UUID) -> list[Boleta]` y `guardar_boleta(boleta: Boleta) -> None` (traduciendo violación de `UNIQUE (codigo)` a error controlado de colisión).
  - Reutiliza `Reloj` y `RepositorioEventos`.
- **Casos de uso (`src/backend/src/core/application/`):**
  - `EmitirYEntregarBoletas` (`emitir_y_entregar_boletas.py`): implementa `EmitirYEntregarBoletasPort.emitir_y_entregar(...) -> list[BoletaEmitida]`; valida reserva `confirmada` y pago `aprobado` si `monto_total_cop > 0` (`pago = None` si `0 COP`), aplica idempotencia si ya existen boletas para `reserva.id`, calcula el precio unitario de cada boleta (descuento SIA en la primera boleta si `aplico_descuento_sia = True`), ejecuta el bucle `1..reserva.cantidad` (máx. `4`) generando código CSPRNG + `CodigoQR` y persistiendo con reintento ante colisión de `UNIQUE (codigo)`, y despacha por `ServicioMensajeria`: si el envío es exitoso retorna `list[BoletaEmitida]`; si ocurre `ServicioMensajeriaError`, preserva todas las boletas persistidas sin *rollback* y propaga la excepción controlada de entrega con las `boletas_emitidas` y el detalle para `advertencia_emision` (`DT-03`).

### 2. Adaptadores (`src/backend/src/adapters/` y `src/frontend/`)

- **Seguridad y QR (`src/backend/src/adapters/out/qr/`):**
  - `GeneradorCodigoCSPRNG` (`generador_codigo_csprng.py`): genera códigos con `secrets.token_bytes(16)` (128 bits) en formato legible sin caracteres ambiguos (`UCAL-XXXX-XXXX-XXXX-XXXX`).
  - `GeneradorQRLibreria` (`generador_qr_libreria.py`): usa `qrcode` puro sin Pillow (`qrcode.image.svg.SvgPathImage`, sin instalar `qrcode[pil]`) generando **`SVG` codificado en Base64** (`formato="SVG"`), listo para renderizar en `<img src="data:image/svg+xml;base64,...">` y descargar como archivo `.svg`.
- **Mensajería (`src/backend/src/adapters/out/messaging/`):**
  - `MensajeriaConsola` (`mensajeria_consola.py`): registra el mensaje formateado con códigos de boleta y destinatario en salida estándar/logger.
  - `MensajeriaArchivo` (`mensajeria_archivo.py`): escribe cada entrega en un archivo JSONL/texto verificable en host (`MENSAJERIA_ARCHIVO_RUTA`), soportando `MENSAJERIA_SIMULAR_FALLA` para probar `DT-03`.
- **Persistencia (`src/backend/src/adapters/out/persistence/`):**
  - `RepositorioBoletasPostgres`: implementa `listar_boletas_reserva` y `guardar_boleta` con `psycopg` v3 y SQL parametrizado sobre `boletas` (`pago_id` anulable, detección de `UniqueViolation` sobre `codigo`).
- **Frontend (`src/frontend/src/`):**
  - Extiende `src/frontend/src/api/comprador.ts`, `store.ts` y `PagoReservaPanel.vue` incorporando `BoletasEmitidasPanel.vue` para mostrar las `1..4` boletas individuales con código único, imagen `CodigoQR` (`data:image/svg+xml;base64,...`), botón de descarga directa (`.svg`) y alerta controlada cuando exista `advertencia_emision` (`EAC-06`).

### 3. Composición y configuración

- **`src/backend/pyproject.toml`:** agrega `qrcode>=8.0,<9.0` (paquete puro para salida `SVG` sin Pillow / sin `qrcode[pil]`) a `dependencies` (ya permitida en `ADR-007` y bloqueada en `src.core` por `import-linter`).
- **`src/backend/src/config/bootstrap.py`, `.env.example` y `README.md`:** lee `MENSAJERIA_PROVEEDOR=consola|archivo`, `MENSAJERIA_ARCHIVO_RUTA` y `MENSAJERIA_SIMULAR_FALLA`, instancia `GeneradorCodigoCSPRNG`, `GeneradorQRLibreria`, `EmitirYEntregarBoletas` y la inyecta en `ProcesarPago` y `ProcesarConfirmacionTardia` sin modificar `core/`.

---

## Flujo

Sigue exactamente [`docs/diagramas/secuencias/cu08-emitir-entregar-boletas.puml`](../../docs/diagramas/secuencias/cu08-emitir-entregar-boletas.puml) (`ESC-04`):
1. Disparo post-*commit* desde `CU-06` o `CU-07` con `(reserva, pago | None, comprador)`.
2. Validación de precondiciones e idempotencia por `reserva_id`, y cálculo del reparto de precios en COP (descuento SIA en máximo 1 boleta).
3. Bucle `loop [1..reserva.cantidad, máx. 4]`: `GeneradorCodigoSeguro` (CSPRNG ≥ 128 bits) → `GeneradorQR` (`CodigoQR` individual) → `INSERT INTO boletas` (`UNIQUE (codigo)`, `pago_id` anulable para `0 COP`) con reintento ante colisión.
4. Despacho por `ServicioMensajeria.enviar_boletas(...)` con manejo resiliente de `ServicioMensajeriaError` → `advertencia_emision` sin revertir el cobro ni las boletas (`DT-03`).
5. Retorno inmediato de las boletas QR a `Aplicación web` en flujos síncronos (`CU-06`, `< 2 s`, `EAC-06`) o entrega asíncrona por mensajería en flujos tardíos (`CU-07`).

---

## Datos

- **Dominio:** `Boleta`, `CodigoQR`, `Reserva`, `Pago` (opcional), `Comprador`, `Evento`, `Localidad`.
- **Tablas PostgreSQL:** `boletas` (`002_reservas_pagos_boletas.sql`, sin nuevas migraciones requeridas).

---

## Fuera de alcance

- Lector físico o aplicación móvil para escaneo de QR en la puerta del evento (`docs/vision.md`).
- Cuentas con contraseña o portal de recuperación histórica de boletas (`ADR-006`, `DT-05`).
- Envío por servidor SMTP comercial en producción (`SUP-02`).

---

## Decisiones pendientes

Ninguna decisión arquitectónica pendiente: `ADR-004`, `ADR-005`, `ADR-006`, `ADR-007` y `docs/diagramas/secuencias/cu08-emitir-entregar-boletas.puml` cubren todo el alcance de `CU-08`.
