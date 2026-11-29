
from pydantic_settings import BaseSettings
from pydantic import model_validator
from typing import Optional


class Settings(BaseSettings):
    # Database settings
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "ai_ops"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432
    POSTGRES_URL: Optional[str] = None
    DATABASE_URL: Optional[str] = None

    # Optional AI integration
    GEMINI_API_KEY: Optional[str] = None

    # Optional AWS integration
    AWS_REGION: str = "us-east-1"
    S3_BUCKET: Optional[str] = None

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }

    @model_validator(mode="after")
    def build_postgres_url(self):
        if self.DATABASE_URL and not self.POSTGRES_URL:
            self.POSTGRES_URL = self.DATABASE_URL
        elif not self.POSTGRES_URL:
            self.POSTGRES_URL = (
                f"postgresql+psycopg2://{self.POSTGRES_USER}:"
                f"{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:"
                f"{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        if not self.DATABASE_URL:
            self.DATABASE_URL = self.POSTGRES_URL
        return self


settings = Settings()
