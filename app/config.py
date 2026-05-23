"""
Application configuration via pydantic-settings.

Reads from environment variables and .env file.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql://cognispend:cognispend@localhost:5432/cognispend"

    # Application
    app_env: str = "development"
    debug: bool = True
    app_title: str = "CogniSpend"
    app_version: str = "0.1.0"

    # Scoring model
    scoring_model_version: str = "v1.0.0"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


# Singleton settings instance
settings = Settings()
