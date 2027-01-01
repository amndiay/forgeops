from uuid import uuid4

import pytest
from pydantic import ValidationError

from forgeops.domain.models import EnvironmentRegistration, ServiceRegistration, ServiceState
from forgeops.inventory.exceptions import DuplicateResourceError, ResourceNotFoundError
from forgeops.inventory.manager import InventoryManager


@pytest.fixture
def inventory(tmp_path):
    with InventoryManager(tmp_path / "inventory.sqlite3") as manager:
        yield manager


def test_environment_registration_and_duplicate_detection(inventory):
    request = EnvironmentRegistration(name="demo", description="Synthetic demo")

    registered = inventory.register_environment(request)

    assert registered.model_dump() == request.model_dump()
    assert [item.model_dump() for item in inventory.list_environments()] == [request.model_dump()]
    with pytest.raises(DuplicateResourceError):
        inventory.register_environment(request)


def test_service_registration_listing_and_scoping(inventory):
    inventory.register_environment(EnvironmentRegistration(name="demo"))
    inventory.register_environment(EnvironmentRegistration(name="test"))

    demo_service = inventory.register_service(
        ServiceRegistration(name="sample-api", environment="demo")
    )
    test_service = inventory.register_service(
        ServiceRegistration(name="sample-api", environment="test")
    )

    assert demo_service.state is ServiceState.STOPPED
    assert inventory.list_services("demo") == [demo_service]
    assert inventory.list_services() == [demo_service, test_service]
    with pytest.raises(DuplicateResourceError):
        inventory.register_service(ServiceRegistration(name="sample-api", environment="demo"))


def test_service_registration_requires_known_environment(inventory):
    with pytest.raises(ResourceNotFoundError, match="not registered"):
        inventory.register_service(ServiceRegistration(name="sample-api", environment="missing"))


@pytest.mark.parametrize("name", ["", "not valid", "bad/name"])
def test_invalid_resource_names_are_rejected(name):
    with pytest.raises(ValidationError):
        EnvironmentRegistration(name=name)


def test_service_status_management_and_missing_service(inventory):
    inventory.register_environment(EnvironmentRegistration(name="demo"))
    service = inventory.register_service(ServiceRegistration(name="sample-api", environment="demo"))

    updated = inventory.update_service_status(service.id, ServiceState.RUNNING)

    assert updated.state is ServiceState.RUNNING
    with pytest.raises(ResourceNotFoundError):
        inventory.update_service_status(uuid4(), ServiceState.FAILED)


def test_inventory_export_serializes_records(inventory):
    inventory.register_environment(EnvironmentRegistration(name="demo"))
    inventory.register_service(ServiceRegistration(name="sample-api", environment="demo"))

    exported = inventory.export_inventory().model_dump(mode="json")

    assert exported["environments"] == [{"name": "demo", "description": ""}]
    assert exported["services"][0]["name"] == "sample-api"
    assert exported["services"][0]["state"] == "stopped"
    assert exported["services"][0]["id"]


def test_inventory_persists_between_manager_instances(tmp_path):
    database_path = tmp_path / "persistent.sqlite3"
    with InventoryManager(database_path) as first:
        first.register_environment(EnvironmentRegistration(name="demo"))

    with InventoryManager(database_path) as second:
        assert [item.name for item in second.list_environments()] == ["demo"]
