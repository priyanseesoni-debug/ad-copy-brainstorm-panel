"""Application configuration loaded from environment variables."""

from functools import lru_cache
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings with no hardcoded credentials."""

    database_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"

    llm_temperature_copywriter: float = 0.9
    llm_temperature_critics: float = 0.2
    llm_temperature_moderator: float = 0.2

    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = ""
    port: int = 8000
    seed_on_startup: bool = True

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def get_normalized_database_url(self) -> str:
        """Normalize Postgres URL for SQLAlchemy and preserve/enforce sslmode for Neon."""
        raw = self.database_url.strip()
        if not raw:
            return ""

        if raw.startswith("postgres://"):
            raw = "postgresql://" + raw[len("postgres://") :]

        # Use psycopg2 if available (Docker/Python 3.12), otherwise psycopg v3 (local/Python 3.15)
        if raw.startswith("postgresql://"):
            try:
                import psycopg2  # noqa: F401
            except ImportError:
                try:
                    import psycopg  # noqa: F401
                    raw = "postgresql+psycopg://" + raw[len("postgresql://") :]
                except ImportError:
                    pass

        parsed = urlparse(raw)
        if parsed.scheme.startswith("postgresql") and "neon.tech" in (parsed.hostname or ""):
            query = parse_qs(parsed.query)
            if "sslmode" not in query:
                query["sslmode"] = ["require"]
            raw = urlunparse(parsed._replace(query=urlencode(query, doseq=True)))

        return raw

    def get_cors_origins(self) -> list[str]:
        """Build allowed CORS origins list from environment settings."""
        origins: list[str] = []
        if self.cors_origins.strip():
            origins.extend(
                origin.strip().rstrip("/")
                for origin in self.cors_origins.split(",")
                if origin.strip()
            )
        if self.frontend_url.strip():
            origins.append(self.frontend_url.strip().rstrip("/"))

        for local_origin in ("http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"):
            if local_origin not in origins:
                origins.append(local_origin)

        # Deduplicate while preserving order
        return list(dict.fromkeys(origins))


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
