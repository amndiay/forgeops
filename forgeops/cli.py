"""Typer command-line interface for local inventory operations."""

from __future__ import annotations

import json
from collections.abc import Callable
from uuid import UUID

import typer
from pydantic import ValidationError

from forgeops.config import Settings
from forgeops.domain.models import EnvironmentRegistration, ServiceRegistration, ServiceState
from forgeops.environments.manager import EnvironmentManager
from forgeops.inventory.exceptions import ForgeOpsError
from forgeops.inventory.manager import InventoryManager
from forgeops.logging_config import configure_logging

app = typer.Typer(help="Manage a local synthetic ForgeOps inventory.")
environment_app = typer.Typer(help="Manage synthetic environments.")
service_app = typer.Typer(help="Manage synthetic services.")
app.add_typer(environment_app, name="environment")
app.add_typer(service_app, name="service")


def _with_manager[T](operation: Callable[[InventoryManager], T]) -> T:
    settings = Settings.from_env()
    configure_logging(settings)
    try:
        with InventoryManager(settings.database_path) as inventory:
            return operation(inventory)
    except ForgeOpsError as exc:
        raise typer.BadParameter(str(exc)) from exc
    except ValidationError as exc:
        raise typer.BadParameter(str(exc)) from exc


@environment_app.command("add")
def add_environment(name: str, description: str = "") -> None:
    environment = _with_manager(
        lambda inventory: EnvironmentManager(inventory).register(
            EnvironmentRegistration(name=name, description=description)
        )
    )
    typer.echo(environment.model_dump_json())


@environment_app.command("list")
def list_environments() -> None:
    environments = _with_manager(lambda inventory: EnvironmentManager(inventory).list())
    typer.echo(json.dumps([item.model_dump(mode="json") for item in environments], indent=2))


@service_app.command("add")
def add_service(name: str, environment: str) -> None:
    service = _with_manager(
        lambda inventory: inventory.register_service(
            ServiceRegistration(name=name, environment=environment)
        )
    )
    typer.echo(service.model_dump_json())


@service_app.command("list")
def list_services(environment: str | None = None) -> None:
    services = _with_manager(lambda inventory: inventory.list_services(environment))
    typer.echo(json.dumps([item.model_dump(mode="json") for item in services], indent=2))


@service_app.command("status")
def update_service_status(service_id: UUID, state: ServiceState) -> None:
    service = _with_manager(lambda inventory: inventory.update_service_status(service_id, state))
    typer.echo(service.model_dump_json())


@app.command("inventory-export")
def export_inventory() -> None:
    snapshot = _with_manager(lambda inventory: inventory.export_inventory())
    typer.echo(snapshot.model_dump_json(indent=2))
