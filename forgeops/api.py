"""Minimal local REST API for the synthetic inventory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse

from forgeops.config import Settings
from forgeops.domain.models import (
    Environment,
    EnvironmentRegistration,
    InventorySnapshot,
    Service,
    ServiceRegistration,
    ServiceStatusUpdate,
)
from forgeops.environments.manager import EnvironmentManager
from forgeops.inventory.exceptions import DuplicateResourceError, ResourceNotFoundError
from forgeops.inventory.manager import InventoryManager
from forgeops.logging_config import configure_logging


def _get_inventory(request: Request) -> InventoryManager:
    return request.app.state.inventory_manager


InventoryDependency = Annotated[InventoryManager, Depends(_get_inventory)]


def _get_environment_manager(request: Request) -> EnvironmentManager:
    return request.app.state.environment_manager


EnvironmentDependency = Annotated[
    EnvironmentManager,
    Depends(_get_environment_manager),
]


def create_app(
    settings: Settings | None = None,
    manager: InventoryManager | None = None,
) -> FastAPI:
    configured_settings = settings or Settings.from_env()
    configure_logging(configured_settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        inventory = (
            manager if manager is not None else InventoryManager(configured_settings.database_path)
        )
        application.state.inventory_manager = inventory
        application.state.environment_manager = EnvironmentManager(inventory)
        try:
            yield
        finally:
            if manager is None:
                inventory.close()

    app = FastAPI(title="ForgeOps", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(DuplicateResourceError)
    async def duplicate_handler(_, exc: DuplicateResourceError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(ResourceNotFoundError)
    async def not_found_handler(_, exc: ResourceNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.get("/health", tags=["local"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/environments",
        response_model=Environment,
        status_code=status.HTTP_201_CREATED,
        tags=["inventory"],
    )
    def register_environment(
        request: EnvironmentRegistration,
        environments: EnvironmentDependency,
    ) -> Environment:
        return environments.register(request)

    @app.get("/environments", response_model=list[Environment], tags=["inventory"])
    def list_environments(
        environments: EnvironmentDependency,
    ) -> list[Environment]:
        return environments.list()

    @app.post(
        "/services",
        response_model=Service,
        status_code=status.HTTP_201_CREATED,
        tags=["inventory"],
    )
    def register_service(
        request: ServiceRegistration,
        inventory: InventoryDependency,
    ) -> Service:
        return inventory.register_service(request)

    @app.get("/services", response_model=list[Service], tags=["inventory"])
    def list_services(
        inventory: InventoryDependency,
        environment: str | None = None,
    ) -> list[Service]:
        return inventory.list_services(environment)

    @app.patch("/services/{service_id}/status", response_model=Service, tags=["inventory"])
    def update_service_status(
        service_id: UUID,
        request: ServiceStatusUpdate,
        inventory: InventoryDependency,
    ) -> Service:
        return inventory.update_service_status(service_id, request.state)

    @app.get("/inventory", response_model=InventorySnapshot, tags=["inventory"])
    def export_inventory(
        inventory: InventoryDependency,
    ) -> InventorySnapshot:
        return inventory.export_inventory()

    return app


app = create_app()
