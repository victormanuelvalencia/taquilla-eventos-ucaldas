# Tareas: 004 crear-reserva

> **Referencia:** Descomposición de [`specs/004-crear-reserva/spec.md`](spec.md) y [`specs/004-crear-reserva/plan.md`](plan.md) para el issue padre **`#21` (`[CU-04] Crear reserva temporal de boletas`)** en la **Iteración 1** (`6.00 h` totales en **6 tareas atómicas `<= 4.00 h`**, máximo `1.50 h`). Se construye sobre la base establecida en `CU-01` a `CU-03`, ordenada de adentro hacia afuera *(la integración del SIA y los descuentos institucionales pertenecen exclusivamente a `CU-05`)*.

- [X] CU-04-T01 Implementar entidades e invariantes de comprador y reserva temporal en el dominio
      Issue padre: #21 | Sub-issue: #47 | Iteración: 1 | Estimación: 1.00 h | Responsable planeado: `@JuaanJoH` (ejecutado por redistribución: `@MaritaCostilla`) | PR: #107 (`3b1423a`)
      Archivos: `src/backend/src/core/domain/__init__.py`, `src/backend/src/core/domain/excepciones.py`, `src/backend/src/core/domain/comprador.py`, `src/backend/src/core/domain/reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21
      Depende de: ninguna *(requiere base de dominio de `CU-01-T01` y `CU-03-T01`)*
      Alcance y calidad: Modela en Python 3.12+ stdlib pura (0 dependencias externas ni llamadas a reloj del sistema) `Comprador` (validación sin contraseña: `documento` numérico de 5 a 12 dígitos mediante `validar_documento()`, `correo` con formato válido `@` y dominio, `celular` numérico de 7 a 15 dígitos, y verificación de consistencia frente a datos previos), `EstadoReserva` (`vigente`, `confirmada`, `vencida`, `anulada`) y `Reserva` (`1 <= cantidad <= 4`, vigencia exacta de 10 minutos, `esta_vigente(ahora)` y `puede_iniciar_pago(ahora, evento)`), además de las excepciones puras de dominio para manejo controlado de errores.

- [X] CU-04-T02 Definir puertos de reserva/transacciones e implementar caso de uso `CrearReserva`
      Issue padre: #21 | Sub-issue: #48 | Iteración: 1 | Estimación: 1.00 h | Responsable: `@JuaanJoH` | PR: #111 (`f71d87a`)
      Archivos: `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/crear_reserva_port.py`, `src/backend/src/core/ports/out/__init__.py`, `src/backend/src/core/ports/out/gestor_transacciones.py`, `src/backend/src/core/ports/out/repositorio_eventos.py`, `src/backend/src/core/ports/out/repositorio_reservas.py`, `src/backend/src/core/ports/out/repositorio_boletas.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/crear_reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-04-T01 *(requiere puertos base de `CU-03-T02`)*
      Alcance y calidad: Define `CrearReservaPort` (`CrearReservaComando` y `ReservaCreada` sin `aforo` total), `GestorTransacciones` (`typing.Protocol` con `bloquear_comprador_evento`), y extiende `RepositorioEventos`, `RepositorioReservas` y `RepositorioBoletas`. Implementa `CrearReserva` siguiendo el orden transaccional estricto de `ADR-002` (bloqueo `(evento_id, documento)`, consistencia de `Comprador`, bloqueo de `Localidad`, validación `esta_abierto_para_ventas(ahora)`, cupo disponible, tope acumulado `<= 4` excluyendo reservas vencidas o anuladas, y cálculo de tarifa base `precio_cop * cantidad`), dejando preparada la frontera transaccional para que `CU-05` acople `ConsultarDescuentoSIAPort`.

- [X] CU-04-T03 Crear migración de restricciones e implementar `GestorTransaccionesPostgres` y repositorios transaccionales
      Issue padre: #21 | Sub-issue: #51 | Iteración: 1 | Estimación: 1.50 h | Responsable: `@JuaanJoH` | PR: #112 (`ac1ee2c`, `a6f2791`)
      Archivos: `src/backend/db/migrations/003_cu04_compradores_indices.sql`, `src/backend/src/adapters/out/persistence/__init__.py`, `src/backend/src/adapters/out/persistence/conexion.py`, `src/backend/src/adapters/out/persistence/gestor_transacciones_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_eventos_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `src/backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 16, 22, 23, 24, 25
      Depende de: CU-04-T02 *(requiere migración y repositorios base de `CU-03-T03`)*
      Alcance y calidad: Agrega `003_cu04_compradores_indices.sql` con `CHECK` de `documento`/`celular`/`correo` en `compradores` e índices por `(evento_id, comprador_documento)` en `reservas` y `boletas`. Incorpora contexto transaccional en `conexion.py` e implementa `GestorTransaccionesPostgres` (`psycopg` v3, `READ COMMITTED`, `pg_advisory_xact_lock` determinista sobre `(evento_id, documento)`). Extiende los repositorios PostgreSQL con SQL parametrizado para bloquear `localidades` (`SELECT ... FOR UPDATE`), registrar/bloquear `compradores` (`ON CONFLICT DO NOTHING` + `FOR UPDATE`), evaluar `expira_en > %s` con `ahora` de `Reloj` (nunca `NOW()`) y persistir reservas garantizando `0%` de sobreventa (`EAC-01`).

- [X] CU-04-T04 Exponer creación de reservas en `AdaptadorWebComprador`, ensamblar `bootstrap.py` y ampliar datos demo
      Issue padre: #21 | Sub-issue: #52 | Iteración: 1 | Estimación: 0.75 h | Responsable: `@JuaanJoH` (apoyo rebase: `@MaritaCostilla`) | PR: #113 (`7936a80`, `4c350a8`)
      Archivos: `src/backend/src/adapters/in_/http/esquemas_comprador.py`, `src/backend/src/adapters/in_/http/errores_http.py`, `src/backend/src/adapters/in_/http/adaptador_web_comprador.py`, `src/backend/src/config/bootstrap.py`, `src/scripts/datos_demo.py`, `src/scripts/validar_concurrencia_reservas.py`, `README.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-04-T03 *(requiere `AdaptadorWebComprador` y `RelojControlable` de `CU-03-T05`)*
      Alcance y calidad: Añade `POST /api/comprador/reservas` (público sin contraseña) en `AdaptadorWebComprador` con DTOs Pydantic, formateo temporal `America/Bogota`, omisión de `aforo` total y mapeo de excepciones de dominio a códigos HTTP (`400`/`422`, `404`, `409`). Conecta `GestorTransaccionesPostgres` y `CrearReserva` en `bootstrap.py`, amplía `src/scripts/datos_demo.py` (localidades de pago y `0 COP`, compradores con reservas/boletas previas, reservas vencidas y anuladas) y crea `src/scripts/validar_concurrencia_reservas.py` (`ADR-002` línea 34) junto con instrucciones en `README.md`.

- [X] CU-04-T05 Implementar flujo de reserva sin contraseña en el `Módulo Web Comprador`
      Issue padre: #21 | Sub-issue: #53 | Iteración: 1 | Estimación: 1.00 h | Responsable planeado: `@JuaanJoH` (ejecutado por redistribución: `@MaritaCostilla`) | PR: #146 (`e514a43`)
      Archivos: `src/frontend/src/api/comprador.ts`, `src/frontend/src/modules/comprador/store.ts`, `src/frontend/src/modules/comprador/components/ReservaForm.vue`, `src/frontend/src/modules/comprador/components/ReservaConfirmadaPanel.vue`, `src/frontend/src/modules/comprador/views/EventoPublicoDetalleView.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 16, 17, 18, 19, 20, 21, 24, 25
      Depende de: CU-04-T04 *(requiere vistas de cartelera de `CU-03-T06`)*
      Alcance y calidad: Añade el cliente OpenAPI tipado `crearReserva` y extiende el store `Pinia` y `EventoPublicoDetalleView.vue` con `ReservaForm.vue` (localidad única, cantidad `1..4`, campos `documento`, `correo` y `celular` sin contraseña, validación básica en cliente sin duplicar reglas autoritativas y visualización clara de errores HTTP) y `ReservaConfirmadaPanel.vue` (identificador de reserva, monto total en COP y vigencia de 10 minutos, refrescando cupos tras reservar o al avanzar el tiempo en `DemoRelojBar.vue`).

- [X] CU-04-T06 Ejecutar validación funcional, de concurrencia (`EAC-01`) y temporal (`EAC-03`) de `CU-04`
      Issue padre: #21 | Sub-issue: #54 | Iteración: 1 | Estimación: 0.75 h | Responsable planeado: `@JuaanJoH` (ejecutado por redistribución: `@MaritaCostilla`) | PR: #147 (`73ee822`)
      Archivos: `specs/004-crear-reserva/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25
      Depende de: CU-04-T05
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 25 de `spec.md`) en el `Módulo Web Comprador` y vía OpenAPI con `src/scripts/datos_demo.py` y `RELOJ_MODO=controlable`, corre `src/scripts/validar_concurrencia_reservas.py` comprobando `0%` de sobreventa en 10 peticiones simultáneas sobre 2 cupos y respeto al tope acumulado de 4 boletas del mismo comprador (`EAC-01`), mide validación temporal en `< 2 min` sin esperas reales (`EAC-03`) y respuestas locales `< 2 s` (`EAC-06`), verifica regla de dependencia y calidad estática (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), valida Clean Code, SOLID y ADRs aplicados, y registra todas las evidencias en `validacion.md`.
