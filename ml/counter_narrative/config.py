import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class CounterNarrativeConfig(BaseSettings):
    """Configuration layer for Phase 2 Real-Time Evidence Verification & Counter-Narratives."""

    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20240620-v1:0"
    brave_search_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_prefix="",
    )


def get_config() -> CounterNarrativeConfig:
    """Get a configuration instance populated from environment variables."""
    return CounterNarrativeConfig(
        aws_region=os.getenv("AWS_REGION", "us-east-1"),
        bedrock_model_id=os.getenv(
            "BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0"
        ),
        brave_search_api_key=os.getenv("BRAVE_SEARCH_API_KEY", ""),
    )


config = get_config()
