# Tareas: 004 crear-reserva

> **Referencia:** Descomposición de [`specs/004-crear-reserva/spec.md`](spec.md) y [`specs/004-crear-reserva/plan.md`](plan.md). Se construye sobre la base modular de dominio, persistencia, reloj y módulo comprador establecida en `CU-01` a `CU-03`, organizada en 7 tareas de 2 a 4 horas ordenadas de adentro hacia afuera.

- [ ] CU-04-T01 Implementar entidades e invariantes de comprador, descuento SIA y reserva en el dominio
      Estimación: 3 h
      Archivos: `backend/src/core/domain/__init__.py`, `backend/src/core/domain/excepciones.py`, `backend/src/core/domain/comprador.py`, `backend/src/core/domain/estado_vinculacion_sia.py`, `backend/src/core/domain/reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27
      Depende de: ninguna *(requiere base de dominio de `CU-01-T01` y `CU-03-T01`)*
      Alcance y calidad: Modela en Python 3.12+ stdlib pura (0 dependencias externas ni llamadas a reloj del sistema) `Comprador` (validación sin contraseña: `documento` numérico de 5 a 12 dígitos, `correo` con formato válido `@` y dominio, `celular` numérico de 7 a 15 dígitos, y verificación de consistencia frente a datos previos), `EstadoVinculacionSIA` (50% estudiante o ambos sin acumular, 30% egresado, 0% público general; cálculo sobre 1 boleta cuando `precio_cop > 0` con redondeo bancario `ROUND_HALF_EVEN` al entero par más cercano en COP), `EstadoReserva` (`vigente`, `confirmada`, `vencida`, `anulada`) y `Reserva` (`1 <= cantidad <= 4`, vigencia exacta de 10 minutos, `esta_vigente(ahora)` y `puede_iniciar_pago(ahora, evento)`), además de las excepciones puras de dominio para manejo controlado de errores.

- [ ] CU-04-T02 Definir puertos de reserva/SIA/transacciones e implementar casos de uso `ConsultarDescuentoSIA` y `CrearReserva`
      Estimación: 3 h
      Archivos: `backend/src/core/ports/in_/__init__.py`, `backend/src/core/ports/in_/consultar_descuento_sia_port.py`, `backend/src/core/ports/in_/crear_reserva_port.py`, `backend/src/core/ports/out/__init__.py`, `backend/src/core/ports/out/gestor_transacciones.py`, `backend/src/core/ports/out/servicio_sia.py`, `backend/src/core/ports/out/repositorio_eventos.py`, `backend/src/core/ports/out/repositorio_reservas.py`, `backend/src/core/ports/out/repositorio_boletas.py`, `backend/src/core/application/__init__.py`, `backend/src/core/application/consultar_descuento_sia.py`, `backend/src/core/application/crear_reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31
      Depende de: CU-04-T01 *(requiere puertos base de `CU-03-T02`)*
      Alcance y calidad: Define `ConsultarDescuentoSIAPort` (`CU-05`), `CrearReservaPort` (`CU-04` con `CrearReservaComando` y `ReservaCreada` con `advertencia_sia` y sin `aforo` total), `GestorTransacciones` y `ServicioSIA` (`typing.Protocol`, incluyendo `ServicioSIAError`), y extiende `RepositorioEventos`, `RepositorioReservas` y `RepositorioBoletas`. Implementa `ConsultarDescuentoSIA` (respaldo a tarifa público general 0% con `advertencia_sia` explícita ante `ServicioSIAError` y no consumo en `0 COP`) y `CrearReserva` siguiendo el orden transaccional estricto de `ADR-002` (bloqueo `(evento_id, documento)`, consistencia de `Comprador`, bloqueo de `Localidad`, validación `esta_abierto_para_ventas(ahora)`, cupo disponible, tope acumulado `<= 4` y beneficio SIA único por evento excluyendo reservas vencidas o anuladas).

- [ ] CU-04-T03 Crear migración de restricciones e implementar `GestorTransaccionesPostgres` y repositorios transaccionales
      Estimación: 4 h
      Archivos: `backend/db/migrations/003_cu04_compradores_indices.sql`, `backend/src/adapters/out/persistence/__init__.py`, `backend/src/adapters/out/persistence/conexion.py`, `backend/src/adapters/out/persistence/gestor_transacciones_postgres.py`, `backend/src/adapters/out/persistence/repositorio_eventos_postgres.py`, `backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`
      Escenarios: 1, 6, 7, 8, 9, 10, 11, 14, 15, 16, 17, 18, 19, 20, 21, 28, 29, 30, 31
      Depende de: CU-04-T02 *(requiere migración y repositorios base de `CU-03-T03`)*
      Alcance y calidad: Agrega `003_cu04_compradores_indices.sql` con `CHECK` de `documento`/`celular`/`correo` en `compradores` e índices por `(evento_id, comprador_documento)` en `reservas` y `boletas`. Incorpora contexto transaccional en `conexion.py` e implementa `GestorTransaccionesPostgres` (`psycopg` v3, `READ COMMITTED`, `pg_advisory_xact_lock` determinista sobre `(evento_id, documento)`). Extiende los repositorios PostgreSQL con SQL parametrizado para bloquear `localidades` (`SELECT ... FOR UPDATE`), registrar/bloquear `compradores` (`ON CONFLICT DO NOTHING` + `FOR UPDATE`), evaluar `expira_en > %s` con `ahora` de `Reloj` (nunca `NOW()`) y persistir reservas garantizando `0%` de sobreventa (`EAC-01`).

- [ ] CU-04-T04 Implementar adaptador `SIASimulado` y variables de configuración del proveedor SIA
      Estimación: 2 h
      Archivos: `backend/src/adapters/out/sia/__init__.py`, `backend/src/adapters/out/sia/sia_simulado.py`, `.env.example`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 27, 29, 31
      Depende de: CU-04-T02
      Alcance y calidad: Implementa `SIASimulado` (`ServicioSIA`) con registro configurable de estudiantes, egresados y usuarios con doble condición (retornando no vinculado para público general y soportando bandera `SIA_SIMULAR_FALLA` para demostrar falla técnica con lanzamiento de `ServicioSIAError` sin modificar el núcleo). Documenta `SIA_PROVEEDOR=simulado` y `SIA_SIMULAR_FALLA=false` en `.env.example` (`ADR-004`).

- [ ] CU-04-T05 Exponer creación de reservas en `AdaptadorWebComprador`, ensamblar `bootstrap.py` y ampliar datos demo
      Estimación: 3 h
      Archivos: `backend/src/adapters/in_/http/esquemas_comprador.py`, `backend/src/adapters/in_/http/errores_http.py`, `backend/src/adapters/in_/http/adaptador_web_comprador.py`, `backend/src/config/bootstrap.py`, `scripts/datos_demo.py`, `scripts/validar_concurrencia_reservas.py`, `README.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31
      Depende de: CU-04-T03, CU-04-T04 *(requiere `AdaptadorWebComprador` y `RelojControlable` de `CU-03-T05`)*
      Alcance y calidad: Añade `POST /api/comprador/reservas` (público sin contraseña) en `AdaptadorWebComprador` con DTOs Pydantic (incluyendo `advertencia_sia` opcional), formateo temporal `America/Bogota`, omisión de `aforo` total y mapeo de excepciones de dominio a códigos HTTP (`400`/`422`, `404`, `409`). Conecta `SIASimulado`, `GestorTransaccionesPostgres`, `ConsultarDescuentoSIA` y `CrearReserva` en `bootstrap.py`, amplía `scripts/datos_demo.py` (estudiantes, egresados, doble vinculación, precios `0 COP` y `10002 COP`, reservas previas) y crea `scripts/validar_concurrencia_reservas.py` (`ADR-002` línea 34) junto con instrucciones en `README.md`.

- [ ] CU-04-T06 Implementar flujo de reserva sin contraseña en el `Módulo Web Comprador`
      Estimación: 4 h
      Archivos: `frontend/src/api/comprador.ts`, `frontend/src/modules/comprador/store.ts`, `frontend/src/modules/comprador/components/ReservaForm.vue`, `frontend/src/modules/comprador/components/ReservaConfirmadaPanel.vue`, `frontend/src/modules/comprador/views/EventoPublicoDetalleView.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 21, 22, 23, 24, 25, 26, 27, 30, 31
      Depende de: CU-04-T05 *(requiere vistas de cartelera de `CU-03-T06`)*
      Alcance y calidad: Añade el cliente OpenAPI tipado `crearReserva` y extiende el store `Pinia` y `EventoPublicoDetalleView.vue` con `ReservaForm.vue` (localidad única, cantidad `1..4`, campos `documento`, `correo` y `celular` sin contraseña, validación básica en cliente sin duplicar reglas autoritativas y visualización clara de errores HTTP) y `ReservaConfirmadaPanel.vue` (identificador de reserva, monto total en COP, descuento SIA aplicado o advertencia explícita si falló el SIA, y vigencia de 10 minutos, refrescando cupos tras reservar o al avanzar el tiempo en `DemoRelojBar.vue`).

- [ ] CU-04-T07 Ejecutar validación funcional, de concurrencia (`EAC-01`) y temporal (`EAC-03`) de `CU-04`
      Estimación: 3 h
      Archivos: `specs/004-crear-reserva/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31
      Depende de: CU-04-T06
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 31 de `spec.md`) en el `Módulo Web Comprador` y vía OpenAPI con `scripts/datos_demo.py`, `RELOJ_MODO=controlable` y `SIA_SIMULAR_FALLA`, corre `scripts/validar_concurrencia_reservas.py` comprobando `0%` de sobreventa en 10 peticiones simultáneas sobre 2 cupos y respeto al tope/descuento SIA del mismo comprador (`EAC-01`), mide validación temporal en `< 2 min` sin esperas reales (`EAC-03`) y respuestas locales `< 2 s` (`EAC-06`), verifica regla de dependencia y calidad estática (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), valida Clean Code, SOLID y ADRs aplicados, y registra todas las evidencias en `validacion.md`.
