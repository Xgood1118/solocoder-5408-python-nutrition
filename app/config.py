import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    port: int = int(os.getenv("PORT", 8000))
    secret_key: str = os.getenv("SECRET_KEY", "nutrition-secret-key-change-in-production")
    access_token_expire_minutes: int = int(os.getenv("TOKEN_EXPIRE_MINUTES", 1440))
    algorithm: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()
