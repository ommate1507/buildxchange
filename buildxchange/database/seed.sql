-- ============================================================
--  BuildXchange — Seed Data
--  Seeds categories only.
--  All user, listing, order data comes from real registrations.
--  Run AFTER schema.sql
-- ============================================================

INSERT INTO categories (id, name, slug, icon, sort_order) VALUES
    (uuid_generate_v4()::text, 'Cement',     'cement',     '🏗️', 1),
    (uuid_generate_v4()::text, 'Sand',        'sand',       '⛏️', 2),
    (uuid_generate_v4()::text, 'Steel',       'steel',      '⚙️', 3),
    (uuid_generate_v4()::text, 'Bricks',      'bricks',     '🧱', 4),
    (uuid_generate_v4()::text, 'Plumbing',    'plumbing',   '🔧', 5),
    (uuid_generate_v4()::text, 'Electrical',  'electrical', '⚡', 6),
    (uuid_generate_v4()::text, 'Paint',       'paint',      '🎨', 7),
    (uuid_generate_v4()::text, 'Glass',       'glass',      '🪟', 8),
    (uuid_generate_v4()::text, 'Tiles',       'tiles',      '🏠', 9),
    (uuid_generate_v4()::text, 'Wood',        'wood',       '🪵', 10),
    (uuid_generate_v4()::text, 'Other',       'other',      '📦', 99)
ON CONFLICT (slug) DO NOTHING;
