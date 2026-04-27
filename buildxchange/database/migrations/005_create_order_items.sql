-- Migration 005: Create order_items table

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
