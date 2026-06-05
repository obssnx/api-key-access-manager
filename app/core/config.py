import os

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    return int(raw)


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "API Key Access Manager")
    ENV: str = os.getenv("ENV", "dev")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./api_keys.db")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-only-jwt-secret")
    API_KEY_PEPPER: str = os.getenv("API_KEY_PEPPER", "dev-only-api-key-pepper")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = _env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
    AUTO_CREATE_TABLES: bool = _env_bool("AUTO_CREATE_TABLES", True)

    def validate_for_runtime(self) -> None:
        if self.ENV.lower() in {"prod", "production"}:
            weak_values = {
                "dev-only-jwt-secret",
                "dev-only-api-key-pepper",
                "change-this-jwt-secret-in-production",
                "change-this-api-key-pepper-in-production",
            }
            if self.JWT_SECRET in weak_values or self.API_KEY_PEPPER in weak_values:
                raise RuntimeError("Production requires strong JWT_SECRET and API_KEY_PEPPER values.")


settings = Settings()
settings.validate_for_runtime()
