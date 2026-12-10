# ADR-002: Base de datos PostgreSQL y bloqueo pesimista para cero sobreventa

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** OB-01, RT-03, RT-04, RN-01, PA-02, EAC-01, SUP-04, CU-04, CU-07, RI-02

## Contexto

El sistema exige persistencia en una base de datos relacional (`RT-03`) y garantizar **0% de sobreventa** bajo solicitudes concurrentes de reserva (`CU-04`) y confirmaciones tardías de pago (`CU-07`), además de respetar el tope acumulado de 4 boletas por documento y evento (`OB-01`, `RN-01`, `SUP-04`, `EAC-01`, `RI-02`). Verificar el cupo en memoria de la aplicación produce condiciones de carrera cuando dos peticiones leen simultáneamente el mismo saldo disponible.

## Opciones consideradas

| Criterio (Driver) | Opción 1: PostgreSQL + bloqueo pesimista (`SELECT ... FOR UPDATE`) | Opción 2: MySQL 8 / MariaDB + InnoDB | Opción 3: SQLite |
|---|---|---|---|
| **Control de concurrencia (`EAC-01`, `RI-02`)** | Excelente: transacciones ACID completas, bloqueos por fila (`FOR UPDATE`), *advisory locks* transaccionales (`pg_advisory_xact_lock`) y restricciones `CHECK` estrictas. | Muy bueno: soporta transacciones ACID y `FOR UPDATE` en InnoDB, pero carece de bloqueos lógicos transaccionales tan flexibles como `pg_advisory_xact_lock` para coordinar el tope por `(evento, documento)` entre localidades. | Limitado: bloquea toda la base de datos en escritura, generando errores `SQLITE_BUSY` bajo solicitudes concurrentes y dificultando la demostración de contención por localidad. |
| **Integridad de reglas en esquema (`RN-01`)** | Soporta `CHECK` nativo, índices únicos parciales (por ejemplo, impedir dos pagos `pendiente` simultáneos sobre una reserva) y `TIMESTAMPTZ`. | No soporta índices únicos parciales nativos de forma directa. | Tipado dinámico débil y restricciones parciales menos estrictas para producción. |
| **Portabilidad y arranque local (`RT-07`)** | Levanta en segundos con Docker Compose (`postgres:16-alpine` en `docker-compose.yml` configurado en UTC) y driver `psycopg` v3 estable en Python. | Similar con Docker Compose, ligeramente más pesado en configuración de zonas horarias. | Cero dependencias externas, pero inadecuado para validar concurrencia real (`EAC-01`). |

## Decisión

Se adopta **PostgreSQL** como motor relacional junto con una estrategia de **transacciones ACID con bloqueo pesimista** encapsulada dentro del adaptador de persistencia (`src/backend/src/adapters/out/persistence/`):

1. **Unidad de trabajo transaccional:** `CU-04` (crear reserva), `CU-06` (procesar pago, bloqueando la fila en `reservas` con `SELECT ... FOR UPDATE` y confirmando el `COMMIT` antes de emitir boletas post-*commit* en `CU-08`), `CU-07` (confirmación tardía) y `CU-10` (cancelación de evento) se ejecutan dentro de una transacción ACID (`READ COMMITTED`) mediante el puerto `GestorTransacciones` definido en el núcleo (`GestorTransaccionesPostgres`, compartiendo la conexión activa con los repositorios vía `contextvars`). Asimismo, `CU-01` y `CU-02` ejecutan transacciones ACID locales en `RepositorioEventosPostgres` bloqueando con `SELECT ... FOR UPDATE` al actualizar o publicar eventos.
2. **Orden determinista de bloqueos (prevención de *deadlocks*):**
   - Primero, en reservas (`CU-04`/`CU-05`), se adquiere un bloqueo lógico transaccional sobre `(evento_id, documento_comprador)` (`pg_advisory_xact_lock`) para serializar compras simultáneas del mismo comprador en distintas localidades del mismo evento, validar el tope acumulado de 4 boletas (`SUP-04`) y garantizar el cupo único de descuento SIA.
   - Segundo, cuando interviene el comprador en `CU-04`, se registra de forma segura o se bloquea su fila en `compradores` (`INSERT ... ON CONFLICT (documento) DO NOTHING` + `SELECT ... FOR UPDATE`) para validar la consistencia exacta de correo y celular.
   - Tercero, se bloquea la fila de la localidad con `SELECT ... FROM localidades WHERE id = %s AND evento_id = %s FOR UPDATE`.
3. **Cálculo atómico del cupo disponible:** Dentro de la misma transacción se descuentan únicamente reservas con `estado = 'vigente' AND expira_en > ahora` (usando el instante provisto por `Reloj`, nunca `NOW()` de PostgreSQL) y boletas emitidas/confirmadas, verificando `cupo_ocupado + cantidad_solicitada <= aforo`.
4. **Invariantes defensivas en esquema (`src/backend/db/migrations/`):** Restricciones `CHECK` para campos obligatorios no vacíos (`organizadores`, `eventos`, `localidades`, `compradores`), `CHECK (aforo > 0)`, `NUMERIC(12, 0)` con `CHECK (precio_cop >= 0 AND precio_cop = TRUNC(precio_cop))`, `CHECK (cantidad BETWEEN 1 AND 4)`, `CHECK` de estados válidos en `eventos`, `reservas` y `pagos`, formato de `documento`/`celular` en `compradores`, `UNIQUE (codigo)` en `boletas` (con `boletas.pago_id` anulable para confirmar localidades gratuitas de `0 COP` sin pago en pasarela), índice único case-insensitive de localidades por evento (`uq_localidades_evento_nombre_ci`), e índices únicos parciales `CREATE UNIQUE INDEX uq_pago_pendiente_reserva ON pagos (reserva_id) WHERE estado = 'pendiente'`, `uq_pago_aprobado_reserva` (`WHERE estado = 'aprobado'`) y `uq_pagos_proveedor_referencia` sobre `(proveedor_pasarela, referencia_externa)`.

## Consecuencias

- **Positivas:** Garantiza 0% de sobreventa y 0% de violación al tope de 4 boletas incluso bajo solicitudes concurrentes (`EAC-01`); los índices únicos parciales refuerzan `EAC-04` directamente en BD.
- **Negativas / Trade-offs:** Serializa las reservas simultáneas sobre una misma localidad por unos milisegundos, lo cual es despreciable frente a la meta de < 2 segundos por paso (`EAC-06`); exige Docker o una instancia local de PostgreSQL documentada en `README.md` (`RT-07`).
- **Verificación:** Validación funcional en `validacion.md` apoyada en scripts puntuales de demostración de concurrencia (`src/scripts/validar_concurrencia_reservas.py` disparando al menos 10 solicitudes HTTP paralelas sobre los últimos 2 cupos de una localidad, `src/scripts/validar_concurrencia_pagos.py` y `src/scripts/validar_concurrencia_confirmacion_tardia.py`, sin requerir suite de pruebas automatizadas según `SUP-05`), verificando 0% de sobreventa, 0% de cobros duplicados y consistencia total en `reservas`, `pagos` y `boletas`.

## Vistas arquitectónicas afectadas

- **Vista Lógica:** [`../vistas/01-logica.md`](../vistas/01-logica.md) ([`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)) — Respalda las invariantes de aforo en `Localidad`, cupo ocupado en `Reserva` y `Boleta`, consistencia de `Comprador` y unicidad en `Pago`.
- **Vista de Procesos / Contenedores:** [`../vistas/02-procesos.md`](../vistas/02-procesos.md) ([`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)) — Define el contenedor `PostgreSQL` como almacén ACID único con transacciones `READ COMMITTED`, `pg_advisory_xact_lock`, `SELECT ... FOR UPDATE` e índices únicos parciales.
- **Vista de Desarrollo:** [`../vistas/03-desarrollo.md`](../vistas/03-desarrollo.md) ([`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)) — Detalla el puerto `GestorTransacciones` y los repositorios en `core/ports/out/` implementados en `adapters/out/persistence/` (`ConexionPostgres`, `GestorTransaccionesPostgres`, `RepositorioEventosPostgres`, `RepositorioReservasPostgres`, `RepositorioPagosPostgres`, `RepositorioBoletasPostgres`).
- **Vista Física / Despliegue:** [`../vistas/04-fisica.md`](../vistas/04-fisica.md) ([`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)) — Mapea el contenedor Docker `taquilla-ucaldas-postgres` (`postgres:16-alpine`), el volumen `postgres_data` y el montaje `:ro` de `./src/backend/db/migrations/`.
- **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1)):**
  - **Principales (`EAC-01`):** [`ESC-01`](../diagramas/secuencias/cu04-crear-reserva.puml) (`CU-04`: orden determinista `pg_advisory_xact_lock` → `compradores FOR UPDATE` → `localidades FOR UPDATE`) y [`ESC-03`](../diagramas/secuencias/cu07-confirmacion-tardia.puml) (`CU-07`: revalidación atómica con bloqueos pesimistas ante confirmación tardía).
  - **Relacionados:** [`ESC-02`](../diagramas/secuencias/cu06-procesar-pago.puml) (`CU-06`: `FOR UPDATE` sobre `reservas` e índices únicos parciales de `pagos`), [`ESC-04`](../diagramas/secuencias/cu08-emitir-entregar-boletas.puml) (`CU-08`: persistencia en `boletas` con `UNIQUE(codigo)` y `pago_id` anulable), [`ESC-05`](../diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) (`CU-09`: `FOR UPDATE SKIP LOCKED` al vencer reservas) y [`ESC-06`](../diagramas/secuencias/cu10-cancelar-evento.puml) (`CU-10`: `FOR UPDATE` sobre `eventos` y `reservas`).
