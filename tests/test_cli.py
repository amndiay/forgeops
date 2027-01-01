import json

from typer.testing import CliRunner

from forgeops.cli import app


def test_cli_registers_and_lists_local_resources(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGEOPS_DATABASE_PATH", str(tmp_path / "cli.sqlite3"))
    runner = CliRunner()

    environment = runner.invoke(app, ["environment", "add", "demo"])
    service = runner.invoke(app, ["service", "add", "sample-api", "demo"])
    listing = runner.invoke(app, ["service", "list"])

    assert environment.exit_code == 0, environment.output
    assert service.exit_code == 0, service.output
    assert listing.exit_code == 0, listing.output
    assert json.loads(listing.output)[0]["name"] == "sample-api"


def test_cli_reports_duplicate_registration(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGEOPS_DATABASE_PATH", str(tmp_path / "cli.sqlite3"))
    runner = CliRunner()
    runner.invoke(app, ["environment", "add", "demo"])

    first = runner.invoke(app, ["service", "add", "sample-api", "demo"])
    duplicate = runner.invoke(app, ["service", "add", "sample-api", "demo"])

    assert first.exit_code == 0
    assert duplicate.exit_code != 0
    assert "already registered" in duplicate.output
