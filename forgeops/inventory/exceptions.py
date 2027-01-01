"""Expected inventory operation errors."""


class ForgeOpsError(Exception):
    """Base class for expected ForgeOps errors."""


class DuplicateResourceError(ForgeOpsError):
    """Raised when a resource name is already registered."""


class ResourceNotFoundError(ForgeOpsError):
    """Raised when a requested resource does not exist."""
