-- Migration 002: Create categories table

CREATE TABLE IF NOT EXISTS categories (
    id          VARCHAR(36)  PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    name        VARCHAR(80)  NOT NULL,
    slug        VARCHAR(80)  UNIQUE NOT NULL,
    icon        VARCHAR(10)  NOT NULL DEFAULT '📦',
    sort_order  INTEGER      NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_categories_slug ON categories(slug);
