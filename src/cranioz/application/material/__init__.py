"""Material application contracts, commands, and service."""

from cranioz.application.material.catalog import (
    BuiltinMaterialCatalog,
    builtin_material_catalog,
)
from cranioz.application.material.commands import (
    AssignMaterialCommand,
    CreateMaterialDefinitionCommand,
    DeleteMaterialDefinitionCommand,
    RemoveMaterialAssignmentCommand,
    UpdateMaterialDefinitionCommand,
)
from cranioz.application.material.contracts import MaterialApplicationService
from cranioz.application.material.identity import new_project_material_id
from cranioz.application.material.service import ProjectMaterialService

__all__ = [
    "AssignMaterialCommand",
    "BuiltinMaterialCatalog",
    "CreateMaterialDefinitionCommand",
    "DeleteMaterialDefinitionCommand",
    "MaterialApplicationService",
    "ProjectMaterialService",
    "RemoveMaterialAssignmentCommand",
    "UpdateMaterialDefinitionCommand",
    "builtin_material_catalog",
    "new_project_material_id",
]
