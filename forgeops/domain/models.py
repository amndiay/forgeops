"""Validated domain models for synthetic inventory records."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ServiceState(StrEnum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    FAILED = "failed"


class EnvironmentRegistration(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    description: str = Field(default="", max_length=256)


class Environment(EnvironmentRegistration):
    pass


class ServiceRegistration(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    environment: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$",
    )


class Service(BaseModel):
    id: UUID
    name: str
    environment: str
    state: ServiceState = ServiceState.STOPPED


class ServiceStatusUpdate(BaseModel):
    state: ServiceState


class InventorySnapshot(BaseModel):
    environments: list[Environment]
    services: list[Service]
