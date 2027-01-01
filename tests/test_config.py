import pytest

from forgeops.config import Settings


def test_settings_read_local_environment_overrides(monkeypatch, tmp_path):
    database_path = tmp_path / "custom.sqlite3"
    monkeypatch.setenv("FORGEOPS_DATABASE_PATH", str(database_path))
    monkeypatch.setenv("FORGEOPS_LOG_LEVEL", "debug")

    settings = Settings.from_env()

    assert settings.database_path == database_path
    assert settings.log_level == "DEBUG"


def test_settings_reject_unsupported_log_level(monkeypatch):
    monkeypatch.setenv("FORGEOPS_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValueError, match="Unsupported log level"):
        Settings.from_env()
