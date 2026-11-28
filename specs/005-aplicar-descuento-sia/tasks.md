# Tareas: 005 aplicar-descuento-sia

> **Referencia:** Descomposición de [`specs/005-aplicar-descuento-sia/spec.md`](spec.md) y [`specs/005-aplicar-descuento-sia/plan.md`](plan.md), organizada en 5 tareas de 2 a 3 horas ordenadas de adentro hacia afuera sobre la arquitectura hexagonal de `docs/vistas/03-desarrollo.puml`.

- [ ] CU-05-T01 Implementar dominio de vinculación SIA, redondeo bancario y validación de documento
      Estimación: 2 h
      Archivos: `backend/src/core/domain/__init__.py`, `backend/src/core/domain/excepciones.py`, `backend/src/core/domain/comprador.py`, `backend/src/core/domain/estado_vinculacion_sia.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16, 19
      Depende de: ninguna *(se coordina sobre el modelo base de dominio de `CU-04-T01`)*
      Alcance y calidad: Implementa en Python 3.12+ stdlib pura (0 dependencias externas) el objeto de valor `EstadoVinculacionSIA` (`es_estudiante`, `es_egresado`, `porcentaje_descuento()` con `50%` estudiante o ambos sin acumular, `30%` egresado y `0%` público general) y `calcular_descuento_una_boleta(precio_cop)` aplicando descuento sobre `1` boleta únicamente cuando `precio_cop > 0` con `Decimal` y redondeo bancario al entero par más cercano (`ROUND_HALF_EVEN`). Reutiliza la validación de documento obligatorio numérico de `5` a `12` dígitos y las excepciones puras de dominio en `Comprador` sin duplicar reglas.

- [ ] CU-05-T02 Definir puertos de SIA/descuento e implementar `ConsultarDescuentoSIA` e integración en `CrearReserva`
      Estimación: 3 h
      Archivos: `backend/src/core/ports/in_/__init__.py`, `backend/src/core/ports/in_/consultar_descuento_sia_port.py`, `backend/src/core/ports/in_/crear_reserva_port.py`, `backend/src/core/ports/out/__init__.py`, `backend/src/core/ports/out/servicio_sia.py`, `backend/src/core/application/__init__.py`, `backend/src/core/application/consultar_descuento_sia.py`, `backend/src/core/application/crear_reserva.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-05-T01 *(requiere puertos de persistencia y transacción de `CU-04-T02`)*
      Alcance y calidad: Define `ServicioSIA` (`consultar_vinculacion` y `ServicioSIAError`) y `ConsultarDescuentoSIAPort` (`ResultadoDescuentoSIA` con `porcentaje_descuento_sia`, `descuento_cop`, `monto_total_cop`, `aplico_descuento_sia` y `advertencia_sia`), ampliando `ReservaCreada` con `advertencia_sia`. Implementa `ConsultarDescuentoSIA` validando formato de documento previo a la consulta externa, respetando localidades de `0 COP` y ocupación previa sin repetir descuento, y manejando `ServicioSIAError` con respaldo a `0%`, `advertencia_sia` explícita y `aplico_descuento_sia = False`. Conecta `ConsultarDescuentoSIAPort` dentro de la transacción con bloqueo `(evento_id, documento)` en `CrearReserva` (`ADR-002`), evaluando reservas `vigente` (`expira_en > ahora`), `confirmada` y boletas pagadas con descuento SIA (excluyendo `vencida` y `anulada`) y fijando los valores en la `Reserva` sin recálculo posterior.

- [ ] CU-05-T03 Implementar `SIASimulado`, consultas de ocupación en PostgreSQL, composición y datos demo
      Estimación: 2 h
      Archivos: `backend/src/adapters/out/sia/__init__.py`, `backend/src/adapters/out/sia/sia_simulado.py`, `backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`, `backend/src/adapters/out/persistence/repositorio_boletas_postgres.py`, `backend/src/config/bootstrap.py`, `scripts/datos_demo.py`, `.env.example`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 20
      Depende de: CU-05-T02 *(requiere repositorios base de `CU-04-T03`)*
      Alcance y calidad: Implementa `SIASimulado` (`ServicioSIA`, `SIA_PROVEEDOR=simulado`) con soporte configurable de estudiantes, egresados, doble condición, no vinculados y simulación de falla/recuperación técnica (`ServicioSIAError`) sin modificar el núcleo (`ADR-004`). Verifica en `RepositorioReservasPostgres` y `RepositorioBoletasPostgres` las consultas SQL parametrizadas de ocupación SIA usando `ahora` del puerto `Reloj` (`expira_en > %s`). Ensambla `SIASimulado` y `ConsultarDescuentoSIA` en `bootstrap.py` y carga en `scripts/datos_demo.py` los perfiles SIA y eventos con precios `0`, `10001`, `10002`, `10003`, `25000`, `30000`, `40000` y `45000 COP` más reservas vigentes, vencidas, anuladas y confirmadas.

- [ ] CU-05-T04 Exponer resultado y advertencia SIA en `AdaptadorWebComprador` y `Módulo Web Comprador`
      Estimación: 3 h
      Archivos: `backend/src/adapters/in_/http/esquemas_comprador.py`, `backend/src/adapters/in_/http/adaptador_web_comprador.py`, `frontend/src/api/comprador.ts`, `frontend/src/modules/comprador/store.ts`, `frontend/src/modules/comprador/components/ReservaConfirmadaPanel.vue`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-05-T03 *(requiere flujo web de reserva de `CU-04-T05` y `CU-04-T06`)*
      Alcance y calidad: Extiende `ReservaCreadaDTO` en `AdaptadorWebComprador` para exponer `porcentaje_descuento_sia`, `aplico_descuento_sia`, `monto_total_cop` y `advertencia_sia` opcional, manteniendo el acceso público sin contraseña y respuestas locales `< 2 s` (`EAC-06`), sin duplicar cálculo de tarifas en HTTP ni frontend. Actualiza `comprador.ts`, `store.ts` y `ReservaConfirmadaPanel.vue` para mostrar el descuento aplicado en 1 boleta o la advertencia explícita cuando falle la consulta al SIA.

- [ ] CU-05-T05 Ejecutar validación funcional y arquitectónica de `CU-05`
      Estimación: 2 h
      Archivos: `specs/005-aplicar-descuento-sia/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20
      Depende de: CU-05-T04
      Alcance y calidad: Ejecuta y documenta escenario por escenario (1 al 20 de `spec.md`) con `scripts/datos_demo.py` y `RELOJ_MODO=controlable`, verificando tarifas 50%/30%/50% sin acumular/0%, redondeo bancario en `10001` y `10003 COP`, preservación tras `0 COP`, bloqueo por vigente/confirmada, liberación por vencimiento de 10 minutos o anulación, independencia entre eventos, inmutabilidad ante cambio posterior en SIA, falla técnica con advertencia explícita y recuperación posterior, rechazo por documento inválido y tiempo local `< 2 s` (`EAC-06`). Verifica calidad estática y regla de dependencia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`, `npm run build`), Clean Code, SOLID y ADRs aplicados, registrando evidencias en `validacion.md`.
