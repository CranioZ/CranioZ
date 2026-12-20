"""Material domain package.

Defines Material Definition, Material Assignment, Material Classification,
and related value objects for the Material System.
"""

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
    VisualProperties,
)
from cranioz.domain.material.library import ProjectMaterialLibrary

__all__ = [
    "MaterialAssignment",
    "MaterialClassification",
    "MaterialDefinition",
    "MaterialOrigin",
    "MaterialProvenance",
    "MechanicalProperties",
    "ProjectMaterialLibrary",
    "VisualProperties",
]
