import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    base_url: str
    model: str
    api_key: str
    api_mode: str
    embedding_model: str


def load_settings() -> Settings:
    load_dotenv()

    base_url = os.getenv("LLM_BASE_URL", "https://api.avalai.ir/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "").strip()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    api_mode = os.getenv("LLM_API_MODE", "responses").strip().lower()
    embedding_model = os.getenv(
        "EMBEDDING_MODEL", "text-embedding-3-small"
    ).strip()

    if not model:
        raise ValueError("LLM_MODEL is missing from .env")
    if not api_key:
        raise ValueError("LLM_API_KEY is missing from .env")
    if api_mode not in {"responses", "chat_completions"}:
        raise ValueError("LLM_API_MODE must be 'responses' or 'chat_completions'")

    return Settings(
        base_url=base_url,
        model=model,
        api_key=api_key,
        api_mode=api_mode,
        embedding_model=embedding_model,
    )
