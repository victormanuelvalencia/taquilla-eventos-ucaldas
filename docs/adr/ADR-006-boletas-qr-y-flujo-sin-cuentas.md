# ADR-006: Generación segura de boletas con código QR y flujo sin cuentas de usuario

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** OB-02, OB-04, RN-01, PA-06, EAC-05, EAC-06, SUP-04, CU-08

## Contexto

Cada cupo pagado debe emitir una `Boleta` individual con un código único, aleatorio y no consecutivo acompañado de su imagen `CodigoQR`, entregada en pantalla al confirmar y mediante `ServicioMensajeria` (`RN-01`, `CU-08`). El comprador no crea cuentas ni contraseñas y debe completar todo el proceso en menos de 2 minutos (`OB-02`, `EAC-06`), evitando que terceros puedan inferir o enumerar códigos válidos de boletas ajenas (`EAC-05`).

## Opciones consideradas

| Criterio (Driver) | Opción 1: Código CSPRNG (≥ 128 bits) + puerto `GeneradorQR` + entrega directa sin cuentas | Opción 2: IDs autoincrementales o secuenciales codificados en QR | Opción 3: Registro de cuentas con contraseña para descargar boletas |
|---|---|---|---|
| **No predictibilidad (`EAC-05`, `RN-01`)** | Cumple al 100%: entropía criptográfica imposible de adivinar o enumerar. | Falla `EAC-05` y `RN-01`: permite enumeración trivial de boletas vecinas. | Protege el acceso con sesión, pero no evita códigos predecibles por sí sola. |
| **Fricción y tiempo < 2 min (`OB-02`, `EAC-06`)** | Mínima: solo solicita `documento`, `correo` y `celular` durante la reserva y entrega las boletas inmediatamente tras el pago. | Mínima, pero insegura. | Incumple explícitamente el alcance de `vision.md` ("sin cuentas ni perfiles persistentes para compradores"). |
| **Desacoplamiento del núcleo (`RT-01`, `PA-01`)** | El núcleo depende solo de los puertos `GeneradorCodigoSeguro` y `GeneradorQR`, sin importar librerías gráficas ni de criptografía de infraestructura. | Acopla el código visible de negocio a la secuencia interna de la BD. | Introduce complejidad de autenticación/recuperación fuera del MVP (`RI-04`). |

## Decisión

1. **Identificador público de `Boleta`:** Se genera mediante el puerto `GeneradorCodigoSeguro` (`GeneradorCodigoCSPRNG` en `src/backend/src/adapters/out/qr/`) implementado con `secrets` (`CSPRNG`, mínimo 128 bits de entropía codificados en Base32/hex en bloques legibles sin caracteres ambiguos, por ejemplo `UCAL-9F4K-2M8X-7Q3P-W6R1`), independiente de la llave primaria interna de la base de datos y protegido por restricción `UNIQUE` en PostgreSQL.
2. **Generación de `CodigoQR`:** Se abstrae tras el puerto `GeneradorQR` (`GeneradorQRLibreria` en `src/backend/src/adapters/out/qr/`, `generar_imagen(contenido: str) -> CodigoQR` en formato SVG Base64, con soporte en el objeto de valor para `PNG`/`SVG`). El contenido del QR encapsula el código único de la boleta junto con el identificador de evento/localidad para verificación unívoca de la boleta digital (el control de ingreso o escaneo físico en puerta queda fuera de alcance según `vision.md`).
3. **Flujo de entrega sin contraseñas:**
   - El comprador se identifica únicamente mediante `documento` (`5` a `12` dígitos), `correo` válido y `celular` (`7` a `15` dígitos), validando coincidencia exacta de contacto cuando el documento ya existe en `compradores` (`CU-04`).
   - Al aprobarse el pago (`CU-06` o `CU-07`) o confirmarse una reserva gratuita de `0 COP` (`pago = None`, con `boletas.pago_id` anulable en PostgreSQL), `CU-08` (`EmitirYEntregarBoletasPort`, invocado en fase post-*commit*) genera una `Boleta` y un `CodigoQR` por cada cupo confirmado, los persiste y los envía a través de `ServicioMensajeria` al correo/celular del comprador.
   - Si la confirmación es síncrona en `CU-06`, la respuesta muestra de inmediato en la interfaz web las boletas con sus imágenes `CodigoQR` listas para descargar o guardar, sin requerir inicio de sesión.

## Consecuencias

- **Positivas:** 0% de códigos consecutivos o predecibles (`EAC-05`), recorrido completo sin contraseñas en menos de 2 minutos (`EAC-06`) y aislamiento total de la librería de generación QR tras un puerto.
- **Negativas / Trade-offs:** Sin cuentas de comprador, la recuperación posterior de una boleta depende del mensaje entregado por `ServicioMensajeria` (o de una consulta futura fuera de este MVP si la administración decide ampliarla).
- **Verificación:** Validación funcional en `validacion.md` inspeccionando el uso de CSPRNG (`secrets`) en `GeneradorCodigoSeguro` y emitiendo múltiples boletas mediante el flujo de compra con datos de demostración para comprobar unicidad, ausencia de patrones consecutivos e imagen `CodigoQR` legible en el 100% de las boletas emitidas.

## Vistas arquitectónicas afectadas

- **Contexto del Sistema:** [`../contexto.md`](../contexto.md) ([`../diagramas/contexto.puml`](../diagramas/contexto.puml)) — Caracteriza al `Comprador` sin cuenta ni contraseña (`documento`, `correo`, `celular`) y la entrega de boletas digitales con `CodigoQR` en web y vía `Servicio de mensajería`.
- **Vista Lógica:** [`../vistas/01-logica.md`](../vistas/01-logica.md) ([`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)) — Modela `Comprador` sin credenciales, `Boleta` (`codigo` criptográfico único y no consecutivo) y `CodigoQR`, incluyendo `Pago "0..1" --> "0..4" Boleta` para localidades gratuitas de `0 COP`.
- **Vista de Procesos / Contenedores:** [`../vistas/02-procesos.md`](../vistas/02-procesos.md) ([`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)) — Recorre la compra sin sesión en `Aplicación web`, la generación y persistencia de boletas en `API de taquilla` + `PostgreSQL` y la entrega por `Servicio de mensajería`.
- **Vista de Desarrollo:** [`../vistas/03-desarrollo.md`](../vistas/03-desarrollo.md) ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) — Define `EmitirYEntregarBoletasPort`, `EmitirYEntregarBoletas`, los puertos `GeneradorCodigoSeguro` y `GeneradorQR`, y los adaptadores `GeneradorCodigoCSPRNG` (`secrets`) y `GeneradorQRLibreria` (`qrcode`).
- **Vista Física / Despliegue:** [`../vistas/04-fisica.md`](../vistas/04-fisica.md) ([`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)) — Ubica la entrega directa al `Navegador de Usuario` desde `API de taquilla` (`Host local / servidor`), la persistencia con `UNIQUE(codigo)` y `pago_id` anulable en `taquilla-ucaldas-postgres` y el envío mediante `Servicio de mensajería`.
- **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1)):**
  - **Principal (`EAC-05`, `EAC-06`):** [`ESC-04`](../diagramas/secuencias/cu08-emitir-entregar-boletas.puml) (`CU-08`: generación CSPRNG ≥ 128 bits, renderizado `CodigoQR`, persistencia `UNIQUE(codigo)` y entrega directa en pantalla + mensajería).
  - **Relacionados:** [`ESC-01`](../diagramas/secuencias/cu04-crear-reserva.puml) (`CU-04`: identificación sin contraseña por `documento`, `correo` y `celular`), [`ESC-02`](../diagramas/secuencias/cu06-procesar-pago.puml) (`CU-06`: compra sin cuentas y respuesta inmediata con `CodigoQR` tras `COMMIT`) y [`ESC-03`](../diagramas/secuencias/cu07-confirmacion-tardia.puml) (`CU-07`: emisión QR post-*commit* y entrega por mensajería tras aprobación tardía válida).
