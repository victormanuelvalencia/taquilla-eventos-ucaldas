# Tareas: 005 aplicar-descuento-sia

> **Referencia:** Descomposición de [`specs/005-aplicar-descuento-sia/spec.md`](spec.md) y [`specs/005-aplicar-descuento-sia/plan.md`](plan.md), organizada en 5 tareas de 2 a 3 horas ordenadas de adentro hacia afuera sobre la arquitectura hexagonal de `docs/vistas/03-desarrollo.puml` *(integra el dominio, puertos, caso de uso y adaptador SIA sobre la base de reserva temporal creada en `CU-04`, sin duplicar tareas)*.

- [ ] CU-05-T01 Implementar objeto de valor `EstadoVinculacionSIA` y redondeo bancario del descuento en el dominio
      Estimación: 2 h
      Archivos: `backend/src/core/domain/__init__.py`, `backend/src/core/domain/estado_vinculacion_sia.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16, 19
      Depende de: ninguna *(reutiliza `Comprador.validar_documento()` y excepciones base de `CU-04-T01`)*
      Alcance y calidad: Implementa en Python 3.12+ stdlib pura (0 dependencias externas) el objeto de valor `EstadoVinculacionSIA` (`es_estudiante`, `es_egresado`, `porcentaje_descuento()` con `50%` estudiante o ambos sin acumular, `30%` egresado y `0%` público general) y `calcular_descuento_una_boleta(precio_cop)` aplicando descuento sobre `1` boleta únicamente cuando `precio_cop > 0` con `Decimal` y redondeo bancario al entero par más cercano (`ROUND_HALF_EVEN`), apoyándose en la validación de documento obligatorio de `Comprador` sin duplicar reglas.

- [ ] CU-05-T02 Definir `ServicioSIA` y `ConsultarDescuentoSIAPort`, implementar `ConsultarDescuentoSIA` e integrarlo en `CrearReserva`
      Estimación: 3 h
      Archivos: `backend/src/core/ports/in_/__init__.py`, `backend/src/core/ports/in_/consultar_descuento_sia_port.py`, `backend/src/core/ports/in_/crear_reserva_port.py`, `backend/src/core/ports/out/__init__.py`, `backend/src/core/ports/out/servicio_sia.py`, `backend/src/core/ports/out/repositorio_reservas.py`, `backend/src/core/ports/out/repositorio_boletas.py`, `backend/src/core/application/__init__.py`, `backend/src/core/application/consultar_descuento_sia.py`, `backend/src/core/application/crear_reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21
      Depende de: CU-05-T01 *(requiere `CrearReserva` y repositorios de `CU-04-T02`)*
      Alcance y calidad: Define `ServicioSIA` (`consultar_vinculacion` y `ServicioSIAError`) y `ConsultarDescuentoSIAPort` (`ResultadoDescuentoSIA` con `porcentaje_descuento_sia`, `descuento_cop`, `monto_total_cop`, `aplico_descuento_sia` y `advertencia_sia`), amplía `ReservaCreada` con `advertencia_sia` y extiende `RepositorioReservas` y `RepositorioBoletas` con los métodos de ocupación del beneficio SIA (`existe_reserva_con_descuento_sia_activa_o_confirmada` y `existe_boleta_con_descuento_sia`). Implementa `ConsultarDescuentoSIA` validando formato de documento previo a la consulta externa, respetando localidades de `0 COP` y ocupación previa, y manejando `ServicioSIAError` con respaldo a `0%`, `advertencia_sia` explícita y `aplico_descuento_sia = False`. Acopla `ConsultarDescuentoSIAPort` dentro de la transacción con bloqueo `(evento_id, documento)` en `CrearReserva` (`ADR-002`), evaluando reservas `vigente` (`expira_en > ahora`), `confirmada` y boletas pagadas con descuento SIA (excluyendo `vencida` y `anulada`) y fijando los valores en la `Reserva` sin recálculo posterior.

- [ ] CU-05-T03 Implementar `SIASimulado`, consultas SQL de ocupación SIA, composición y datos demo SIA
      Estimación: 3 h
      Archivos: `backend/src/adapters/out/sia/__init__.py`, `backend/src/adapters/out/sia/sia_simulado.py`, `backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`, `backend/src/config/bootstrap.py`, `scripts/datos_demo.py`, `scripts/validar_concurrencia_reservas.py`, `.env.example`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 20, 21
      Depende de: CU-05-T02 *(requiere repositorios base de `CU-04-T03` y composición base de `CU-04-T04`)*
      Alcance y calidad: Implementa `SIASimulado` (`ServicioSIA`, `SIA_PROVEEDOR=simulado`) con soporte configurable de estudiantes, egresados, doble condición, no vinculados y simulación de falla/recuperación técnica (`SIA_SIMULAR_FALLA`, lanzando `ServicioSIAError`) sin modificar el núcleo (`ADR-004`). Implementa en `RepositorioReservasPostgres` y `RepositorioBoletasPostgres` las consultas SQL parametrizadas de ocupación SIA usando `ahora` del puerto `Reloj` (`expira_en > %s`). Ensambla `SIASimulado` y `ConsultarDescuentoSIA` en `bootstrap.py`, documenta las variables SIA en `.env.example`, carga en `scripts/datos_demo.py` los perfiles SIA (`1053800101`, `1053800102`, `1053800103`) y localidades con precios `10001`, `10002`, `10003` COP, y añade la verificación concurrente de unicidad SIA en `scripts/validar_concurrencia_reservas.py` (`EAC-01`).

- [ ] CU-05-T04 Exponer detalle de descuento y advertencia SIA en `AdaptadorWebComprador` y `Módulo Web Comprador`
      Estimación: 2 h
      Archivos: `backend/src/adapters/in_/http/esquemas_comprador.py`, `backend/src/adapters/in_/http/adaptador_web_comprador.py`, `frontend/src/api/comprador.ts`, `frontend/src/modules/comprador/store.ts`, `frontend/src/modules/comprador/components/ReservaConfirmadaPanel.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21
      Depende de: CU-05-T03 *(requiere flujo web de reserva de `CU-04-T04` y `CU-04-T05`)*
      Alcance y calidad: Extiende `ReservaCreadaDTO` en `AdaptadorWebComprador` para exponer `porcentaje_descuento_sia`, `aplico_descuento_sia`, `monto_total_cop` y `advertencia_sia` opcional, manteniendo el acceso público sin contraseña y respuestas locales `< 2 s` (`EAC-06`), sin duplicar cálculo de tarifas en HTTP ni frontend. Actualiza `comprador.ts`, `store.ts` y `ReservaConfirmadaPanel.vue` para mostrar el descuento aplicado en 1 boleta o la advertencia explícita cuando falle la consulta al SIA.

- [ ] CU-05-T05 Ejecutar validación funcional, de concurrencia (`EAC-01`) y arquitectónica de `CU-05`
      Estimación: 2 h
      Archivos: `specs/005-aplicar-descuento-sia/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21
      Depende de: CU-05-T04
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 21 de `spec.md`) con `scripts/datos_demo.py`, `RELOJ_MODO=controlable` y `SIA_SIMULAR_FALLA`, verificando tarifas 50%/30%/50% sin acumular/0%, redondeo bancario en `10001` y `10003 COP`, preservación tras `0 COP`, bloqueo por vigente/confirmada, liberación por vencimiento de 10 minutos o anulación, independencia entre eventos, inmutabilidad ante cambio posterior en SIA, falla técnica con advertencia explícita y recuperación posterior, rechazo por documento inválido, unicidad SIA concurrente (`EAC-01`) y tiempo local `< 2 s` (`EAC-06`). Verifica calidad estática y regla de dependencia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), Clean Code, SOLID y ADRs aplicados, registrando evidencias en `validacion.md`.
