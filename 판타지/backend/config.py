from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    google_api_key: str = ""
    openai_api_key: str = ""

    system_name: str = "Fantasy Novel Automation System"

    database_url: str = str(Path(__file__).parent.parent / "data" / "fantasy_novel.db")
    export_dir: str = str(Path(__file__).parent.parent / "data" / "exports")

    claude_model: str = "claude-sonnet-4-5-20250929"
    claude_model_heavy: str = "claude-opus-4-7"
    gemini_model: str = "gemini-2.5-pro"
    gemini_model_fast: str = "gemini-2.5-flash"
    openai_model: str = "gpt-4.1"
    openai_model_fast: str = "gpt-4.1-mini"

    max_tokens_chapter: int = 16384
    max_tokens_summary: int = 1024
    max_tokens_review: int = 4096

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
