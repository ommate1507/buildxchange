-- Migration 008: Create otp_codes table

CREATE TABLE IF NOT EXISTS otp_codes (
    id          VARCHAR(36)  PRIMARY KEY DEFAULT uuid_generate_v4()::text,
    identifier  VARCHAR(200) NOT NULL,   -- email or phone number
    code        VARCHAR(10)  NOT NULL,
    used        BOOLEAN      NOT NULL DEFAULT FALSE,
    expires_at  TIMESTAMPTZ  NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_otp_identifier ON otp_codes(identifier);

-- Auto-delete expired OTPs (optional — run as cron or pg_cron)
-- DELETE FROM otp_codes WHERE expires_at < NOW();
