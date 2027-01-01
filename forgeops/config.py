"""Local application configuration."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_path: Path = Path("forgeops.sqlite3")
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> Settings:
        database_path = Path(os.environ.get("FORGEOPS_DATABASE_PATH", "forgeops.sqlite3"))
        log_level = os.environ.get("FORGEOPS_LOG_LEVEL", "INFO").upper()
        if log_level not in logging.getLevelNamesMapping():
            raise ValueError(f"Unsupported log level: {log_level}")
        return cls(database_path=database_path, log_level=log_level)
