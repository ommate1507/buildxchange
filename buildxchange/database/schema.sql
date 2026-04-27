-- ============================================================
--  BuildXchange — Complete Database Schema
--  Run: psql -U postgres -d buildxchange -f schema.sql
--  Or:  psql -U postgres -c "CREATE DATABASE buildxchange;"
--       psql -U postgres -d buildxchange -f schema.sql
-- ============================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── ENUM Types ──────────────────────────────────────────────

DO $$ BEGIN CREATE TYPE user_role AS ENUM
    ('buyer','seller','surplus_seller','transporter','admin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE condition_type AS ENUM ('new','surplus');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE order_status AS ENUM
    ('pending','confirmed','packed','assigned','in_transit','delivered','cancelled');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE delivery_status AS ENUM
    ('pending','assigned','in_transit','delivered');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE site_type AS ENUM
    ('residential','commercial','industrial');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;


-- ── users ───────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    id                  VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    name                VARCHAR(120)     NOT NULL,
    email               VARCHAR(200)     UNIQUE NOT NULL,
    phone               VARCHAR(20)      UNIQUE,
    password_hash       VARCHAR(255),
    role                user_role        NOT NULL,
    enterprise_name     VARCHAR(200),
    enterprise_address  VARCHAR(500),
    gst_number          VARCHAR(20),
    site_name           VARCHAR(200),
    site_address        VARCHAR(500),
    vehicle_type        VARCHAR(50),
    vehicle_number      VARCHAR(30),
    capacity_kg         DOUBLE PRECISION,
    operating_area      VARCHAR(200),
    lat                 DOUBLE PRECISION,
    lng                 DOUBLE PRECISION,
    is_verified         BOOLEAN          NOT NULL DEFAULT FALSE,
    is_active           BOOLEAN          NOT NULL DEFAULT TRUE,
    avg_rating          DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    total_reviews       INTEGER          NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role  ON users(role);


-- ── categories ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS categories (
    id          VARCHAR(36) PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    name        VARCHAR(80) NOT NULL,
    slug        VARCHAR(80) UNIQUE NOT NULL,
    icon        VARCHAR(10) NOT NULL DEFAULT '📦',
    sort_order  INTEGER     NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_categories_slug ON categories(slug);


-- ── construction_sites ──────────────────────────────────────

CREATE TABLE IF NOT EXISTS construction_sites (
    id          VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    owner_id    VARCHAR(36)      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        VARCHAR(200)     NOT NULL,
    address     VARCHAR(500)     NOT NULL,
    city        VARCHAR(100),
    state       VARCHAR(100),
    pincode     VARCHAR(10),
    lat         DOUBLE PRECISION,
    lng         DOUBLE PRECISION,
    type        site_type        NOT NULL DEFAULT 'residential',
    is_active   BOOLEAN          NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_sites_owner_id ON construction_sites(owner_id);


-- ── listings ────────────────────────────────────────────────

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
    image_urls        TEXT,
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


-- ── orders ──────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS orders (
    id                    VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    buyer_id              VARCHAR(36)      NOT NULL REFERENCES users(id),
    site_id               VARCHAR(36)      REFERENCES construction_sites(id),
    status                order_status     NOT NULL DEFAULT 'pending',
    subtotal              DOUBLE PRECISION NOT NULL DEFAULT 0,
    delivery_cost         DOUBLE PRECISION NOT NULL DEFAULT 0,
    gst_amount            DOUBLE PRECISION NOT NULL DEFAULT 0,
    total                 DOUBLE PRECISION NOT NULL DEFAULT 0,
    savings               DOUBLE PRECISION NOT NULL DEFAULT 0,
    payment_status        VARCHAR(20)      NOT NULL DEFAULT 'pending',
    payment_id            VARCHAR(100),
    razorpay_order_id     VARCHAR(100),
    delivery_instructions TEXT,
    status_timestamps     JSONB            DEFAULT '{}',
    created_at            TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_orders_buyer_id   ON orders(buyer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status     ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);


-- ── order_items ─────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS order_items (
    id          VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    order_id    VARCHAR(36)      NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    listing_id  VARCHAR(36)      NOT NULL REFERENCES listings(id),
    seller_id   VARCHAR(36)      NOT NULL REFERENCES users(id),
    name        VARCHAR(200)     NOT NULL,
    quantity    DOUBLE PRECISION NOT NULL,
    unit_price  DOUBLE PRECISION NOT NULL,
    unit        VARCHAR(20)      NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_order_items_order_id   ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_seller_id  ON order_items(seller_id);
CREATE INDEX IF NOT EXISTS idx_order_items_listing_id ON order_items(listing_id);


-- ── deliveries ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS deliveries (
    id                 VARCHAR(36)      PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    order_id           VARCHAR(36)      NOT NULL REFERENCES orders(id),
    transporter_id     VARCHAR(36)      REFERENCES users(id),
    pickup_address     TEXT             NOT NULL,
    drop_address       TEXT             NOT NULL,
    pickup_lat         DOUBLE PRECISION,
    pickup_lng         DOUBLE PRECISION,
    drop_lat           DOUBLE PRECISION,
    drop_lng           DOUBLE PRECISION,
    distance_km        DOUBLE PRECISION,
    weight_kg          DOUBLE PRECISION,
    charge             DOUBLE PRECISION NOT NULL DEFAULT 0,
    status             delivery_status  NOT NULL DEFAULT 'pending',
    estimated_delivery TIMESTAMPTZ,
    assigned_at        TIMESTAMPTZ,
    completed_at       TIMESTAMPTZ,
    created_at         TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_deliveries_order_id       ON deliveries(order_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_transporter_id ON deliveries(transporter_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_status         ON deliveries(status);


-- ── otp_codes ───────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS otp_codes (
    id          VARCHAR(36)  PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    identifier  VARCHAR(200) NOT NULL,
    code        VARCHAR(10)  NOT NULL,
    used        BOOLEAN      NOT NULL DEFAULT FALSE,
    expires_at  TIMESTAMPTZ  NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_otp_identifier ON otp_codes(identifier);
