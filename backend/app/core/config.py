import os
from typing import List, Union

from dotenv import load_dotenv
from pydantic import AnyHttpUrl, validator
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


def parse_int(val: str, default: int) -> int:
    return int(val) if val and val.strip() else default


def parse_float(val: str, default: float) -> float:
    return float(val) if val and val.strip() else default


class Settings(BaseSettings):
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "Aegis Backend")
    API_V1_STR: str = os.getenv("API_V1_STR", "/api/v1")

    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []

    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(
        cls, v: Union[str, List[str]]
    ) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # JWT Authentication
    SECRET_KEY: str = os.getenv("SECRET_KEY")
    ALGORITHM: str = os.getenv("ALGORITHM")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = parse_int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", ""), 11520
    )

    # MongoDB Setup
    MONGODB_URI: str = os.getenv("MONGODB_URI")
    MONGO_DB_NAME: str = os.getenv("MONGO_DB_NAME")

    # ChromaDB Setup
    CHROMADB_HOST: str = os.getenv("CHROMADB_HOST")
    CHROMADB_PORT: int = parse_int(os.getenv("CHROMADB_PORT", ""), 8000)
    CHROMADB_COLLECTION_NAME: str = os.getenv(
        "CHROMADB_COLLECTION_NAME", "fact_checking"
    )

    # RAG Settings
    RAG_CACHE_TTL_SECONDS: int = int(
        os.getenv("RAG_CACHE_TTL_SECONDS", "3600")
    )

    # Model Setup
    MODEL_DIR: str = os.getenv("MODEL_DIR", "models")
    MODEL_DEFAULT_VERSION: str = os.getenv("MODEL_DEFAULT_VERSION", "v1")
    MODEL_INFERENCE_TIMEOUT: float = parse_float(
        os.getenv("MODEL_INFERENCE_TIMEOUT", ""), 30.0
    )

    # Connectors Setup
    TELEGRAM_API_ID: int = parse_int(os.getenv("TELEGRAM_API_ID", ""), 0)
    TELEGRAM_API_HASH: str = os.getenv("TELEGRAM_API_HASH", "")
    TELEGRAM_CHANNELS: str = os.getenv("TELEGRAM_CHANNELS", "")

    TWITTER_BEARER_TOKEN: str = os.getenv("TWITTER_BEARER_TOKEN", "")
    TWITTER_KEYWORDS: str = os.getenv("TWITTER_KEYWORDS", "")

    IMAP_HOST: str = os.getenv("IMAP_HOST", "")
    IMAP_PORT: int = parse_int(os.getenv("IMAP_PORT", ""), 993)
    IMAP_USER: str = os.getenv("IMAP_USER", "")
    IMAP_PASSWORD: str = os.getenv("IMAP_PASSWORD", "")

    ENABLED_CONNECTORS: str = os.getenv("ENABLED_CONNECTORS", "")

    # Alerts & Notifications Setup
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = parse_int(os.getenv("SMTP_PORT", ""), 587)
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    EMAIL_FROM: str = os.getenv("EMAIL_FROM", "alerts@aegis.local")

    RISK_THRESHOLD_MEDIUM: int = parse_int(
        os.getenv("RISK_THRESHOLD_MEDIUM", ""), 30
    )
    RISK_THRESHOLD_HIGH: int = parse_int(
        os.getenv("RISK_THRESHOLD_HIGH", ""), 70
    )
    RISK_THRESHOLD_CRITICAL: int = parse_int(
        os.getenv("RISK_THRESHOLD_CRITICAL", ""), 90
    )
    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=True, extra="ignore"
    )


settings = Settings()
