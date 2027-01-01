# ForgeOps – Local Infrastructure Lifecycle Orchestrator

ForgeOps is a local-first Python application for keeping a synthetic inventory
of services and environments and simulating basic service state changes. It
stores data in a local SQLite database and runs without Docker, cloud services,
external accounts, or connections to infrastructure.

## Requirements

- Python 3.12+

## Install

Create and activate a virtual environment, then install the project and its
development tools:

```shell
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Run

Start the REST API locally:

```shell
uvicorn forgeops.api:app --host 127.0.0.1 --port 8000
```

The interactive API documentation is available at `http://127.0.0.1:8000/docs`.
The default database file is `forgeops.sqlite3` in the current directory.
Set `FORGEOPS_DATABASE_PATH` to choose another local database file, and
`FORGEOPS_LOG_LEVEL` to change the log level.

The CLI provides the same local inventory operations:

```shell
forgeops environment add demo
forgeops service add sample-api demo
forgeops service list
forgeops service status <service-id> running
forgeops inventory-export
```

`service-add` requires an environment to exist first. Service names must be
unique within an environment; environment names are unique. Valid states are
`stopped`, `starting`, `running`, and `failed`.

## Architecture

- `forgeops.domain.models` defines validated Pydantic domain and input models.
- `forgeops.inventory.manager` owns SQLite persistence and inventory operations.
- `forgeops.environments.manager` presents focused environment registration
  and listing operations over the shared inventory persistence boundary.
- `forgeops.config` loads local settings; `forgeops.logging_config` configures
  application logging.
- `forgeops.api` exposes the inventory through a small FastAPI app and accepts
  an injected inventory manager for testability.
- `forgeops.cli` exposes local inventory commands through Typer.
- `tests/` exercises validation, persistence behavior, API routes, and CLI use.

The inventory manager is the persistence boundary shared by both interfaces;
the environment manager keeps environment use focused. SQLite constraints
provide a final duplicate check in addition to
domain-level validation; domain exceptions are translated into useful API and
CLI errors.

## Development

```shell
pytest
ruff check .
```

## Scope and limitations

All data is user-created synthetic demonstration data stored locally. ForgeOps
only records environments and service names and simulates service state labels;
it does not start, stop, inspect, or connect to real services or infrastructure.
The initial version has no authentication, remote database support, deletion,
or concurrent lifecycle orchestration. Keep the API bound to loopback for local
use.

## License

ForgeOps is licensed under the [MIT License](LICENSE).
