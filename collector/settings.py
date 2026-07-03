from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    api_key: str = "local-observe-key"
    db_path: Path = Path("data/observability.db")
    app_name: str = "ai-radar-observability"


def load_settings() -> Settings:
    return Settings(
        api_key=os.getenv("OBSERVABILITY_API_KEY", "local-observe-key"),
        db_path=Path(os.getenv("OBSERVABILITY_DB_PATH", "data/observability.db")),
        app_name=os.getenv("OBSERVABILITY_APP_NAME", "ai-radar-observability"),
    )
