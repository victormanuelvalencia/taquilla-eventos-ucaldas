-- Migración 003: Restricciones de formato en compradores e índices compuestos para CU-04
-- Referencias: ADR-002 (PostgreSQL e invariantes defensivas), specs/004-crear-reserva/plan.md

BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_compradores_documento_formato'
          AND conrelid = 'compradores'::regclass
    ) THEN
        ALTER TABLE compradores
            ADD CONSTRAINT chk_compradores_documento_formato
            CHECK (documento ~ '^[0-9]{5,12}$');
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_compradores_celular_formato'
          AND conrelid = 'compradores'::regclass
    ) THEN
        ALTER TABLE compradores
            ADD CONSTRAINT chk_compradores_celular_formato
            CHECK (celular ~ '^[0-9]{7,15}$');
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_compradores_correo_no_vacio'
          AND conrelid = 'compradores'::regclass
    ) THEN
        ALTER TABLE compradores
            ADD CONSTRAINT chk_compradores_correo_no_vacio
            CHECK (length(btrim(correo)) > 0);
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS idx_reservas_evento_comprador
    ON reservas (evento_id, comprador_documento, estado, expira_en);

CREATE INDEX IF NOT EXISTS idx_boletas_evento_comprador
    ON boletas (evento_id, comprador_documento);

COMMIT;
