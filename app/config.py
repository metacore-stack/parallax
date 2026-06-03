from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:////app/data/store_intelligence.db"
    redis_url: str = "redis://localhost:6379"
    cors_origins: str = "http://localhost:3000"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
