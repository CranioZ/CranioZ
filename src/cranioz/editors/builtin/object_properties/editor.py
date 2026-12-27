"""Object Properties Editor.

Provides contextual inspection and editing of properties associated with
objects and their active Scene instances. Property composition follows:

    Object Type + Properties + Resolved Capabilities + Restrictions
    + Application Context -> Available Property Definitions
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from cranioz.application.material.commands import (
    AssignMaterialCommand,
    RemoveMaterialAssignmentCommand,
)
from cranioz.application.scene.commands.scene_commands import (
    RenameObjectCommand,
    SetObjectColorCommand,
    SetObjectLockCommand,
    SetObjectOpacityCommand,
    SetObjectTagsCommand,
    SetObjectVisibilityCommand,
)
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.editors.builtin.object_properties.composer import PropertyComposer
from cranioz.editors.builtin.object_properties.model import (
    PropertyDefinition,
    PropertyGroup,
    PropertyValue,
)
from cranioz.editors.builtin.object_properties.widget import ObjectPropertiesWidget
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import OBJECT_PROPERTIES_EDITOR_ID

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher
    from cranioz.application.material.contracts import MaterialApplicationService
    from cranioz.application.selection.contracts import SelectionServicePort
    from cranioz.domain.scene.domain_object_store import DomainObjectStore

_logger = logging.getLogger(__name__)

__all__ = [
    "ObjectPropertiesEditor",
    "PropertyDefinition",
    "PropertyGroup",
    "PropertyValue",
]


class _ObjectPropertiesEditorSignals(QObject):
    """Qt signal carrier for ObjectPropertiesEditor."""

    scene_changed = Signal()
    edit_material_requested = Signal(str)


class ObjectPropertiesEditor(Editor):
    """Generic Editor for contextual object property inspection and editing.

    Does not own objects, geometry, materials, Scene state, or persistence.
    Mediates all updates through application contracts (``CommandDispatcher``).
    """

    def __init__(
        self,
        editor_id: str = OBJECT_PROPERTIES_EDITOR_ID,
        title: str = "Properties",
        *,
        domain_object_store: DomainObjectStore | None = None,
        selection_service: SelectionServicePort | None = None,
        command_dispatcher: CommandDispatcher | None = None,
        material_service: MaterialApplicationService | None = None,
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._property_signals = _ObjectPropertiesEditorSignals()
        self.scene_changed = self._property_signals.scene_changed
        self.edit_material_requested = self._property_signals.edit_material_requested
        self._context: EditorContext | None = None
        self._domain_object_store = domain_object_store
        self._selection_service = selection_service
        self._command_dispatcher = command_dispatcher
        self._material_service: MaterialApplicationService | None = material_service
        self._composer: PropertyComposer | None = (
            PropertyComposer(domain_object_store, material_service)
            if domain_object_store is not None
            else None
        )
        self._property_groups: tuple[PropertyGroup, ...] = ()
        self._active_object_ids: tuple[str, ...] = ()
        self._content: ObjectPropertiesWidget | None = None
        self._selection_connected = False

    # ----- Editor lifecycle -----------------------------------------

    def initialize(self, context: EditorContext) -> None:
        self._context = context
        if self._domain_object_store is None and context.domain_object_store is not None:
            self._domain_object_store = context.domain_object_store
        if self._selection_service is None and context.selection_service is not None:
            self._selection_service = context.selection_service
        if self._command_dispatcher is None and context.command_dispatcher is not None:
            self._command_dispatcher = context.command_dispatcher
        if self._material_service is None and context.material_service is not None:
            self._material_service = context.material_service
        if self._domain_object_store is not None:
            self._composer = PropertyComposer(
                self._domain_object_store, material_service=self._material_service
            )
        self._connect_selection()
        if self._content is not None:
            self.refresh_scene()
        _logger.info("Object Properties editor initialized: editor_id=%s", self.editor_id)

    def content_widget(self) -> QWidget:
        if self._content is None:
            context = self._context
            self._content = ObjectPropertiesWidget(
                translation_service=context.translation_service if context is not None else None,
                icon_provider=context.icon_provider if context is not None else None,
            )
            self._content.property_change_requested.connect(self._on_property_change_requested)
            self._content.set_groups(self.resolve_properties())
        return self._content

    def activate(self) -> None:
        _logger.info("Object Properties editor activated: editor_id=%s", self.editor_id)
        self.refresh_scene()

    def refresh_scene(self) -> None:
        previous_groups = self._property_groups
        groups = self.resolve_properties()
        if self._content is not None and groups != previous_groups:
            self._content.set_groups(groups)

    def dispose(self) -> None:
        _logger.info("Object Properties editor disposed: editor_id=%s", self.editor_id)
        self._disconnect_selection()
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
            self._content = None
        self._context = None

    # ----- Property resolution & updates ----------------------------

    def resolve_properties(self) -> tuple[PropertyGroup, ...]:
        """Resolve available property groups for the current selection.

        When no object is selected, the editor still renders its content
        (property groups with default values) but every control is presented
        inactive (read-only / disabled), so the user does not see an empty
        panel.
        """
        if self._selection_service is None:
            self._active_object_ids = ()
            self._property_groups = self._empty_groups()
            if self._content is not None:
                self._content.set_object_id(None)
            return self._property_groups

        object_id = self._selection_service.selected_object_id
        if object_id is None:
            self._active_object_ids = ()
            self._property_groups = self._empty_groups()
            if self._content is not None:
                self._content.set_object_id(None)
            return self._property_groups

        return self.resolve_properties_for((object_id,))

    def _empty_groups(self) -> tuple[PropertyGroup, ...]:
        """Build property groups shown when no object is selected.

        The groups carry default values and are marked read-only, so the
        editor's content is visible but inactive until an object is selected.
        """
        information = PropertyGroup(
            id="information",
            label="Information",
            definitions=(
                PropertyDefinition(
                    id="object_id", label="Object ID", data_type="String", editable=False
                ),
                PropertyDefinition(
                    id="display_name", label="Name", data_type="String", editable=False
                ),
                PropertyDefinition(
                    id="classification", label="Classification", data_type="String", editable=False
                ),
                PropertyDefinition(
                    id="data_type", label="Data Type", data_type="String", editable=False
                ),
            ),
            values=(
                PropertyValue("object_id", "", "object", "read_only"),
                PropertyValue("display_name", "", "object", "read_only"),
                PropertyValue("classification", "", "object", "read_only"),
                PropertyValue("data_type", "", "object", "read_only"),
            ),
        )
        visibility = PropertyGroup(
            id="visibility",
            label="Visibility",
            definitions=(
                PropertyDefinition(
                    id="visible", label="Visible", data_type="Boolean", default=True, editable=False
                ),
                PropertyDefinition(
                    id="opacity",
                    label="Opacity",
                    data_type="Float",
                    default=1.0,
                    minimum=0.0,
                    maximum=1.0,
                    editable=False,
                ),
                PropertyDefinition(
                    id="manipulation_locked",
                    label="Transform Lock",
                    data_type="Boolean",
                    default=False,
                    editable=False,
                ),
            ),
            values=(
                PropertyValue("visible", True, "object", "read_only"),
                PropertyValue("opacity", 1.0, "object", "read_only"),
                PropertyValue("manipulation_locked", False, "object", "read_only"),
            ),
        )
        appearance = PropertyGroup(
            id="appearance",
            label="Appearance",
            definitions=(
                PropertyDefinition(id="color", label="Color", data_type="Color", editable=False),
                PropertyDefinition(id="tags", label="Tags", data_type="StringList", editable=False),
            ),
            values=(
                PropertyValue("color", None, "object", "read_only"),
                PropertyValue("tags", (), "object", "read_only"),
            ),
        )
        material = PropertyGroup(
            id="material",
            label="Material",
            definitions=(),
            values=(),
            available=False,
            reason="No object selected.",
        )
        return (information, visibility, appearance, material)

    def resolve_properties_for(self, object_ids: Sequence[str]) -> tuple[PropertyGroup, ...]:
        """Resolve available property groups for an explicit list of object IDs."""
        if self._composer is None:
            self._active_object_ids = ()
            self._property_groups = ()
            if self._content is not None:
                self._content.set_object_id(None)
            return ()

        ids = tuple(object_ids)
        self._active_object_ids = ids
        self._property_groups = self._composer.compose(ids)
        if self._content is not None:
            self._content.set_object_id(ids[0] if len(ids) == 1 else None)
        return self._property_groups

    def get_groups(self) -> tuple[PropertyGroup, ...]:
        """Return the last resolved property groups."""
        return self._property_groups

    def update_property(self, definition_id: str, value: Any) -> bool:
        """Dispatch a property update command for the active target(s).

        Returns ``True`` when every target update was dispatched,
        ``False`` when no update could be performed.
        """
        definition = self._find_definition(definition_id)
        if definition is None or not definition.editable:
            return False

        store = self._domain_object_store
        dispatcher = self._command_dispatcher
        if store is None:
            return False
        if dispatcher is None:
            _logger.warning(
                "Cannot update property %r: no CommandDispatcher available",
                definition_id,
            )
            if self._content is not None:
                self._content.show_error(
                    self._tr(
                        "error.no_command_bus",
                        "Property editing is unavailable (no command bus).",
                    )
                )
            return False

        target_ids = self._resolve_target_ids()
        if not target_ids:
            return False

        applied = self._dispatch_property_updates(definition, definition_id, value, target_ids)
        if applied:
            groups = self.resolve_properties_for(target_ids)
            if self._content is not None:
                self._content.set_groups(groups)
            self.scene_changed.emit()
        return applied

    def _resolve_target_ids(self) -> tuple[str, ...]:
        """Return the object ids to target for property updates.

        Uses the cached ``_active_object_ids`` when set, falling back to the
        selection service's currently selected object when the cache is empty.
        """
        target_ids = self._active_object_ids
        if not target_ids and self._selection_service is not None:
            selected = self._selection_service.selected_object_id
            if selected is not None:
                target_ids = (selected,)
        return target_ids

    def _dispatch_property_updates(
        self,
        definition: PropertyDefinition,
        definition_id: str,
        value: Any,
        target_ids: Sequence[str],
    ) -> bool:
        """Dispatch property update commands for each target.

        Returns ``True`` when at least one update was dispatched.
        """
        store = self._domain_object_store
        dispatcher = self._command_dispatcher
        if store is None or dispatcher is None:
            return False

        applied = False
        for object_id in target_ids:
            if not store.contains(object_id):
                continue
            record = store.get_record(object_id)
            command = self._build_command(definition_id, object_id, record, value)
            if command is None:
                continue
            try:
                dispatcher.dispatch(command)
                applied = True
            except Exception as exc:
                _logger.exception(
                    "Property update rejected: object_id=%s property=%s",
                    object_id,
                    definition_id,
                )
                if self._content is not None:
                    label_text = self._tr(f"field.{definition_id}", definition.label)
                    self._content.show_error(
                        self._tr(
                            "error.could_not_update",
                            f"Could not update {definition.label}: {exc}",
                            label=label_text,
                            detail=str(exc),
                        )
                    )
                return False
        return applied

    # ----- Material assignment ---------------------------------------

    def set_material_service(self, material_service: MaterialApplicationService) -> None:
        """Attach or replace the Material Application Service."""
        self._material_service = material_service
        if self._domain_object_store is not None:
            self._composer = PropertyComposer(
                self._domain_object_store, material_service=self._material_service
            )
        if self._content is not None:
            self.refresh_scene()

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        """Return the current material assignment of an object, if any."""
        if self._material_service is None:
            return None
        return self._material_service.get_assignment(object_id)

    def assign_material(self, object_id: str, material_id: str) -> bool:
        """Assign a material definition to an object through the command bus."""
        if self._command_dispatcher is None:
            _logger.warning(
                "Cannot assign material %r to %r: no CommandDispatcher",
                material_id,
                object_id,
            )
            return False
        try:
            self._command_dispatcher.dispatch(
                AssignMaterialCommand(object_id=object_id, material_id=material_id)
            )
        except Exception as exc:
            _logger.exception(
                "Material assignment rejected: object_id=%s material_id=%s",
                object_id,
                material_id,
            )
            if self._content is not None:
                self._content.show_error(
                    self._tr(
                        "error.could_not_assign_material",
                        f"Could not assign material: {exc}",
                        detail=str(exc),
                    )
                )
            return False
        if self._content is not None:
            self.refresh_scene()
        self.scene_changed.emit()
        return True

    def remove_assignment(self, object_id: str) -> bool:
        """Remove the material assignment of an object through the command bus."""
        if self._command_dispatcher is None:
            _logger.warning("Cannot remove material from %r: no CommandDispatcher", object_id)
            return False
        try:
            self._command_dispatcher.dispatch(RemoveMaterialAssignmentCommand(object_id=object_id))
        except Exception as exc:
            _logger.exception("Material removal rejected: object_id=%s", object_id)
            if self._content is not None:
                self._content.show_error(
                    self._tr(
                        "error.could_not_remove_material",
                        f"Could not remove material assignment: {exc}",
                        detail=str(exc),
                    )
                )
            return False
        if self._content is not None:
            self.refresh_scene()
        self.scene_changed.emit()
        return True

    # ----- Internal helpers -----------------------------------------

    def _connect_selection(self) -> None:
        if self._selection_connected or self._selection_service is None:
            return
        signal = getattr(self._selection_service, "selection_changed", None)
        if signal is not None and hasattr(signal, "connect"):
            signal.connect(self._on_selection_changed)
            self._selection_connected = True

    def _disconnect_selection(self) -> None:
        if not self._selection_connected or self._selection_service is None:
            return
        signal = getattr(self._selection_service, "selection_changed", None)
        if signal is not None and hasattr(signal, "disconnect"):
            with contextlib.suppress(TypeError, RuntimeError):
                signal.disconnect(self._on_selection_changed)
        self._selection_connected = False

    def _on_selection_changed(self, _object_id: object) -> None:
        self.refresh_scene()

    def _on_property_change_requested(self, definition_id: str, value: object) -> None:
        if definition_id == "edit_material":
            material_id = str(value) if value is not None else None
            if material_id:
                self.edit_material_requested.emit(material_id)
            return
        if definition_id == "remove_material":
            object_id = str(value) if value is not None else None
            if object_id:
                self.remove_assignment(object_id)
            return
        self.update_property(definition_id, value)

    def _find_definition(self, definition_id: str) -> PropertyDefinition | None:
        for group in self._property_groups:
            for definition in group.definitions:
                if definition.id == definition_id:
                    return definition
        return None

    def _tr(self, key: str, source: str, **params: object) -> str:
        service = self._context.translation_service if self._context is not None else None
        if service is None:
            return source.format(**params) if params else source
        return service.tr(f"object_properties.{key}", source, **params)

    @staticmethod
    def _build_command(
        definition_id: str,
        object_id: str,
        record: Any,
        value: Any,
    ) -> Any:
        builder = _COMMAND_BUILDERS.get(definition_id)
        if builder is None:
            return None
        return builder(object_id, record, value)


def _build_rename_command(object_id: str, record: Any, value: Any) -> Any:
    new_name = str(value).strip()
    if not new_name or new_name == record.display_name:
        return None
    return RenameObjectCommand(
        object_id=object_id,
        old_display_name=record.display_name,
        new_display_name=new_name,
    )


def _build_visibility_command(object_id: str, record: Any, value: Any) -> Any:
    new_visible = bool(value)
    if new_visible == record.visible:
        return None
    return SetObjectVisibilityCommand(
        object_id=object_id,
        old_visible=record.visible,
        new_visible=new_visible,
    )


def _build_lock_command(object_id: str, record: Any, value: Any) -> Any:
    new_locked = bool(value)
    if new_locked == record.manipulation_locked:
        return None
    return SetObjectLockCommand(
        object_id=object_id,
        old_locked=record.manipulation_locked,
        new_locked=new_locked,
    )


def _build_opacity_command(object_id: str, record: Any, value: Any) -> Any:
    new_opacity = max(0.0, min(1.0, float(value)))
    if new_opacity == record.opacity:
        return None
    return SetObjectOpacityCommand(
        object_id=object_id,
        old_opacity=record.opacity,
        new_opacity=new_opacity,
    )


def _build_color_command(object_id: str, record: Any, value: Any) -> Any:
    new_color = str(value) if value is not None else None
    if new_color == record.color:
        return None
    return SetObjectColorCommand(
        object_id=object_id,
        old_color=record.color,
        new_color=new_color,
    )


def _build_tags_command(object_id: str, record: Any, value: Any) -> Any:
    if isinstance(value, str):
        new_tags = tuple(part.strip() for part in value.split(",") if part.strip())
    else:
        new_tags = tuple(str(tag).strip() for tag in value if str(tag).strip())
    if new_tags == record.tags:
        return None
    return SetObjectTagsCommand(
        object_id=object_id,
        old_tags=record.tags,
        new_tags=new_tags,
    )


def _build_change_material_command(object_id: str, record: Any, value: Any) -> Any:
    current_material_id = record.material_id if record is not None else None
    new_material_id = str(value).strip() if value is not None else ""
    if not new_material_id:
        if current_material_id is None:
            return None
        return RemoveMaterialAssignmentCommand(object_id=object_id)
    if new_material_id == current_material_id:
        return None
    return AssignMaterialCommand(object_id=object_id, material_id=new_material_id)


_COMMAND_BUILDERS: dict[str, Callable[[str, Any, Any], Any]] = {
    "display_name": _build_rename_command,
    "visible": _build_visibility_command,
    "manipulation_locked": _build_lock_command,
    "opacity": _build_opacity_command,
    "color": _build_color_command,
    "tags": _build_tags_command,
    "change_material": _build_change_material_command,
}
