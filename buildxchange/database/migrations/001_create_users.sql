-- Migration 001: Create users table
-- Run: psql -d buildxchange -f 001_create_users.sql

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('buyer', 'seller', 'surplus_seller', 'transporter', 'admin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS users (
    id                  VARCHAR(36)     PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    name                VARCHAR(120)    NOT NULL,
    email               VARCHAR(200)    UNIQUE NOT NULL,
    phone               VARCHAR(20)     UNIQUE,
    password_hash       VARCHAR(255),
    role                user_role       NOT NULL,

    -- Business / seller info
    enterprise_name     VARCHAR(200),
    enterprise_address  VARCHAR(500),
    gst_number          VARCHAR(20),

    -- Construction site (buyer / surplus_seller)
    site_name           VARCHAR(200),
    site_address        VARCHAR(500),

    -- Transporter
    vehicle_type        VARCHAR(50),
    vehicle_number      VARCHAR(30),
    capacity_kg         DOUBLE PRECISION,
    operating_area      VARCHAR(200),

    -- Location from Google Maps
    lat                 DOUBLE PRECISION,
    lng                 DOUBLE PRECISION,

    -- Status
    is_verified         BOOLEAN         NOT NULL DEFAULT FALSE,
    is_active           BOOLEAN         NOT NULL DEFAULT TRUE,

    -- Ratings
    avg_rating          DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    total_reviews       INTEGER          NOT NULL DEFAULT 0,

    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role  ON users(role);
