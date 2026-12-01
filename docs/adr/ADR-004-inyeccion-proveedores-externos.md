# ADR-004: Inyección por configuración de PasarelaPago, ServicioMensajeria y ServicioSIA

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** OB-03, RT-02, RT-07, PA-05, EAC-02, SUP-01, SUP-02, CU-05, CU-06, CU-07, CU-08, CU-10

## Contexto

La universidad necesita poder sustituir la pasarela de pago o el servicio de mensajería en el futuro sin reescribir el núcleo (`OB-03`, `RT-02`), demostrando en el historial de Git **0 archivos modificados dentro del núcleo** al intercambiar implementaciones (`EAC-02`). Además, el sistema integra un SIA simulado (`SUP-01`) y al menos dos implementaciones intercambiables de pasarela de pago y de servicio de mensajería (`SUP-02`, `RT-07`).

## Opciones consideradas

| Criterio (Driver) | Opción 1: *Composition Root* dirigido por variables de entorno | Opción 2: Condicionales `if/else` dentro de casos de uso | Opción 3: Carga dinámica de plugins externos en caliente |
|---|---|---|---|
| **0 cambios en el núcleo (`RT-02`, `EAC-02`)** | Cumple al 100%: el cambio ocurre solo en `.env` y en el registro de adaptadores de `backend/src/config/`. | Falla `RT-02`: requiere editar casos de uso del núcleo al añadir un proveedor. | Cumple, pero añade complejidad operativa innecesaria. |
| **Contratos agnósticos (`PA-05`)** | Cada puerto define tipos propios del dominio (`SolicitudCobro`, `ResultadoPago`, `MensajeNotificacion`, `EstadoVinculacionSIA`). | Tiende a filtrar SDKs y códigos de error específicos del proveedor al núcleo. | Requiere versionado de ABI/contratos complejos. |
| **Simplicidad y demostrabilidad (`RN-02`, `RT-07`)** | Alta: basta cambiar `PASARELA_PAGO=simulada_b` o `MENSAJERIA_PROVEEDOR=archivo` y reiniciar para demostrar el intercambio. | Media, pero viola la restricción principal. | Baja: alto riesgo de sobrecarga de alcance (`RI-04`). |

## Decisión

Se implementa un **Composition Root** en `backend/src/config/bootstrap.py` que ensambla los adaptadores concretos a partir de variables de entorno:

- **Puerto `PasarelaPago` (`PASARELA_PAGO` = `simulada_a` | `simulada_b`):**
  - Operaciones del puerto (`backend/src/core/ports/out/pasarela_pago.py`): `iniciar_pago(solicitud: SolicitudCobro) -> ResultadoPago`, `consultar_estado(referencia_externa: str) -> ResultadoPago`, `solicitar_reembolso(...)`, `nombre_proveedor() -> str` y excepción de puerto `PasarelaPagoError` para fallas técnicas o *timeouts*. Tanto los comandos del núcleo como `SolicitudCobro` transportan exclusivamente datos puros del dominio sin parámetros de simulación (cumpliendo el Principio de Inversión de Dependencias).
  - Implementaciones iniciales en `backend/src/adapters/out/payments/`: `PasarelaSimuladaA` (por ejemplo, *WompiMock* con estados configurables `aprobado`, `rechazado`, `pendiente`, falla técnica y disparador de confirmación tardía) y `PasarelaSimuladaB` (por ejemplo, *PayUMock* con formato de referencia y mapeo internos distintos, demostrando la independencia del contrato), controladas por configuración externa (`PASARELA_PAGO`, `PASARELA_ESTADO_DEFECTO`, `PASARELA_SIMULAR_FALLA` y reglas del adaptador).
  - Para reembolsos en `CU-07` y `CU-10`, el registro de `Pago` guarda `proveedor_pasarela` y `referencia_externa`, permitiendo invocar el reembolso por la misma pasarela que originó el cobro.
- **Puerto `ServicioMensajeria` (`MENSAJERIA_PROVEEDOR` = `consola` | `archivo`):**
  - Operaciones del puerto (`backend/src/core/ports/out/servicio_mensajeria.py`): `enviar_boletas(...)`, `notificar_reembolso(...)`, `notificar_cancelacion_evento(...)`.
  - Implementaciones iniciales en `backend/src/adapters/out/messaging/`: `MensajeriaConsola` (registra las notificaciones formateadas en consola) y `MensajeriaArchivo` (escribe cada notificación en archivo de registro verificable para `validacion.md`), alineadas con `SUP-02` sin requerir servicios externos adicionales.
- **Puerto `ServicioSIA` (`SIA_PROVEEDOR` = `simulado`):**
  - Operación del puerto (`backend/src/core/ports/out/servicio_sia.py`): `consultar_vinculacion(documento: str) -> EstadoVinculacionSIA` (objeto de valor con `es_estudiante: bool` y `es_egresado: bool`) y excepción `ServicioSIAError` ante indisponibilidad técnica para aplicar tarifa de público general (`0%`) con advertencia explícita y preservación del derecho (`CU-05`).
  - Implementación inicial en `backend/src/adapters/out/sia/`: `SIASimulado` con bandera de configuración `SIA_SIMULAR_FALLA` (`false` | `true`) y datos cargados por `scripts/datos_demo.py` (`RT-07`, `SUP-01`).

## Consecuencias

- **Positivas:** Verifica de forma directa y auditable `RT-02` y `EAC-02` tanto en pasarela de pago como en mensajería; permite probar flujos completos sin depender de credenciales comerciales ni servidores SMTP externos (`SUP-02`).
- **Negativas / Trade-offs:** Cambiar de proveedor requiere reiniciar el servicio para releer la configuración (aceptable en tiempo de mantenimiento según `EAC-02`); el mapeo de reembolsos exige mantener registradas las pasarelas activas o históricas en el registro de adaptadores.
- **Verificación:** Escenario en `validacion.md` ejecutando una compra con `PASARELA_PAGO=simulada_a` y `MENSAJERIA_PROVEEDOR=consola`, cambiando únicamente las variables a `PASARELA_PAGO=simulada_b` y `MENSAJERIA_PROVEEDOR=archivo`, repitiendo la compra y confirmando en `git log` 0 cambios en `backend/src/core/` junto con `lint-imports` limpio.