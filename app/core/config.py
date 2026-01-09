import os

def _bool(name: str, default: str = "False") -> bool:
    v = os.getenv(name, default)
    return str(v).lower() in ("1", "true", "yes", "y", "on")

class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Orkio API")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", os.getenv("ENV", "production"))
    DEBUG: bool = _bool("DEBUG", "False")

    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8080"))

    # Auth / JWT
    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-me")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # DB
    DATABASE_URL: str | None = os.getenv("DATABASE_URL")
    AUTO_MIGRATE: bool = _bool("AUTO_MIGRATE", "True")

    # CORS
    ALLOWED_ORIGINS: str = os.getenv("ALLOWED_ORIGINS", "*")

    # OpenAI
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_EMBEDDING_MODEL: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")

settings = Settings()
