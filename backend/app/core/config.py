import os
from pydantic_settings import BaseSettings
from pydantic import Field, model_validator
from typing import Optional

class Settings(BaseSettings):
    # Database settings
    POSTGRES_USER: str = Field(..., env='POSTGRES_USER')
    POSTGRES_PASSWORD: str = Field(..., env='POSTGRES_PASSWORD')
    POSTGRES_DB: str = Field(..., env='POSTGRES_DB')
    POSTGRES_HOST: str = Field('db', env='POSTGRES_HOST')
    POSTGRES_PORT: int = Field(5432, env='POSTGRES_PORT')
    POSTGRES_URL: Optional[str] = None

    # Gemini API key
    GEMINI_API_KEY: str = Field(..., env='GEMINI_API_KEY')

    # AWS settings (placeholders)
    AWS_REGION: str = Field('us-east-1', env='AWS_REGION')
    S3_BUCKET: str = Field(..., env='S3_BUCKET')

    class Config:
        env_file = os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env')
        env_file_encoding = 'utf-8'

    @model_validator(mode='after')
    def build_postgres_url(cls, values):
        if not values.POSTGRES_URL:
            values.POSTGRES_URL = (
                f"postgresql+psycopg2://{values.POSTGRES_USER}:{values.POSTGRES_PASSWORD}"
                f"@{values.POSTGRES_HOST}:{values.POSTGRES_PORT}/{values.POSTGRES_DB}"
            )
        return values

settings = Settings()





