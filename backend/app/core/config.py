from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Smart Building Digital Twin"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql+psycopg://smarttwin:smarttwin_pass@localhost:5432/smart_building_twin"

    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    SIMULATION_DEFAULT_SEED: int = 42
    SIMULATION_TICK_SECONDS: float = 1.0
    DEFAULT_ELECTRICITY_TARIFF: float = 0.18
    COMFORT_TEMP_MIN: float = 20.0
    COMFORT_TEMP_MAX: float = 25.5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
