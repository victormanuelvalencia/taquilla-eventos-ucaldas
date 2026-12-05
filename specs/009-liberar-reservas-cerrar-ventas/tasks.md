# Tareas: 009 liberar-reservas-cerrar-ventas

> **Referencia:** Descomposición de [`specs/009-liberar-reservas-cerrar-ventas/spec.md`](spec.md) y [`specs/009-liberar-reservas-cerrar-ventas/plan.md`](plan.md) para el issue padre **`#26` (`[CU-09] Liberar reservas vencidas y cerrar ventas`)**. Organizada en **5 tareas** (≤ 4 h cada una, sin responsable asignado), ordenadas de adentro hacia afuera.

- [ ] CU-09-T01 Implementar transición `Reserva.marcar_vencida(ahora)` y consolidar cierre de ventas en el dominio
      Estimación: 0.30 h | Responsable: Sin asignar | Issue padre: #26
      Archivos: `backend/src/core/domain/reserva.py`, `backend/src/core/domain/evento.py`, `backend/src/core/domain/excepciones.py`
      Escenarios: 1, 2, 3, 4, 7
      Depende de: CU-04-T01
      Alcance y calidad: Añade `Reserva.marcar_vencida(ahora)` validando `estado == vigente` y `expira_en <= ahora` (respetando la vigencia de 10 minutos aun con pago `pendiente` según `RN-01` y `ADR-005`) y verifica `Evento.esta_abierto_para_ventas(ahora)` en Python 3.12+ stdlib pura sin reloj físico (`import-linter`, `ruff TID251`, `mypy --strict`).

- [ ] CU-09-T02 Definir `LiberarReservasYCerrarVentasPort`, extender `RepositorioReservas` e implementar caso de uso `LiberarReservasYCerrarVentas`
      Estimación: 1.0 h | Responsable: Sin asignar | Issue padre: #26
      Archivos: `backend/src/core/ports/in_/__init__.py`, `backend/src/core/ports/in_/liberar_reservas_cerrar_ventas_port.py`, `backend/src/core/ports/out/repositorio_reservas.py`, `backend/src/core/application/__init__.py`, `backend/src/core/application/liberar_reservas_cerrar_ventas.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 9, 10
      Depende de: CU-09-T01, CU-04-T02
      Alcance y calidad: Define `LiberarReservasYCerrarVentasPort` (`ResultadoExpiracionReservas`), añade `expirar_reservas_vencidas(ahora: datetime) -> int` en `RepositorioReservas` e implementa `LiberarReservasYCerrarVentas` obteniendo `ahora` exclusivamente desde `Reloj.ahora()` en UTC dentro de `GestorTransacciones` (`ADR-003`).

- [ ] CU-09-T03 Implementar expiración atómica con `FOR UPDATE SKIP LOCKED` en `RepositorioReservasPostgres`
      Estimación: 1.0 h | Responsable: Sin asignar | Issue padre: #26
      Archivos: `backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 10
      Depende de: CU-09-T02, CU-04-T03
      Alcance y calidad: Implementa `expirar_reservas_vencidas(ahora)` en `psycopg` v3 usando `SELECT id FROM reservas WHERE estado = 'vigente' AND expira_en <= %s FOR UPDATE SKIP LOCKED` y `UPDATE reservas SET estado = 'vencida' WHERE id = ANY(%s) AND estado = 'vigente'` (nunca `NOW()` de PostgreSQL), liberando cupo y beneficio SIA y dejando intactos los `Pago` `pendiente` para `CU-07` (`ADR-002`, `ADR-005`).

- [ ] CU-09-T04 Implementar `PlanificadorExpiracion`, enlazar `al_cambiar_tiempo` en `bootstrap.py` y sincronizar `DemoRelojBar` / datos demo
      Estimación: 0.45 h | Responsable: Sin asignar | Issue padre: #26
      Archivos: `backend/src/adapters/in_/scheduler/__init__.py`, `backend/src/adapters/in_/scheduler/planificador_expiracion.py`, `backend/src/config/bootstrap.py`, `.env.example`, `scripts/datos_demo.py`, `frontend/src/modules/comprador/components/DemoRelojBar.vue`, `frontend/src/modules/comprador/store.ts`
      Escenarios: 6, 7, 8, 9, 10
      Depende de: CU-09-T03
      Alcance y calidad: Crea `PlanificadorExpiracion` (ciclo periódico en `lifespan` de FastAPI solo si `RELOJ_MODO=sistema`, configurable vía `EXPIRACION_INTERVALO_SEGUNDOS`), conecta `al_cambiar_tiempo` en `AdaptadorDemoReloj` cuando `RELOJ_MODO=controlable`, asegura datos semilla temporales en `datos_demo.py` y verifica refresco inmediato en `DemoRelojBar.vue` (`ADR-003`, `EAC-03`).

- [ ] CU-09-T05 Ejecutar validación funcional y temporal determinista (`EAC-03`) de `CU-09`
      Estimación: 1.0 h | Responsable: Sin asignar | Issue padre: #26
      Archivos: `specs/009-liberar-reservas-cerrar-ventas/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
      Depende de: CU-09-T04
      Alcance y calidad: Ejecuta y documenta los 10 escenarios de `spec.md` comprobando vencimiento a los `10` minutos (con y sin pago `pendiente`), liberación de cupos y beneficio SIA, cierre de cartelera/reservas/pagos al inicio del evento en `< 2 min` sin esperas físicas (`EAC-03`), comportamiento en `RELOJ_MODO=sistema` vs `controlable`, y verificación estática (`lint-imports`, `ruff` incluyendo `TID251`, `mypy`, `vue-tsc`, `npm run build`).
