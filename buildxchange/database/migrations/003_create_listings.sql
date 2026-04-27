-- Migration 003: Create listings table

DO $$ BEGIN
    CREATE TYPE condition_type AS ENUM ('new', 'surplus');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS listings (
    id                VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    seller_id         VARCHAR(36)      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id       VARCHAR(36)      REFERENCES categories(id),

    name              VARCHAR(200)     NOT NULL,
    description       TEXT,
    brand             VARCHAR(100),

    condition         condition_type   NOT NULL,
    condition_detail  VARCHAR(30),

    price             DOUBLE PRECISION NOT NULL,
    market_price      DOUBLE PRECISION,
    unit              VARCHAR(20)      NOT NULL,
    quantity          DOUBLE PRECISION NOT NULL,
    gst_rate          DOUBLE PRECISION NOT NULL DEFAULT 18.0,

    -- Images stored as comma-separated URLs
    image_urls        TEXT,

    -- Location from Google Maps (seller picks on registration/add product)
    lat               DOUBLE PRECISION,
    lng               DOUBLE PRECISION,

    is_active         BOOLEAN          NOT NULL DEFAULT TRUE,
    total_sold        DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    views             INTEGER          NOT NULL DEFAULT 0,
    enquiries         INTEGER          NOT NULL DEFAULT 0,

    created_at        TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_listings_seller_id   ON listings(seller_id);
CREATE INDEX IF NOT EXISTS idx_listings_category_id ON listings(category_id);
CREATE INDEX IF NOT EXISTS idx_listings_condition   ON listings(condition);
CREATE INDEX IF NOT EXISTS idx_listings_is_active   ON listings(is_active);
CREATE INDEX IF NOT EXISTS idx_listings_created_at  ON listings(created_at DESC);
