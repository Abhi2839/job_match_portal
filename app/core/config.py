from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Job Matching Portal"
    environment: str = "development"
    log_level: str = "INFO"
    kafka_bootstrap_servers: str = "localhost:29092"
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = (
        "postgresql+psycopg://jobmatch:replace-this-password@localhost:5432/job_matching"
    )
    mlflow_tracking_uri: str = "http://localhost:5000"
    upload_dir: str = "data/raw"
    max_upload_size_bytes: int = Field(default=10 * 1024 * 1024, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
