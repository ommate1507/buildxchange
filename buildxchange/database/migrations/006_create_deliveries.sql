-- Migration 006: Create deliveries table

DO $$ BEGIN
    CREATE TYPE delivery_status AS ENUM ('pending', 'assigned', 'in_transit', 'delivered');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS deliveries (
    id                  VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    order_id            VARCHAR(36)      NOT NULL REFERENCES orders(id),
    transporter_id      VARCHAR(36)      REFERENCES users(id),

    pickup_address      TEXT             NOT NULL,
    drop_address        TEXT             NOT NULL,
    pickup_lat          DOUBLE PRECISION,
    pickup_lng          DOUBLE PRECISION,
    drop_lat            DOUBLE PRECISION,
    drop_lng            DOUBLE PRECISION,

    distance_km         DOUBLE PRECISION,
    weight_kg           DOUBLE PRECISION,
    charge              DOUBLE PRECISION NOT NULL DEFAULT 0,

    status              delivery_status  NOT NULL DEFAULT 'pending',

    estimated_delivery  TIMESTAMPTZ,
    assigned_at         TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ,

    created_at          TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_deliveries_order_id       ON deliveries(order_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_transporter_id ON deliveries(transporter_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_status         ON deliveries(status);
