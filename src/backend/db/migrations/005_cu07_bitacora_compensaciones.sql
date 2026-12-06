-- Migración 005: Bitácora de compensaciones e índices de apoyo para confirmación tardía (CU-07 / CU-10)
-- Referencias: ADR-002 (PostgreSQL e invariantes defensivas), ADR-003 (TIMESTAMPTZ en UTC),
--              ADR-005 (compensación automática, idempotencia y DT-03),
--              specs/007-confirmacion-tardia/plan.md

BEGIN;

CREATE TABLE IF NOT EXISTS bitacora_compensaciones (
    id UUID PRIMARY KEY,
    tipo_evento VARCHAR(80) NOT NULL,
    pago_id UUID REFERENCES pagos(id),
    evento_id UUID REFERENCES eventos(id),
    proveedor_pasarela VARCHAR(50),
    referencia_externa VARCHAR(120),
    detalle_error TEXT NOT NULL,
    registrado_en TIMESTAMPTZ NOT NULL,
    CONSTRAINT chk_bitacora_comp_tipo_evento_no_vacio CHECK (length(btrim(tipo_evento)) > 0),
    CONSTRAINT chk_bitacora_comp_detalle_error_no_vacio CHECK (length(btrim(detalle_error)) > 0),
    CONSTRAINT chk_bitacora_comp_proveedor_no_vacio CHECK (
        proveedor_pasarela IS NULL OR length(btrim(proveedor_pasarela)) > 0
    ),
    CONSTRAINT chk_bitacora_comp_referencia_no_vacia CHECK (
        referencia_externa IS NULL OR length(btrim(referencia_externa)) > 0
    )
);

CREATE INDEX IF NOT EXISTS idx_bitacora_comp_pago_fecha
    ON bitacora_compensaciones (pago_id, registrado_en DESC)
    WHERE pago_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_bitacora_comp_evento_fecha
    ON bitacora_compensaciones (evento_id, registrado_en DESC)
    WHERE evento_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_bitacora_comp_tipo_fecha
    ON bitacora_compensaciones (tipo_evento, registrado_en DESC);

CREATE INDEX IF NOT EXISTS idx_boletas_reserva
    ON boletas (reserva_id);

CREATE INDEX IF NOT EXISTS idx_reservas_confirmadas_localidad
    ON reservas (localidad_id)
    WHERE estado = 'confirmada';

COMMIT;
