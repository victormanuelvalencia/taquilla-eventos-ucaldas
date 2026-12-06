-- Migración 004: Índices únicos parciales y compuestos de pagos para CU-06
-- Referencias: ADR-002 (PostgreSQL e índices únicos parciales),
--              ADR-005 (prevención de doble cobro e idempotencia por referencia externa),
--              specs/006-procesar-pago/plan.md (reutiliza boletas.pago_id anulable de 002)

BEGIN;

CREATE UNIQUE INDEX IF NOT EXISTS uq_pago_aprobado_reserva
    ON pagos (reserva_id)
    WHERE estado = 'aprobado';

CREATE UNIQUE INDEX IF NOT EXISTS uq_pagos_proveedor_referencia
    ON pagos (proveedor_pasarela, referencia_externa);

CREATE INDEX IF NOT EXISTS idx_pagos_reserva_estado
    ON pagos (reserva_id, estado, creado_en DESC);

COMMIT;
