"""Focused environment operations backed by the inventory manager."""

from forgeops.domain.models import Environment, EnvironmentRegistration
from forgeops.inventory.manager import InventoryManager


class EnvironmentManager:
    """Expose environment operations without coupling callers to service inventory."""

    def __init__(self, inventory: InventoryManager) -> None:
        self._inventory = inventory

    def register(self, request: EnvironmentRegistration) -> Environment:
        return self._inventory.register_environment(request)

    def list(self) -> list[Environment]:
        return self._inventory.list_environments()
