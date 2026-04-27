-- Migration 007: Create construction_sites table

DO $$ BEGIN
    CREATE TYPE site_type AS ENUM ('residential', 'commercial', 'industrial');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS construction_sites (
    id          VARCHAR(36)  PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    owner_id    VARCHAR(36)  NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    name        VARCHAR(200) NOT NULL,
    address     VARCHAR(500) NOT NULL,
    city        VARCHAR(100),
    state       VARCHAR(100),
    pincode     VARCHAR(10),

    -- Coordinates from Google Maps picker
    lat         DOUBLE PRECISION,
    lng         DOUBLE PRECISION,

    type        site_type    NOT NULL DEFAULT 'residential',
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,

    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sites_owner_id ON construction_sites(owner_id);
