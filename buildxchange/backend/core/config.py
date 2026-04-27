from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME:    str = "BuildXchange"
    APP_VERSION: str = "2.0.0"
    DEBUG:       bool = True
    HOST:        str = "0.0.0.0"
    PORT:        int = 8000

    DATABASE_URL: str = "sqlite+aiosqlite:///./buildxchange.db"

    SECRET_KEY:                    str = "changeme_minimum_32_chars_long_abc123"
    ALGORITHM:                     str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES:   int = 10080   # 7 days

    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:5500,http://localhost:5500"

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    # Email
    SMTP_HOST:        str = "smtp.gmail.com"
    SMTP_PORT:        int = 587
    SMTP_USER:        str = ""
    SMTP_PASSWORD:    str = ""
    EMAIL_FROM_NAME:  str = "BuildXchange"

    # Twilio SMS
    TWILIO_ACCOUNT_SID:  str = ""
    TWILIO_AUTH_TOKEN:   str = ""
    TWILIO_PHONE_NUMBER: str = ""

    # Google Maps
    GOOGLE_MAPS_API_KEY: str = ""

    # ── Cashfree Payment Gateway ──────────────────────────────
    # Sign up at cashfree.com → Developers → API Keys
    CASHFREE_APP_ID:     str = ""    # e.g. CF100XXXXXXXXXXXX
    CASHFREE_SECRET_KEY: str = ""    # your secret key
    CASHFREE_ENV:        str = "TEST"  # TEST or PROD

    # ── URLs for payment redirects ────────────────────────────
    FRONTEND_URL: str = "http://localhost:5500"
    BACKEND_URL:  str = "http://localhost:8000"

    # AWS S3 (for image uploads in production)
    AWS_ACCESS_KEY_ID:     str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION:            str = "ap-south-1"
    AWS_BUCKET_NAME:       str = "buildxchange-media"

    class Config:
        env_file = ".env"
        extra    = "ignore"


settings = Settings()
