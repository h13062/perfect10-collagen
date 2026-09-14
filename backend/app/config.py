"""Application settings, loaded from environment / .env file."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Auth (Sprints 1-5: local JWT scheme) ---
    jwt_secret: str = "dev-only-insecure-secret-change-me-before-sharing-0123456789"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    # bcrypt work factor. Tests lower this (via BCRYPT_ROUNDS=4) to stay fast.
    bcrypt_rounds: int = 12

    # --- CORS ---
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Seed data ---
    seed_admin_email: str = "admin@collagencrm.com"
    seed_admin_password: str = "admin1234"

    # --- QR attribution (Sprint 6) ---
    # Base URL encoded inside a rep's QR code, e.g. http://localhost:5173/r/<id>.
    # Point this at a tunnel URL (cloudflared/ngrok) to test scanning from a phone.
    public_base_url: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
