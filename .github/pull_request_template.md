## Resumen del cambio

- **Tarea / Sub-issue:** `[CU-XX-TYY]` <!-- o identificador documental/técnico -->
- **Cierra issue:** Closes #<!-- número del sub-issue o issue -->
- **Artefactos SDD relacionados:** `specs/0XX-nombre/spec.md`, `specs/0XX-nombre/plan.md`, `specs/0XX-nombre/tasks.md`

### Qué se hizo
- 

---

## Lista de verificación obligatoria (Revisión por pares — TSPi Calidad)

### 1. Trazabilidad y alcance atómico
- [ ] El PR corresponde a **una única tarea (`<= 4.00 h`)** o unidad documental atómica y enlaza su issue con `Closes #<id>`.
- [ ] Los commits siguen **Conventional Commits** (`feat`, `fix`, `docs`, `refactor`, `chore`, `style`) según `AGENTS.md`.
- [ ] No se modificaron archivos fuera del alcance definido para la tarea ni se introdujeron dependencias no justificadas en `docs/adr/`.

### 2. Arquitectura Hexagonal y Regla de Dependencia (`ADR-001` a `ADR-007`)
- [ ] **Aislamiento del núcleo (`src/backend/src/core/`):** `0` importaciones de `src.adapters`, `src.config`, `fastapi`, `pydantic`, `psycopg`, `qrcode` u otras librerías externas.
- [ ] **Tiempo desacoplado (`ADR-003`):** `0` llamadas directas a `datetime.now()`, `datetime.utcnow()`, `time.time()` en `core/` ni `NOW()` / `CURRENT_TIMESTAMP` en consultas de negocio SQL; todo pasa por el puerto `Reloj`.
- [ ] **Modificabilidad (`EAC-02`, si aplica a pasarela/mensajería/SIA):** la integración o cambio de proveedor ocurre solo en adaptadores y configuración (`.env` / `bootstrap.py`) con `0` cambios en `core/`.

### 3. Verificación estática y compilación
- [ ] Backend — Contratos de arquitectura: `lint-imports` (`3 kept, 0 broken`).
- [ ] Backend — Estilo y reglas: `ruff check src ../scripts` sin errores.
- [ ] Backend — Tipado estático: `mypy src ../scripts` sin errores.
- [ ] Frontend *(si toca `src/frontend/`)*: `npm run typecheck` (`vue-tsc --noEmit`) y `npm run build` limpios.

### 4. Sincronización SDD y documentación
- [ ] Si se aclaró o ajustó algún comportamiento durante la implementación, `spec.md` fue actualizado en este mismo PR.
- [ ] La tarea correspondiente quedó marcada como `[X]` en `specs/0XX-nombre/tasks.md` (o se incluye `validacion.md` si es la tarea final de validación del CU).
- [ ] Si cambió alguna variable de entorno, migración, script demo o estado general de entrega, se actualizó `.env.example` y/o `README.md`.
