from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    APP_NAME: str = "Social Eagle Roaster AI"
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "change-me"
    SCHEDULER_ENABLED: bool = True

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/social_eagle_roaster"
    POSTGRES_DB: str = "social_eagle_roaster"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"

    # Auth seed
    ADMIN_DEFAULT_EMAIL: str = "admin@socialeagle.ai"
    ADMIN_DEFAULT_PASSWORD: str = "change-me-now"
    ADMIN_DEFAULT_NAME: str = "Social Eagle Admin"

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # GitHub
    GITHUB_TOKEN: str = ""
    GITHUB_API_BASE: str = "https://api.github.com"

    # SMTP
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@socialeagle.ai"
    SMTP_FROM_NAME: str = "Social Eagle AI"

    # App URLs
    BASE_URL: str = "http://localhost:8000"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
