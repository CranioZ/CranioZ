"""Configuration persistence adapters.

This package translates I/O, JSON, and migration failures into the
configuration store error family and must not depend on UI, editors, or
modules.
"""

from cranioz.infrastructure.configuration.filesystem_store import (
    APPLICATION_DIR_NAME,
    MACHINE_DIR_NAME,
    FilesystemConfigurationStore,
    FilesystemConfigurationStoreProvider,
)
from cranioz.infrastructure.configuration.in_memory_store import (
    InMemoryConfigurationStore,
    InMemoryConfigurationStoreProvider,
)

__all__ = [
    "APPLICATION_DIR_NAME",
    "MACHINE_DIR_NAME",
    "FilesystemConfigurationStore",
    "FilesystemConfigurationStoreProvider",
    "InMemoryConfigurationStore",
    "InMemoryConfigurationStoreProvider",
]
