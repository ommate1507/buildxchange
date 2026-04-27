-- Migration 004: Create orders table

DO $$ BEGIN
    CREATE TYPE order_status AS ENUM (
        'pending', 'confirmed', 'packed',
        'assigned', 'in_transit', 'delivered', 'cancelled'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS orders (
    id                      VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    buyer_id                VARCHAR(36)      NOT NULL REFERENCES users(id),
    site_id                 VARCHAR(36)      REFERENCES construction_sites(id),

    status                  order_status     NOT NULL DEFAULT 'pending',

    subtotal                DOUBLE PRECISION NOT NULL DEFAULT 0,
    delivery_cost           DOUBLE PRECISION NOT NULL DEFAULT 0,
    gst_amount              DOUBLE PRECISION NOT NULL DEFAULT 0,
    total                   DOUBLE PRECISION NOT NULL DEFAULT 0,
    savings                 DOUBLE PRECISION NOT NULL DEFAULT 0,

    payment_status          VARCHAR(20)      NOT NULL DEFAULT 'pending',
    payment_id              VARCHAR(100),
    razorpay_order_id       VARCHAR(100),

    delivery_instructions   TEXT,
    status_timestamps       JSONB            DEFAULT '{}',

    created_at              TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orders_buyer_id   ON orders(buyer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status     ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);
