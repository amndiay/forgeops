"""SQLite-backed inventory operations."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock
from uuid import UUID, uuid4

from forgeops.domain.models import (
    Environment,
    EnvironmentRegistration,
    InventorySnapshot,
    Service,
    ServiceRegistration,
    ServiceState,
)
from forgeops.inventory.exceptions import DuplicateResourceError, ResourceNotFoundError


class InventoryManager:
    """Persist environments and synthetic service lifecycle states in SQLite."""

    def __init__(self, database_path: Path | str) -> None:
        path = str(database_path)
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._lock = RLock()
        self._initialize_schema()

    def __enter__(self) -> InventoryManager:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def register_environment(self, request: EnvironmentRegistration) -> Environment:
        with self._lock:
            try:
                self._connection.execute(
                    "INSERT INTO environments (name, description) VALUES (?, ?)",
                    (request.name, request.description),
                )
                self._connection.commit()
            except sqlite3.IntegrityError as exc:
                self._connection.rollback()
                raise DuplicateResourceError(
                    f"Environment '{request.name}' is already registered"
                ) from exc
        return Environment(name=request.name, description=request.description)

    def list_environments(self) -> list[Environment]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT name, description FROM environments ORDER BY name"
            ).fetchall()
        return [Environment(name=row["name"], description=row["description"]) for row in rows]

    def register_service(self, request: ServiceRegistration) -> Service:
        service_id = uuid4()
        with self._lock:
            environment = self._connection.execute(
                "SELECT 1 FROM environments WHERE name = ?", (request.environment,)
            ).fetchone()
            if environment is None:
                raise ResourceNotFoundError(
                    f"Environment '{request.environment}' is not registered"
                )
            try:
                self._connection.execute(
                    """
                    INSERT INTO services (id, name, environment, state)
                    VALUES (?, ?, ?, ?)
                    """,
                    (str(service_id), request.name, request.environment, ServiceState.STOPPED),
                )
                self._connection.commit()
            except sqlite3.IntegrityError as exc:
                self._connection.rollback()
                raise DuplicateResourceError(
                    f"Service '{request.name}' is already registered "
                    f"in environment '{request.environment}'"
                ) from exc
        return Service(
            id=service_id,
            name=request.name,
            environment=request.environment,
            state=ServiceState.STOPPED,
        )

    def list_services(self, environment: str | None = None) -> list[Service]:
        with self._lock:
            if environment is None:
                rows = self._connection.execute(
                    """
                    SELECT id, name, environment, state FROM services
                    ORDER BY environment, name
                    """
                ).fetchall()
            else:
                rows = self._connection.execute(
                    """
                    SELECT id, name, environment, state FROM services
                    WHERE environment = ? ORDER BY name
                    """,
                    (environment,),
                ).fetchall()
        return [self._service_from_row(row) for row in rows]

    def update_service_status(self, service_id: UUID, state: ServiceState) -> Service:
        with self._lock:
            cursor = self._connection.execute(
                "UPDATE services SET state = ? WHERE id = ?",
                (state, str(service_id)),
            )
            if cursor.rowcount == 0:
                self._connection.rollback()
                raise ResourceNotFoundError(f"Service '{service_id}' is not registered")
            self._connection.commit()
            row = self._connection.execute(
                "SELECT id, name, environment, state FROM services WHERE id = ?",
                (str(service_id),),
            ).fetchone()
        return self._service_from_row(row)

    def export_inventory(self) -> InventorySnapshot:
        return InventorySnapshot(
            environments=self.list_environments(),
            services=self.list_services(),
        )

    def _initialize_schema(self) -> None:
        with self._lock:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS environments (
                    name TEXT PRIMARY KEY,
                    description TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS services (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    environment TEXT NOT NULL REFERENCES environments(name),
                    state TEXT NOT NULL CHECK (
                        state IN ('stopped', 'starting', 'running', 'failed')
                    ),
                    UNIQUE (name, environment)
                );
                """
            )
            self._connection.commit()

    @staticmethod
    def _service_from_row(row: sqlite3.Row) -> Service:
        return Service(
            id=UUID(row["id"]),
            name=row["name"],
            environment=row["environment"],
            state=ServiceState(row["state"]),
        )
