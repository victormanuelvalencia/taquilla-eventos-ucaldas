-- Migración 002: Tablas de compradores, reservas, pagos y boletas e índices de cartelera (CU-03)
-- Referencias: ADR-002 (PostgreSQL e invariantes defensivas), ADR-003 (TIMESTAMPTZ en UTC),
--              ADR-005 (estados de pago), ADR-006 (boletas y QR), specs/003-consultar-cartelera/plan.md

BEGIN;

CREATE TABLE IF NOT EXISTS compradores (
    documento VARCHAR(40) PRIMARY KEY,
    correo VARCHAR(255) NOT NULL,
    celular VARCHAR(30) NOT NULL,
    CONSTRAINT chk_compradores_documento_no_vacio CHECK (length(btrim(documento)) > 0),
    CONSTRAINT chk_compradores_correo_no_vacio CHECK (length(btrim(correo)) > 0),
    CONSTRAINT chk_compradores_celular_no_vacio CHECK (length(btrim(celular)) > 0)
);

CREATE TABLE IF NOT EXISTS reservas (
    id UUID PRIMARY KEY,
    evento_id UUID NOT NULL REFERENCES eventos(id),
    localidad_id UUID NOT NULL REFERENCES localidades(id),
    comprador_documento VARCHAR(40) NOT NULL REFERENCES compradores(documento),
    cantidad INTEGER NOT NULL,
    monto_total_cop NUMERIC(12, 0) NOT NULL,
    aplico_descuento_sia BOOLEAN NOT NULL DEFAULT FALSE,
    porcentaje_descuento_sia NUMERIC(5, 2) NOT NULL DEFAULT 0,
    estado VARCHAR(20) NOT NULL,
    creada_en TIMESTAMPTZ NOT NULL,
    expira_en TIMESTAMPTZ NOT NULL,
    CONSTRAINT chk_reservas_cantidad_valida CHECK (cantidad BETWEEN 1 AND 4),
    CONSTRAINT chk_reservas_monto_total_entero CHECK (
        monto_total_cop >= 0 AND monto_total_cop = TRUNC(monto_total_cop)
    ),
    CONSTRAINT chk_reservas_porcentaje_descuento_valido CHECK (
        porcentaje_descuento_sia >= 0 AND porcentaje_descuento_sia <= 100
    ),
    CONSTRAINT chk_reservas_estado_valido CHECK (
        estado IN ('vigente', 'confirmada', 'vencida', 'anulada')
    ),
    CONSTRAINT chk_reservas_vigencia_coherente CHECK (expira_en > creada_en)
);

CREATE TABLE IF NOT EXISTS pagos (
    id UUID PRIMARY KEY,
    reserva_id UUID NOT NULL REFERENCES reservas(id),
    proveedor_pasarela VARCHAR(50) NOT NULL,
    referencia_externa VARCHAR(120) NOT NULL,
    monto_cop NUMERIC(12, 0) NOT NULL,
    estado VARCHAR(20) NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL,
    actualizado_en TIMESTAMPTZ NOT NULL,
    CONSTRAINT chk_pagos_proveedor_no_vacio CHECK (length(btrim(proveedor_pasarela)) > 0),
    CONSTRAINT chk_pagos_referencia_no_vacia CHECK (length(btrim(referencia_externa)) > 0),
    CONSTRAINT chk_pagos_monto_cop_entero CHECK (
        monto_cop >= 0 AND monto_cop = TRUNC(monto_cop)
    ),
    CONSTRAINT chk_pagos_estado_valido CHECK (
        estado IN ('pendiente', 'rechazado', 'aprobado', 'reembolsado')
    )
);

CREATE TABLE IF NOT EXISTS boletas (
    id UUID PRIMARY KEY,
    codigo VARCHAR(64) NOT NULL UNIQUE,
    evento_id UUID NOT NULL REFERENCES eventos(id),
    localidad_id UUID NOT NULL REFERENCES localidades(id),
    reserva_id UUID NOT NULL REFERENCES reservas(id),
    pago_id UUID REFERENCES pagos(id),
    comprador_documento VARCHAR(40) NOT NULL REFERENCES compradores(documento),
    precio_pagado_cop NUMERIC(12, 0) NOT NULL,
    tiene_descuento_sia BOOLEAN NOT NULL DEFAULT FALSE,
    qr_contenido TEXT NOT NULL,
    qr_imagen_base64 TEXT NOT NULL,
    qr_formato VARCHAR(16) NOT NULL,
    emitida_en TIMESTAMPTZ NOT NULL,
    CONSTRAINT chk_boletas_codigo_no_vacio CHECK (length(btrim(codigo)) > 0),
    CONSTRAINT chk_boletas_precio_pagado_entero CHECK (
        precio_pagado_cop >= 0 AND precio_pagado_cop = TRUNC(precio_pagado_cop)
    ),
    CONSTRAINT chk_boletas_qr_contenido_no_vacio CHECK (length(btrim(qr_contenido)) > 0),
    CONSTRAINT chk_boletas_qr_imagen_no_vacia CHECK (length(btrim(qr_imagen_base64)) > 0),
    CONSTRAINT chk_boletas_qr_formato_no_vacio CHECK (length(btrim(qr_formato)) > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_pago_pendiente_reserva
    ON pagos (reserva_id)
    WHERE estado = 'pendiente';

CREATE INDEX IF NOT EXISTS idx_eventos_cartelera
    ON eventos (estado, fecha_hora_inicio);

CREATE INDEX IF NOT EXISTS idx_reservas_vigentes_evento_loc
    ON reservas (evento_id, localidad_id, expira_en)
    WHERE estado = 'vigente';

CREATE INDEX IF NOT EXISTS idx_boletas_evento_localidad
    ON boletas (evento_id, localidad_id);

COMMIT;
