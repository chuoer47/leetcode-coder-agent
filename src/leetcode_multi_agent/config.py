from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass
class Settings:
    backend: str = "stub"
    model: str = "qwen-plus"
    api_key: str = ""
    base_url: str = ""
    temperature: float = 0.2
    timeout_seconds: float = 8.0
    api_timeout_seconds: float = 60.0
    api_max_retries: int = 1
    data_dir: Path = Path("data")
    outputs_dir: Path = Path("outputs")
    db_path: Path = Path("data/practice.db")


def load_settings(backend_override: str | None = None, model_override: str | None = None) -> Settings:
    load_dotenv()

    data_dir = Path(os.getenv("LMA_DATA_DIR", "data"))
    outputs_dir = Path(os.getenv("LMA_OUTPUTS_DIR", "outputs"))
    db_path = Path(os.getenv("LMA_DB_PATH", str(data_dir / "practice.db")))

    settings = Settings(
        backend=(backend_override or os.getenv("LMA_BACKEND", "stub")).strip().lower(),
        model=(model_override or os.getenv("LLM_MODEL_ID", os.getenv("OPENAI_MODEL", "qwen-plus"))).strip(),
        api_key=os.getenv("LLM_API_KEY", os.getenv("OPENAI_API_KEY", "")).strip(),
        base_url=os.getenv("LLM_BASE_URL", os.getenv("OPENAI_BASE_URL", "")).strip(),
        temperature=float(os.getenv("LMA_TEMPERATURE", "0.2")),
        timeout_seconds=float(os.getenv("LMA_TIMEOUT_SECONDS", "8")),
        api_timeout_seconds=float(os.getenv("LMA_API_TIMEOUT_SECONDS", "60")),
        api_max_retries=int(os.getenv("LMA_API_MAX_RETRIES", "1")),
        data_dir=data_dir,
        outputs_dir=outputs_dir,
        db_path=db_path,
    )

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.outputs_dir.mkdir(parents=True, exist_ok=True)
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    return settings
