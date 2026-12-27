"""Action adapter for the material preview menu."""

from __future__ import annotations

from cranioz.ui.menus.base.actions import (
    MenuActionNotFoundError,
    MenuActionState,
)
from cranioz.ui.menus.preview_material.definition import (
    PREVIEW_BACKGROUND_ACTION_IDS,
    PREVIEW_SHAPE_ACTION_IDS,
)
from cranioz.ui.menus.preview_material.types import (
    PreviewBackground,
    PreviewMaterialMenuHost,
    PreviewShape,
)

_SHAPE_ACTION_VALUES: dict[str, PreviewShape] = {
    action_id: shape for shape, action_id in PREVIEW_SHAPE_ACTION_IDS.items()
}
_BACKGROUND_ACTION_VALUES: dict[str, PreviewBackground] = {
    action_id: background for background, action_id in PREVIEW_BACKGROUND_ACTION_IDS.items()
}


class PreviewMaterialMenuActionProvider:
    """Expose preview presentation options to the shared menu presentation."""

    def __init__(self, host: PreviewMaterialMenuHost) -> None:
        self._host = host

    def state(self, action_id: str) -> MenuActionState:
        shape = _SHAPE_ACTION_VALUES.get(action_id)
        if shape is not None:
            return MenuActionState(checked=self._host.preview_shape() is shape)
        background = _BACKGROUND_ACTION_VALUES.get(action_id)
        if background is not None:
            return MenuActionState(checked=self._host.preview_background() is background)
        raise MenuActionNotFoundError(action_id)

    def invoke(self, action_id: str) -> None:
        shape = _SHAPE_ACTION_VALUES.get(action_id)
        if shape is not None:
            self._host.set_preview_shape(shape)
            return
        background = _BACKGROUND_ACTION_VALUES.get(action_id)
        if background is not None:
            self._host.set_preview_background(background)
            return
        raise MenuActionNotFoundError(action_id)


__all__ = ["PreviewMaterialMenuActionProvider"]
