# Retrospectiva de la iteración 2

Fecha: 09/12/2026 

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)

Modera: Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`, gerente de calidad y proceso en Iteración 2)

Formato: Bien, mejorar, acciones y seguimiento de acciones anteriores

## Datos de la iteración

| Dato | Valor |
|---|---|
| Horas planeadas | `30.00 h` efectivas en casos de uso (`+ 6.00 h` de reserva para imprevistos) |
| Horas reales completadas en casos de uso | `31.30 h` en casos de uso (`CU-06`: `7.20 h`, `CU-07`: `7.20 h`, `CU-08`: `5.80 h`, `CU-09`: `4.50 h`, `CU-10`: `6.60 h`) + `0.80 h` de `QA`/auditoría = **`32.10 h` totales** (dentro del presupuesto de `36.00 h`) |
| Ítems terminados | `5 de 5` casos de uso primarios comprometidos (`30 de 30` *sub-issues* `#187`–`#216` cerrados en `main`), alcanzando **`10/10` casos de uso del MVP** con `184/184` escenarios Gherkin de `spec.md` (`+ 1` prueba adicional de resiliencia post-*commit* en `CU-06` = `185/185` verificaciones) validados en `validacion.md` |
| Pull requests revisados en un día hábil | `35 de 35` (`PR #154`, `#160`, `#186` y `#217`–`#248`, 100% revisados por pares con la lista de verificación de `.github/pull_request_template.md`) |

## Qué salió bien

- **Cumplimiento del 100% del alcance comprometido con margen antes del cierre (`11/12/2026`):** el reparto paralelo de los 30 *sub-issues* (`#187`–`#216`) entre los 4 integrantes permitió completar `CU-06` a `CU-10` con 2 días de anticipación respecto a la fecha límite, dejando espacio real para la auditoría integral de código, SDD y documentación antes de etiquetar `v1.0`.
- **Integridad hexagonal verificada automáticamente de principio a fin:** los 47 archivos de `src/backend/src/core/` mantienen `0` violaciones de la regla de dependencia (`import-linter`: `3 kept, 0 broken` sobre `115` archivos y `456` dependencias), `0` llamadas al reloj físico (`ruff` con `TID251` limpio) y `0` errores de tipado estricto (`mypy --strict` sobre `93` archivos).
- **Eliminación limpia del puente temporal `DT-03` e intercambiabilidad real por configuración (`EAC-02`):** la integración coordinada de `CU-06` y `CU-08` reemplazó el emisor puente en `bootstrap.py` por `EmitirYEntregarBoletas`, y se verificó en `git log` que alternar `PASARELA_PAGO` (`simulada_a` ↔ `simulada_b`) y `MENSAJERIA_PROVEEDOR` (`consola` ↔ `archivo`) requiere `0` cambios en `core/`.
- **Eficacia real de la revisión por pares y la plantilla de PR (`#156`):** la lista de verificación obligatoria permitió detectar y corregir tempranamente riesgos concretos antes de llegar a `v1.0` (potencial *deadlock* por `FOR UPDATE` en `obtener_evento`, condición de carrera al emitir boletas por `reserva_id`, import fuera de alcance en `errores_http.py`, validación de zona horaria en `/api/demo/reloj` y errores de `mypy --strict`).

## Qué se puede mejorar

- **Desalineación menor entre documentación transversal y código recién integrado:** al avanzar en paralelo sobre `CU-07` a `CU-10`, algunos encabezados/docstrings (como el docstring inicial de `src/scripts/datos_demo.py` o la fecha de actualización de `docs/USO_IA.md`) quedaron desfasados hasta la auditoría de cierre (`PR #248` y esta revisión final).
- **Entorno de base de datos local heterogéneo durante validaciones finales:** en sesiones aisladas sin instancia PostgreSQL en el puerto local (`5433`), la validación de `CU-10` combinó ejecución HTTP real sobre Uvicorn con almacén transaccional en memoria más inspección estática del SQL de `psycopg`; conviene estandarizar un único comando de arranque + verificación *smoke* sobre Docker Compose antes de la demo final.
- **Stubs de tipado en ejecución global de `mypy`:** cuando `mypy` se invoca desde la raíz sin entrar a `src/backend/` (donde vive `pyproject.toml`), reporta advertencias `import-untyped` sobre `qrcode`; mantener un script o comando único documentado en `README.md` evita falsos positivos entre integrantes.

## Acciones

| Acción | Responsable | Verificación | Issue |
|---|---|---|---|
| Ejecutar corrida *smoke* integral sobre Docker Compose (`PostgreSQL 16` + backend + frontend + `datos_demo.py`) validando el flujo completo de `CU-01` a `CU-10` previo al etiquetado `v1.0` | Marita Costilla (`@MaritaCostilla`, Soporte) y Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`, Calidad) | Checklist de demo ejecutado sin errores sobre contenedor limpio antes de publicar el release `v1.0` | Seguimiento cierre `v1.0` (`mejora`) |
| Consolidar en `README.md` y `.github/pull_request_template.md` la invocación exacta de `lint-imports`, `ruff` y `mypy` desde `src/backend/` para evitar falsos positivos de configuración | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`, Calidad) | Comandos reproducibles ejecutados con código de salida `0` por cualquier integrante | Seguimiento cierre `v1.0` (`mejora`) |
| Registrar como trabajo futuro post-MVP (`DT-03` parcial / `DT-05`) el reprocesador automático de la tabla `bitacora_compensaciones` y el soporte estructurado de múltiples pagos por comprador en notificaciones de cancelación | Juan José Hernández Velásquez (`@JuaanJoH`, Desarrollo) | Deuda técnica documentada en `docs/arquitectura.md` (sección 9) y `specs/010-cancelar-evento/validacion.md` | Documentado en `DT-03`/`DT-05` (`mejora`) |

> Nota: al tratarse de la iteración final del proyecto (`v1.0`), las acciones inmediatas se verifican antes del etiquetado del release `v1.0` y las evolutivas quedan trazadas con etiqueta `mejora` / deuda técnica documentada para una eventual `v1.1`.

## Seguimiento de acciones anteriores

Verificación formal de las cuatro acciones de mejora acordadas en [`docs/ceremonias/iteracion-01/retrospectiva.md`](../iteracion-01/retrospectiva.md) (registradas como issues con etiqueta `mejora` en el Milestone `Iteracion 2`):

| Issue (`mejora`) | Acción comprometida en Retrospectiva 1 | Responsable | Estado | Evidencia verificada en Iteración 2 |
|---|---|---|---|---|
| `#155` | Administrar directamente el backlog en GitHub Projects `#4` desde la Gerencia de planeación y repartir *sub-issues* en paralelo por CU | Marita Costilla (`@MaritaCostilla`, Planeación It. 2) | **Cumplida** | [`docs/ceremonias/iteracion-02/planeacion.md`](planeacion.md) (`PR #186`) distribuyó los 30 *sub-issues* (`#187`–`#216`, todos `<= 1.20 h`) en paralelo entre los 4 integrantes (`6.40 h`–`8.40 h` cada uno), permitiendo cerrar `5/5` CUs sin cuellos de botella monolíticos. |
| `#156` | Incorporar `.github/pull_request_template.md` y auditar en cada PR `Closes #<id>`, regla de dependencia (`lint-imports`, `ruff`, `mypy`, `vue-tsc`) y sincronización documental | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`, Calidad It. 2) | **Cumplida** | Plantilla integrada en `main` ([`.github/pull_request_template.md`](../../../.github/pull_request_template.md), `PR #160`), criterios explícitos añadidos en [`docs/equipo/normas.md`](../../equipo/normas.md) y verificados en los 35 PRs de la Iteración 2 (`3 kept, 0 broken` en `import-linter`, `All checks passed!` en `ruff`, `0` errores en `mypy --strict`). |
| `#157` | Habilitar GitHub Discussions (categoría `Daily`) y registrar por escrito las 3 preguntas del seguimiento diario con el tablero actualizado | Andrei Carro Flores (`@Kippie01PW`, Líder It. 2) | **Cumplida** | Categoría `Daily` habilitada en GitHub Discussions y seguimiento diario escrito ejecutado durante la Iteración 2 para coordinar dependencias entre `CU-06`, `CU-08`, `CU-07`, `CU-09` y `CU-10`. |
| `#158` | Verificar alineación previa de `spec.md` y `plan.md` (`CU-07` a `CU-10`) contra ADRs/vistas 4+1 y coordinar cierre conjunto de `CU-06` y `CU-08` eliminando `DT-03` | Juan José Hernández Velásquez (`@JuaanJoH`, Desarrollo It. 2) | **Cumplida** | `specs/007` a `010` revisadas y corregidas antes de codificar (`PR #154` y commit `7a15c77`), puente temporal `DT-03` eliminado al integrar `CU-06` y `CU-08` (`PR #230`), y alineación final validada en `PR #248`. |
