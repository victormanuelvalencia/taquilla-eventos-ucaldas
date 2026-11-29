# ADR-002: Base de datos PostgreSQL y bloqueo pesimista para cero sobreventa

- **Estado:** Propuesto
- **Fecha:** 27/11/2026
- **Drivers asociados:** OB-01, RT-03, RT-04, RN-01, PA-02, EAC-01, SUP-04, CU-04, CU-07, RI-02

## Contexto

El sistema exige persistencia en una base de datos relacional (`RT-03`) y garantizar **0% de sobreventa** bajo solicitudes concurrentes de reserva (`CU-04`) y confirmaciones tardías de pago (`CU-07`), además de respetar el tope acumulado de 4 boletas por documento y evento (`OB-01`, `RN-01`, `SUP-04`, `EAC-01`, `RI-02`). Verificar el cupo en memoria de la aplicación produce condiciones de carrera cuando dos peticiones leen simultáneamente el mismo saldo disponible.

## Opciones consideradas

| Criterio (Driver) | Opción 1: PostgreSQL + bloqueo pesimista (`SELECT ... FOR UPDATE`) | Opción 2: MySQL 8 / MariaDB + InnoDB | Opción 3: SQLite |
|---|---|---|---|
| **Control de concurrencia (`EAC-01`, `RI-02`)** | Excelente: transacciones ACID completas, bloqueos por fila (`FOR UPDATE`), *advisory locks* transaccionales (`pg_advisory_xact_lock`) y restricciones `CHECK` estrictas. | Muy bueno: soporta transacciones ACID y `FOR UPDATE` en InnoDB, pero carece de bloqueos lógicos transaccionales tan flexibles como `pg_advisory_xact_lock` para coordinar el tope por `(evento, documento)` entre localidades. | Limitado: bloquea toda la base de datos en escritura, generando errores `SQLITE_BUSY` bajo solicitudes concurrentes y dificultando la demostración de contención por localidad. |
| **Integridad de reglas en esquema (`RN-01`)** | Soporta `CHECK` nativo, índices únicos parciales (por ejemplo, impedir dos pagos `pendiente` simultáneos sobre una reserva) y `TIMESTAMPTZ`. | No soporta índices únicos parciales nativos de forma directa. | Tipado dinámico débil y restricciones parciales menos estrictas para producción. |
| **Portabilidad y arranque local (`RT-07`)** | Levanta en segundos con Docker Compose y drivers estables en todos los lenguajes. | Similar con Docker Compose, ligeramente más pesado en configuración de zonas horarias. | Cero dependencias externas, pero inadecuado para validar concurrencia real (`EAC-01`). |

## Decisión

Se adopta **PostgreSQL** como motor relacional junto con una estrategia de **transacciones ACID con bloqueo pesimista** encapsulada dentro del adaptador de persistencia (`backend/src/adapters/out/persistence/`):

1. **Unidad de trabajo transaccional:** `CU-04` (crear reserva), `CU-06` (procesar pago, bloqueando la fila en `reservas` con `SELECT ... FOR UPDATE`) y `CU-07` (confirmación tardía) se ejecutan dentro de una transacción ACID (`READ COMMITTED`) a través de un puerto `GestorTransacciones` definido en el núcleo.
2. **Orden determinista de bloqueos (prevención de *deadlocks*):**
   - Primero se adquiere un bloqueo transaccional sobre `(evento_id, documento_comprador)` (`pg_advisory_xact_lock`) para serializar compras simultáneas del mismo comprador en distintas localidades del mismo evento y validar el tope acumulado de 4 boletas (`SUP-04`) y el cupo único de descuento SIA.
   - Segundo se bloquea la fila de la localidad con `SELECT ... FROM localidades WHERE id = $1 FOR UPDATE`.
3. **Cálculo atómico del cupo disponible:** Dentro de la misma transacción se descuentan únicamente reservas con `estado = 'vigente' AND expira_en > ahora` (usando el instante provisto por `Reloj`) y boletas emitidas/confirmadas, verificando `cupo_ocupado + cantidad_solicitada <= aforo`.
4. **Invariantes defensivas en esquema:** Restricciones `CHECK (aforo > 0)`, `CHECK (precio_cop >= 0)`, `UNIQUE (codigo)` en `boletas` (con `boletas.pago_id` anulable para confirmar localidades gratuitas de `0 COP` sin pago en pasarela), índice único case-insensitive de localidades por evento (`uq_localidades_evento_nombre_ci`), e índices únicos parciales `CREATE UNIQUE INDEX uq_pago_pendiente_reserva ON pagos (reserva_id) WHERE estado = 'pendiente'`, `uq_pago_aprobado_reserva` (`WHERE estado = 'aprobado'`) y unicidad por `(proveedor_pasarela, referencia_externa)`.

## Consecuencias

- **Positivas:** Garantiza 0% de sobreventa y 0% de violación al tope de 4 boletas incluso bajo solicitudes concurrentes (`EAC-01`); el índice único parcial refuerza `EAC-04` directamente en BD.
- **Negativas / Trade-offs:** Serializa las reservas simultáneas sobre una misma localidad por unos milisegundos, lo cual es despreciable frente a la meta de < 2 segundos por paso (`EAC-06`); exige Docker o una instancia local de PostgreSQL documentada en `README.md` (`RT-07`).
- **Verificación:** Validación funcional en `validacion.md` (apoyada en un script puntual de demostración de concurrencia disparando al menos 10 solicitudes HTTP paralelas sobre los últimos 2 cupos de una localidad, sin requerir suite de pruebas automatizadas según `SUP-05`), verificando 0% de sobreventa y consistencia total en las tablas `reservas` y `boletas`.