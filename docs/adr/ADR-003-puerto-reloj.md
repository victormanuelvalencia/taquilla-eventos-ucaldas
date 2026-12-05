# ADR-003: Modelado del tiempo mediante el puerto Reloj (sistema y controlable)

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** OB-04, RT-05, RN-01, PA-03, EAC-03, SUP-05, CU-04, CU-06, CU-07, CU-09

## Contexto

Reglas críticas del negocio dependen del tiempo exacto: vigencia de 10 minutos por reserva (que corre aun con pago `pendiente`), liberación de cupos vencidos y cierre automático de reservas y pagos al llegar la hora de inicio del evento (`RN-01`). `RT-05` exige modelar el tiempo como un puerto `Reloj` con dos implementaciones (reloj del sistema y reloj controlable) y `EAC-03` exige demostrar todos los escenarios temporales en `validacion.md` en menos de 2 minutos sin esperas reales (`SUP-05`).

## Opciones consideradas

| Criterio (Driver) | Opción 1: Puerto `Reloj` inyectado + control por API/panel solo en modo demo | Opción 2: Pasar `fechaActual` como parámetro a cada caso de uso | Opción 3: Modificar el reloj del sistema operativo |
|---|---|---|---|
| **Cumplimiento de `RT-05` y `PA-01`** | Total: define explícitamente el puerto `Reloj` en el núcleo con dos adaptadores (`RelojSistema` y `RelojControlable`). | Parcial: ensucia las firmas de todos los casos de uso y delega el control del tiempo a los controladores web. | No cumple `RT-05` y acopla la validación al entorno del SO. |
| **Testabilidad determinista (`EAC-03`)** | Permite fijar o adelantar minutos en la demo web y en la validación escenario por escenario (`validacion.md`) en segundos. | Facilita pruebas unitarias, pero dificulta simular tiempo consistente en la interfaz web completa (`RT-06`). | Frágil, lento y riesgoso para certificados, logs y BD. |
| **Seguridad en operación normal** | El adaptador controlable y su ruta/widget de control se deshabilitan por completo si `RELOJ_MODO=sistema`. | Expone un parámetro manipulable si el adaptador HTTP lo recibe del cliente. | No aplica. |

## Decisión

Se define el puerto de salida `Reloj` en `src/backend/src/core/ports/out/reloj.py` con operación mínima `ahora() -> datetime` (en UTC consciente de zona horaria; PostgreSQL almacena `TIMESTAMPTZ` en UTC y la conversión desde/hacia `America/Bogota` ocurre únicamente en adaptadores HTTP y frontend):

1. **Dos implementaciones en `src/backend/src/adapters/out/clock/`:**
   - `RelojSistema`: retorna la hora real del servidor (`datetime.now(timezone.utc)`).
   - `RelojControlable`: mantiene un instante o desplazamiento (*offset*) ajustable en memoria (protegido con `threading.Lock`) e implementa además el protocolo local `ControlTiempoDemo` (`src/backend/src/adapters/in_/http/control_tiempo_demo.py`, fuera del núcleo) con métodos administrativos `fijar(fecha_hora)`, `avanzar_minutos(n)` y `restablecer()`.
2. **Selección por configuración:** La variable de entorno `RELOJ_MODO` (`sistema` | `controlable`) decide en el *Composition Root* (`bootstrap.py`) qué adaptador se inyecta. Ningún archivo del núcleo invoca `datetime.now()`, `datetime.utcnow()`, `time.time()`, `time.monotonic()` ni `NOW()` / `CURRENT_TIMESTAMP` en SQL para reglas de negocio. Los flujos administrativos de borradores y publicación (`CU-01` y `CU-02`) no consumen `Reloj`.
3. **Evaluación consistente de expiración (`CU-09`):**
   - Cada operación sensible al tiempo (`CU-03`, `CU-04` —junto con el estado evaluado recibido por `CU-05`—, `CU-06`, `CU-07`, `CU-09` y `CU-10`) compara contra `reloj.ahora()` (expiración *lazy* determinista).
   - Adicionalmente, `CU-09` (`LiberarReservasYCerrarVentas`) se ejecuta periódicamente mediante `PlanificadorExpiracion` (`src/backend/src/adapters/in_/scheduler/`) en modo `sistema` y automáticamente cada vez que el evaluador adelanta el `RelojControlable` desde `AdaptadorDemoReloj` (`/api/demo/reloj`, montado únicamente cuando `RELOJ_MODO=controlable`).

## Consecuencias

- **Positivas:** 100% de los escenarios temporales (`10 min`, pago `pendiente` vencido, confirmación tardía y cierre a la hora de inicio) se demuestran en menos de 2 minutos sin tocar el núcleo (`EAC-03`).
- **Negativas / Trade-offs:** Obliga a pasar el instante de `reloj.ahora()` como parámetro explícito a las consultas SQL del adaptador de persistencia en lugar de usar `NOW()` de PostgreSQL.
- **Verificación:** Revisión en PR y regla estática (`ruff` con `TID251` en `src/backend/pyproject.toml`) que prohíbe `datetime.now()`, `datetime.utcnow()`, `time.time()` y `time.monotonic()` dentro de `src/backend/src/core/`, junto con la ejecución completa de los escenarios temporales en `validacion.md` usando `RELOJ_MODO=controlable`.

## Vistas arquitectónicas afectadas

- **Contexto del Sistema:** [`../contexto.md`](../contexto.md) ([`../diagramas/contexto.puml`](../diagramas/contexto.puml)) — Introduce el actor condicional `Evaluador (Modo Demo)`, habilitado exclusivamente cuando `RELOJ_MODO=controlable`.
- **Vista Lógica:** [`../vistas/01-logica.md`](../vistas/01-logica.md) ([`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)) — Modela `fecha_hora_inicio` en `Evento` y `creada_en` / `expira_en` (`+10 min`) en `Reserva` evaluados frente al instante provisto por `Reloj`.
- **Vista de Procesos / Contenedores:** [`../vistas/02-procesos.md`](../vistas/02-procesos.md) ([`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)) — Describe la operación de `DemoRelojBar` en `Aplicación web` contra `/api/demo/reloj` en `API de taquilla`, la expiración *lazy* y la alternancia entre `PlanificadorExpiracion` (`sistema`) y `RelojControlable` (`controlable`).
- **Vista de Desarrollo:** [`../vistas/03-desarrollo.md`](../vistas/03-desarrollo.md) ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) — Muestra el puerto `Reloj`, los adaptadores `RelojSistema` y `RelojControlable`, el protocolo local `ControlTiempoDemo`, `AdaptadorDemoReloj`, `PlanificadorExpiracion`, su cableado en `bootstrap.py` y la regla estática `ruff TID251`.
- **Vista Física / Despliegue:** [`../vistas/04-fisica.md`](../vistas/04-fisica.md) ([`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)) — Especifica `RELOJ_MODO=sistema|controlable` en `.env` y la política `TZ=UTC` / `PGTZ=UTC` en `taquilla-ucaldas-postgres` con conversión `America/Bogota` solo en las fronteras.
- **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1)):**
  - **Principales (`EAC-03`):** [`ESC-01`](../diagramas/secuencias/cu04-crear-reserva.puml) (`CU-04`: cálculo de `expira_en = ahora_UTC + 10 min`, conteo *lazy* y cierre a `fecha_hora_inicio`) y [`ESC-05`](../diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) (`CU-09`: disparo vía `RelojControlable` vs. `PlanificadorExpiracion`, liberación de reservas vencidas y cierre automático de ventas).
  - **Relacionados:** [`ESC-02`](../diagramas/secuencias/cu06-procesar-pago.puml) (`CU-06`: validación de vigencia `ahora < expira_en` y apertura `ahora < fecha_hora_inicio`), [`ESC-03`](../diagramas/secuencias/cu07-confirmacion-tardia.puml) (`CU-07`: evaluación de vencimiento y cierre de ventas), [`ESC-04`](../diagramas/secuencias/cu08-emitir-entregar-boletas.puml) (`CU-08`: sello `emitida_en = reloj.ahora()`) y [`ESC-06`](../diagramas/secuencias/cu10-cancelar-evento.puml) (`CU-10`: registro de `actualizado_en = ahora` en reembolsos).
