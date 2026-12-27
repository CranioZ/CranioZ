"""Types and host contract for the material preview menu."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol, runtime_checkable


class PreviewShape(StrEnum):
    """Geometry used by the material preview sample."""

    CUBE = "cube"
    SPHERE = "sphere"
    CYLINDER = "cylinder"


class PreviewBackground(StrEnum):
    """Backdrop used by the material preview sample."""

    WHITE = "white"
    BLACK = "black"
    GRAY = "gray"
    CHECKERBOARD = "checkerboard"
    CHECKERBOARD_BLACK = "checkerboard_black"


@runtime_checkable
class PreviewMaterialMenuHost(Protocol):
    """Presentation state consumed by the preview menu action provider."""

    def preview_shape(self) -> PreviewShape: ...

    def set_preview_shape(self, shape: PreviewShape) -> None: ...

    def preview_background(self) -> PreviewBackground: ...

    def set_preview_background(self, background: PreviewBackground) -> None: ...


__all__ = [
    "PreviewBackground",
    "PreviewMaterialMenuHost",
    "PreviewShape",
]
