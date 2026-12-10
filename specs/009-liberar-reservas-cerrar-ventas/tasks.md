# Tareas: 009 liberar-reservas-cerrar-ventas

> **Referencia:** Descomposición de [`specs/009-liberar-reservas-cerrar-ventas/spec.md`](spec.md) y [`specs/009-liberar-reservas-cerrar-ventas/plan.md`](plan.md) para el issue padre **`#26` (`[CU-09] Liberar reservas vencidas y cerrar ventas`)** en la **Iteración 2** (`4.20 h` totales en **5 tareas atómicas `<= 4.00 h`**, máximo `1.00 h`), ordenadas de adentro hacia afuera con reparto paralelo sincronizado con GitHub Projects `#4`.

- [X] CU-09-T01 Actualizar firma de `Reserva.marcar_vencida(ahora: datetime)` y consolidar cierre de ventas en el dominio
      Issue padre: #26 | Sub-issue: #206 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@MaritaCostilla` | PR: #235 (`b7ad3be`)
      Archivos: `src/backend/src/core/domain/reserva.py`, `src/backend/src/core/domain/evento.py`, `src/backend/src/core/domain/excepciones.py`
      Escenarios: 1, 2, 3, 4, 7
      Depende de: CU-04-T01
      Alcance y calidad: Aclara que `Reserva.marcar_vencida()` ya existe en `src/backend/src/core/domain/reserva.py` sin parámetro `ahora`, por lo que actualiza su firma a `marcar_vencida(ahora: datetime)` si se va a validar `expira_en <= ahora` (UTC) además de `estado == vigente` (respetando la vigencia de 10 minutos aun con pago `pendiente` según `RN-01` y `ADR-005`), y verifica el método ya existente `Evento.esta_abierto_para_ventas(ahora)` en Python 3.12+ stdlib pura sin reloj físico (`import-linter`, `ruff TID251`, `mypy --strict`).

- [X] CU-09-T02 Definir `LiberarReservasYCerrarVentasPort`, extender `RepositorioReservas` e implementar caso de uso `LiberarReservasYCerrarVentas`
      Issue padre: #26 | Sub-issue: #207 | Iteración: 2 | Estimación: 1.00 h | Responsable: `@JuaanJoH` | PR: #239 (`a3bf297`)
      Archivos: `src/backend/src/core/ports/in_/__init__.py`, `src/backend/src/core/ports/in_/liberar_reservas_cerrar_ventas_port.py`, `src/backend/src/core/ports/out/repositorio_reservas.py`, `src/backend/src/core/application/__init__.py`, `src/backend/src/core/application/liberar_reservas_cerrar_ventas.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 9, 10
      Depende de: CU-09-T01, CU-04-T02
      Alcance y calidad: Define `LiberarReservasYCerrarVentasPort` (`ResultadoExpiracionReservas`), añade `expirar_reservas_vencidas(ahora: datetime) -> int` en `RepositorioReservas` e implementa `LiberarReservasYCerrarVentas` obteniendo `ahora` exclusivamente desde `Reloj.ahora()` en UTC dentro de `GestorTransacciones` (`ADR-003`).

- [X] CU-09-T03 Implementar expiración atómica con `FOR UPDATE SKIP LOCKED` en `RepositorioReservasPostgres`
      Issue padre: #26 | Sub-issue: #208 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@JuaanJoH` | PR: #240 (`7362d07`)
      Archivos: `src/backend/src/adapters/out/persistence/repositorio_reservas_postgres.py`
      Escenarios: 1, 2, 3, 4, 5, 6, 10
      Depende de: CU-09-T02, CU-04-T03
      Alcance y calidad: Implementa `expirar_reservas_vencidas(ahora)` en `psycopg` v3 usando `SELECT id FROM reservas WHERE estado = 'vigente' AND expira_en <= %s FOR UPDATE SKIP LOCKED` y `UPDATE reservas SET estado = 'vencida' WHERE id = ANY(%s) AND estado = 'vigente'` (nunca `NOW()` de PostgreSQL), liberando cupo y beneficio SIA y dejando intactos los `Pago` `pendiente` para `CU-07` (`ADR-002`, `ADR-005`).

- [X] CU-09-T04 Implementar `PlanificadorExpiracion`, enlazar `al_cambiar_tiempo` en `bootstrap.py` y sincronizar `DemoRelojBar` / datos demo
      Issue padre: #26 | Sub-issue: #209 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@victormanuelvalencia` | PR: #242 (`5861a62`)
      Archivos: `src/backend/src/adapters/in_/scheduler/__init__.py`, `src/backend/src/adapters/in_/scheduler/planificador_expiracion.py`, `src/backend/src/config/bootstrap.py`, `.env.example`, `src/scripts/datos_demo.py`, `src/frontend/src/modules/comprador/components/DemoRelojBar.vue`, `src/frontend/src/modules/comprador/store.ts`
      Escenarios: 6, 7, 8, 9, 10
      Depende de: CU-09-T03
      Alcance y calidad: Crea `PlanificadorExpiracion` (ciclo periódico en `lifespan` de FastAPI solo si `RELOJ_MODO=sistema`, configurable vía `EXPIRACION_INTERVALO_SEGUNDOS`), conecta `al_cambiar_tiempo=liberar_reservas.ejecutar` (callback `Callable[[], object] | None` sin parámetros) en `AdaptadorDemoReloj` cuando `RELOJ_MODO=controlable`, asegura datos semilla temporales en `src/scripts/datos_demo.py` y verifica refresco inmediato en `DemoRelojBar.vue` (`ADR-003`, `EAC-03`).

- [X] CU-09-T05 Ejecutar validación funcional y temporal determinista (`EAC-03`) de `CU-09`
      Issue padre: #26 | Sub-issue: #210 | Iteración: 2 | Estimación: 0.80 h | Responsable: `@victormanuelvalencia` | PR: #243 (`dde0ff8`, `abec1be`)
      Archivos: `specs/009-liberar-reservas-cerrar-ventas/validacion.md`
      Escenarios: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
      Depende de: CU-09-T04
      Alcance y calidad: Ejecuta y documenta los 10 escenarios de `spec.md` comprobando vencimiento a los `10` minutos (con y sin pago `pendiente`), liberación de cupos y beneficio SIA, cierre de cartelera/reservas/pagos al inicio del evento en `< 2 min` sin esperas físicas (`EAC-03`), comportamiento en `RELOJ_MODO=sistema` vs `controlable`, y verificación estática (`lint-imports`, `ruff` incluyendo `TID251`, `mypy`, `vue-tsc`, `npm run build`).
