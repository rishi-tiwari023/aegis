import os
from typing import List


class APIConfig:
    """Configuration class for AEGIS FastAPI API layer."""

    def __init__(self):
        self.host: str = os.getenv("API_HOST", "127.0.0.1")
        self.port: int = int(os.getenv("API_PORT", "8000"))

        origins_env = os.getenv("ALLOWED_ORIGINS")
        if origins_env:
            self.allowed_origins: List[str] = [
                o.strip() for o in origins_env.split(",") if o.strip()
            ]
        else:
            self.allowed_origins: List[str] = [
                "http://localhost:3000",
                "http://localhost:5173",
                "http://localhost:5174",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:5174",
            ]

        self.request_timeout: float = float(os.getenv("REQUEST_TIMEOUT", "60.0"))
        self.max_text_length: int = int(os.getenv("MAX_TEXT_LENGTH", "5000"))
        self.rate_limit_requests: int = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
        self.rate_limit_window: float = float(os.getenv("RATE_LIMIT_WINDOW", "60.0"))
        self.environment: str = os.getenv(
            "APP_ENV", os.getenv("ENVIRONMENT", "development")
        )


api_config = APIConfig()
