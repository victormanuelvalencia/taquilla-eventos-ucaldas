# Tareas: 008 emitir-boletas-qr

> **Referencia:** Descomposición de [`specs/008-emitir-boletas-qr/spec.md`](spec.md) y [`specs/008-emitir-boletas-qr/plan.md`](plan.md) para el issue padre **`#31` (`[CU-08] Emitir y entregar boletas con código QR`)** en la **Iteración 2** (`5.80 h` totales en **6 tareas atómicas `<= 4.00 h`**, máximo `1.20 h`), ordenadas de adentro hacia afuera con reparto paralelo sincronizado con GitHub Projects `#4`.

- [X] CU-08-T01 Implementar entidad `Boleta`, objeto de valor `CodigoQR` y excepciones de emisión en el dominio
      Issue padre: #31 | Sub-issue: #200 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@Kippie01PW` | PR: #224 (`1941206`)
      Archivos: `src/backend/src/core/domain/__init__.py`, `src/backend/src/core/domain/boleta.py`, `src/backend/src/core/domain/codigo_qr.py`, `src/backend/src/core/domain/excepciones.py`
      Escenarios: 1, 2, 3, 4, 5, 10
      Depende de: CU-06-T01
      Alcance y calidad: Modela en Python 3.12+ stdlib pura `CodigoQR` (`contenido`, `imagen_base64`, `formato`) y `Boleta` (`codigo` no vacío, `pago_id: UUID | None` para `0 COP`, `precio_pagado_cop >= 0` entero en `Decimal`, `tiene_descuento_sia`, `emitida_en` UTC) conforme a `01-logica.md` y `ADR-006`, más excepciones puras de emisión verificadas con `import-linter`, `ruff TID251` y `mypy --strict`.

- [X] CU-08-T02 Definir puertos de seguridad/QR/mensajería e implementar caso de uso `EmitirYEntregarBoletas`
      Issue padre: #31 | Sub-issue: #201 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@Kippie01PW` | PR: #225 (`b11d242`)
      Archivos: `src/backend/src/core/ports/in_/emitir_y_entregar_boletas_port.py`, `src/backend/src/core/ports/out/__init__.py`, `src/backend/src/core/ports/out/generador_codigo_seguro.py`, `src/backend/src/core/ports/out/generador_qr.py`, `src/backend/src/core/ports/out/servicio_mensajeria.py`, `src/backend/src/core/ports/out/repositorio_boletas.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/emitir_y_entregar_boletas.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
      Depende de: CU-08-T01, CU-06-T02
      Alcance y calidad: Reutiliza sin cambios el contrato `EmitirYEntregarBoletasPort.emitir_y_entregar(...) -> list[BoletaEmitida]` declarado en `specs/006-procesar-pago/plan.md` (sin modificar `ProcesarPago`), define `GeneradorCodigoSeguro`, `GeneradorQR`, `ServicioMensajeria` (`enviar_boletas`, `notificar_reembolso`, `notificar_cancelacion_evento`, `ServicioMensajeriaError`) y extiende `RepositorioBoletas`. Implementa `EmitirYEntregarBoletas` como nodo sumidero del DAG (`03-desarrollo.puml`): idempotencia por `reserva_id`, reparto del descuento SIA en `1` boleta, bucle `1..reserva.cantidad` (máx. `4`) con reintento ante colisión de unicidad, soporte `pago_id = None` para `0 COP` y manejo resiliente post-*commit* ante `ServicioMensajeriaError` sin revertir persistencia, propagando excepción controlada con las `boletas_emitidas` persistidas y el detalle de `advertencia_emision` (`DT-03`).

- [X] CU-08-T03 Implementar `GeneradorCodigoCSPRNG`, `GeneradorQRLibreria` y persistencia de emisión en `RepositorioBoletasPostgres`
      Issue padre: #31 | Sub-issue: #202 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@Kippie01PW` | PR: #226 (`f11f069`)
      Archivos: `src/backend/pyproject.toml`, `src/backend/src/adapters/out/qr/__init__.py`, `src/backend/src/adapters/out/qr/generador_codigo_csprng.py`, `src/backend/src/adapters/out/qr/generador_qr_libreria.py`, `src/backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`
      Escenarios: 1, 2, 3, 6, 7, 10, 12
      Depende de: CU-08-T02
      Alcance y calidad: Añade `qrcode>=8.0,<9.0` puro (sin Pillow / sin `qrcode[pil]`) en `src/backend/pyproject.toml` (`ADR-007`), implementa `GeneradorCodigoCSPRNG` (`secrets`, ≥ 128 bits no consecutivo, `EAC-05`) y `GeneradorQRLibreria` (`SVG` en Base64 vía `SvgPathImage`, `ADR-006`) exclusivamente en `src/backend/src/adapters/out/qr/`, y extiende `RepositorioBoletasPostgres` con `listar_boletas_reserva` y `guardar_boleta` manejando `UNIQUE (codigo)` y `pago_id NULL` sobre `002_reservas_pagos_boletas.sql`.

- [X] CU-08-T04 Implementar `MensajeriaConsola` y `MensajeriaArchivo` intercambiables por `.env` y reemplazar puente en `bootstrap.py`
      Issue padre: #31 | Sub-issue: #203 | Iteración: 2 | Estimación: 1.20 h | Responsable: `@MaritaCostilla` | PR: #230 (`db799d0`)
      Archivos: `src/backend/src/adapters/out/messaging/__init__.py`, `src/backend/src/adapters/out/messaging/mensajeria_consola.py`, `src/backend/src/adapters/out/messaging/mensajeria_archivo.py`, `src/backend/src/config/bootstrap.py`, `.env.example`, `README.md`
      Escenarios: 1, 3, 8, 9, 11
      Depende de: CU-08-T03, CU-06-T05
      Alcance y calidad: Implementa los dos adaptadores intercambiables de `ServicioMensajeria` (`MENSAJERIA_PROVEEDOR=consola|archivo`, `MENSAJERIA_ARCHIVO_RUTA`, `MENSAJERIA_SIMULAR_FALLA`) con `0` cambios en `core/` (`EAC-02`, `ADR-004`), reemplaza el adaptador puente temporal de `CU-06` en `bootstrap.py` (`DT-03`) conectando `EmitirYEntregarBoletas`, y documenta las variables en `.env.example` y `README.md`.

- [X] CU-08-T05 Implementar visualización y descarga inmediata de boletas con código QR en el `Módulo Web Comprador`
      Issue padre: #31 | Sub-issue: #204 | Iteración: 2 | Estimación: 1.20 h | Responsable: `@MaritaCostilla` | PR: #231 (`8e1b353`)
      Archivos: `src/frontend/src/api/comprador.ts`, `src/frontend/src/modules/comprador/store.ts`, `src/frontend/src/modules/comprador/components/BoletasEmitidasPanel.vue`, `src/frontend/src/modules/comprador/components/PagoReservaPanel.vue`
      Escenarios: 1, 2, 3, 8, 10, 12
      Depende de: CU-08-T04, CU-06-T06
      Alcance y calidad: Crea `BoletasEmitidasPanel.vue` y lo integra en `PagoReservaPanel.vue` para desplegar de inmediato sin contraseña las `1..4` boletas individuales con código único, precio pagado, marca de descuento SIA, imagen `CodigoQR` (`data:image/svg+xml;base64,...`) y botón de descarga (`.svg`), más aviso destacado ante `advertencia_emision` (`EAC-06`), pasando `vue-tsc` y `npm run build`.

- [X] CU-08-T06 Ejecutar validación funcional, de seguridad QR (`EAC-05`), modificabilidad (`EAC-02`) y desempeño (`EAC-06`) de `CU-08`
      Issue padre: #31 | Sub-issue: #205 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@victormanuelvalencia` | PR: #233 (`36fab0a`)
      Archivos: `specs/008-emitir-boletas-qr/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
      Depende de: CU-08-T05
      Alcance y calidad: Ejecuta y documenta los 12 escenarios de `spec.md`: verifica emisión de `1..4` boletas (con pago, con descuento SIA y gratuitas de `0 COP` con `pago_id = NULL`), entropía CSPRNG ≥ 128 bits sin patrones consecutivos ni colisiones e imágenes QR legibles (`EAC-05`), intercambio `consola` ↔ `archivo` vía `.env` con `0` cambios en `core/` en `git log` (`EAC-02`), resiliencia post-*commit* (`DT-03`), entrega local `< 2 s` (`EAC-06`) y análisis estático limpio (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`).
