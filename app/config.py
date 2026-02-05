# app/config.py
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI Annotation Bot", alias="APP_NAME")
    database_url: str = Field(default="sqlite+aiosqlite:///./data/annotations.db", alias="DATABASE_URL")

    llm_base_url: str = Field(default="https://api.openai.com/v1", alias="LLM_BASE_URL")
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")

    suggestion_temperature: float = Field(default=0.0, alias="SUGGESTION_TEMPERATURE")
    suggestion_top_p: float = Field(default=1.0, alias="SUGGESTION_TOP_P")
    suggestion_max_tokens: int = Field(default=700, alias="SUGGESTION_MAX_TOKENS")


settings = Settings()
