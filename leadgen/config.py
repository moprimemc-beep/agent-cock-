from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DEFAULT_CONFIG_PATH = BASE_DIR / "config.yaml"


@dataclass
class Settings:
    database_url: str
    log_level: str
    smtp_host: str | None
    smtp_port: int
    smtp_user: str | None
    smtp_password: str | None
    smtp_from_email: str | None
    smtp_from_name: str | None
    google_places_api_key: str | None
    raw_config: dict[str, Any] = field(default_factory=dict)

    @property
    def research(self) -> dict[str, Any]:
        return self.raw_config.get("research", {})

    @property
    def analysis(self) -> dict[str, Any]:
        return self.raw_config.get("analysis", {})

    @property
    def scoring(self) -> dict[str, Any]:
        return self.raw_config.get("scoring", {})

    @property
    def email(self) -> dict[str, Any]:
        return self.raw_config.get("email", {})

    @property
    def compliance(self) -> dict[str, Any]:
        return self.raw_config.get("compliance", {})

    @property
    def schedule(self) -> dict[str, Any]:
        return self.raw_config.get("schedule", {})


def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Konfigurationsdatei nicht gefunden: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_settings(config_path: Path | str = DEFAULT_CONFIG_PATH) -> Settings:
    raw_config = load_config(config_path)
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///data/leads.db"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        smtp_host=os.getenv("SMTP_HOST") or None,
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER") or None,
        smtp_password=os.getenv("SMTP_PASSWORD") or None,
        smtp_from_email=os.getenv("SMTP_FROM_EMAIL") or None,
        smtp_from_name=os.getenv("SMTP_FROM_NAME") or None,
        google_places_api_key=os.getenv("GOOGLE_PLACES_API_KEY") or None,
        raw_config=raw_config,
    )
