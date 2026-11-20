import os
from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    # Database settings
    POSTGRES_USER: str = Field(..., env='POSTGRES_USER')
    POSTGRES_PASSWORD: str = Field(..., env='POSTGRES_PASSWORD')
    POSTGRES_DB: str = Field(..., env='POSTGRES_DB')
    POSTGRES_HOST: str = Field('db', env='POSTGRES_HOST')
    POSTGRES_PORT: int = Field(5432, env='POSTGRES_PORT')
    POSTGRES_URL: str = None

    # Gemini API key
    GEMINI_API_KEY: str = Field(..., env='GEMINI_API_KEY')

    # AWS settings (placeholders)
    AWS_REGION: str = Field('us-east-1', env='AWS_REGION')
    S3_BUCKET: str = Field(..., env='S3_BUCKET')

    class Config:
        env_file = os.path.join(os.path.dirname(__file__), '..', '..', '..', '.env')
        env_file_encoding = 'utf-8'

    def __post_init__(self):
        # Build PostgreSQL connection URL if not supplied
        if not self.POSTGRES_URL:
            self.POSTGRES_URL = (
                f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )

settings = Settings()
