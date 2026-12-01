-- Migración 001: Esquema inicial para organizadores, eventos y localidades (CU-01)
-- Referencias: ADR-002 (PostgreSQL y restricciones defensivas), ADR-003 (TIMESTAMPTZ en UTC),
--              specs/001-registrar-evento/plan.md

BEGIN;

CREATE TABLE IF NOT EXISTS organizadores (
    id UUID PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    correo VARCHAR(255) NOT NULL UNIQUE,
    CONSTRAINT chk_organizadores_nombre_no_vacio CHECK (length(btrim(nombre)) > 0),
    CONSTRAINT chk_organizadores_correo_no_vacio CHECK (length(btrim(correo)) > 0)
);

CREATE TABLE IF NOT EXISTS eventos (
    id UUID PRIMARY KEY,
    organizador_id UUID NOT NULL REFERENCES organizadores(id),
    nombre VARCHAR(200) NOT NULL,
    fecha_hora_inicio TIMESTAMPTZ NOT NULL,
    lugar VARCHAR(200) NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'borrador',
    CONSTRAINT chk_eventos_nombre_no_vacio CHECK (length(btrim(nombre)) > 0),
    CONSTRAINT chk_eventos_lugar_no_vacio CHECK (length(btrim(lugar)) > 0),
    CONSTRAINT chk_eventos_estado_valido CHECK (estado IN ('borrador', 'publicado', 'cancelado'))
);

CREATE TABLE IF NOT EXISTS localidades (
    id UUID PRIMARY KEY,
    evento_id UUID NOT NULL REFERENCES eventos(id) ON DELETE CASCADE,
    nombre VARCHAR(120) NOT NULL,
    aforo INTEGER NOT NULL,
    precio_cop NUMERIC(12, 0) NOT NULL,
    CONSTRAINT chk_localidades_nombre_no_vacio CHECK (length(btrim(nombre)) > 0),
    CONSTRAINT chk_localidades_aforo_positivo CHECK (aforo > 0),
    CONSTRAINT chk_localidades_precio_cop_entero CHECK (
        precio_cop >= 0 AND precio_cop = TRUNC(precio_cop)
    )
);

CREATE INDEX IF NOT EXISTS idx_eventos_organizador_id
    ON eventos (organizador_id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_localidades_evento_nombre_ci
    ON localidades (evento_id, LOWER(BTRIM(nombre)));

COMMIT;
