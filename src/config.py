from __future__ import annotations

from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="forbid", case_sensitive=False)

    relay_mode: Literal["mock", "live"] = "mock"
    relay_api_key: SecretStr = SecretStr("replace_me")
    relay_base_url: str = "https://api.pigeonrelay.dev"
    my_agent_id: str = "agent-me"
    allowed_counterpart_ids: str = ""
    openai_api_key: SecretStr | None = None
    llm_model: str = "gpt-4o"
    llm_confidence_threshold: float = Field(0.7, ge=0.0, le=1.0)
    max_counter_rounds: int = Field(3, ge=1, le=5)
    poll_interval_s: float = Field(5.0, gt=0.0, le=300.0)
    demo_stop_after_seconds: float = Field(15.0, ge=0.0)
    followup_nudge_after_hours: float = Field(48.0, gt=0.0)
    db_path: str = "state/agentware.db"
    dry_run: bool = False

    @field_validator("relay_base_url")
    @classmethod
    def must_be_https(cls, v: str) -> str:
        if not v.startswith("https://") and "localhost" not in v and "127.0.0.1" not in v:
            raise ValueError("relay_base_url must be https (or localhost)")
        return v

    @property
    def counterpart_set(self) -> frozenset[str]:
        return frozenset(x.strip() for x in self.allowed_counterpart_ids.split(",") if x.strip())


def get_settings() -> Settings:
    return Settings()
