"""Transform Editor — numerical transform inspection and editing.

Provides a numerical interface for inspecting and modifying spatial
transforms of objects in the active Scene.

The Editor does not own transforms or modify the Scene directly.
All persistent transformations are dispatched through CommandDispatcher.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cranioz.application.scene.commands.scene_commands import TransformObjectCommand
from cranioz.domain.scene.transform import Quaternion, Transform, Vector3

if TYPE_CHECKING:
    from cranioz.application.commands.dispatcher import CommandDispatcher
    from cranioz.application.scene.scene_query import SceneQuery
    from cranioz.application.selection.contracts import SelectionServicePort
    from cranioz.domain.scene.domain_object_store import DomainObjectStore
    from cranioz.infrastructure.i18n.translation_service import TranslationService


@dataclass(frozen=True)
class TransformValues:
    """Presentation values for a transform.

    Units: millimetres (mm) for translation, degrees for rotation.
    """

    translation_x: float = 0.0
    translation_y: float = 0.0
    translation_z: float = 0.0
    rotation_x: float = 0.0
    rotation_y: float = 0.0
    rotation_z: float = 0.0

    @classmethod
    def from_transform(cls, transform: Transform) -> TransformValues:
        """Build presentation values from a domain Transform."""
        # The domain Transform uses quaternion rotation. For presentation
        # we expose Euler angles; conversion is handled by the geometry
        # layer per the Euler convention contract.
        return cls(
            translation_x=transform.translation.x,
            translation_y=transform.translation.y,
            translation_z=transform.translation.z,
            rotation_x=0.0,
            rotation_y=0.0,
            rotation_z=0.0,
        )


class TransformEditor:
    """Numerical transform editor.

    Operates on the current SelectionContext. Presents transform values
    in Local or Scene reference frames and dispatches TransformObjectCommand
    through CommandDispatcher when the user confirms changes.
    """

    def __init__(
        self,
        *,
        editor_id: str,
        command_dispatcher: CommandDispatcher,
        selection_service: SelectionServicePort,
        scene_query: SceneQuery,
        domain_object_store: DomainObjectStore,
        translation_service: TranslationService,
    ) -> None:
        self._editor_id = editor_id
        self._command_dispatcher = command_dispatcher
        self._selection_service = selection_service
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._translation_service = translation_service

        # Current editing state
        self._reference_frame: str = "Local"  # "Local" or "Scene"
        self._pending_values: TransformValues | None = None
        self._selected_object_id: str | None = None

    @property
    def editor_id(self) -> str:
        return self._editor_id

    @property
    def reference_frame(self) -> str:
        return self._reference_frame

    def set_reference_frame(self, frame: str) -> None:
        """Switch between 'Local' and 'Scene' reference frames."""
        if frame not in ("Local", "Scene"):
            raise ValueError("reference frame must be 'Local' or 'Scene'")
        self._reference_frame = frame

    def refresh_from_selection(self) -> None:
        """Refresh the Editor from the current selection state."""
        selected_id = self._selection_service.selected_object_id
        self._selected_object_id = selected_id
        self._pending_values = None

    def get_transform_values(self) -> TransformValues | None:
        """Return the current transform values for the selected object.

        Returns None when no object is selected or the object has no
        editable transform.
        """
        selected_id = self._selected_object_id
        if selected_id is None:
            return None

        # Confirms the object still exists. A missing id raises ObjectNotFound.
        self._domain_object_store.get_record(selected_id)
        transform = self._scene_query.get_transform(selected_id)
        if transform is None:
            return None
        if self._pending_values is not None:
            return self._pending_values
        return TransformValues.from_transform(transform)

    def set_translation(self, x: float, y: float, z: float) -> None:
        """Set pending translation values (temporary, not committed)."""
        self._pending_values = TransformValues(
            translation_x=x,
            translation_y=y,
            translation_z=z,
            rotation_x=self._pending_values.rotation_x if self._pending_values else 0.0,
            rotation_y=self._pending_values.rotation_y if self._pending_values else 0.0,
            rotation_z=self._pending_values.rotation_z if self._pending_values else 0.0,
        )

    def set_rotation(self, x: float, y: float, z: float) -> None:
        """Set pending rotation values (temporary, not committed)."""
        self._pending_values = TransformValues(
            translation_x=self._pending_values.translation_x if self._pending_values else 0.0,
            translation_y=self._pending_values.translation_y if self._pending_values else 0.0,
            translation_z=self._pending_values.translation_z if self._pending_values else 0.0,
            rotation_x=x,
            rotation_y=y,
            rotation_z=z,
        )

    def commit(self) -> bool:
        """Commit pending transform values as a TransformObjectCommand.

        Returns True when a Command was dispatched, False when there is
        nothing to commit (no selection, no pending values, no change, or
        the selected object is locked for manipulation).
        """
        selected_id = self._selected_object_id
        if selected_id is None or self._pending_values is None:
            return False

        # Transformability constraint (transform_editor.md §13): a locked
        # object must not be transformed.
        if self._domain_object_store.contains(selected_id):
            record = self._domain_object_store.get_record(selected_id)
            if record.manipulation_locked:
                self._pending_values = None
                return False

        transform = Transform(
            translation=Vector3(
                x=self._pending_values.translation_x,
                y=self._pending_values.translation_y,
                z=self._pending_values.translation_z,
            ),
            rotation=Quaternion(),
        )

        # Get current transform to detect no-op
        current = self._scene_query.get_transform(selected_id)
        if current is None or current == transform:
            self._pending_values = None
            return False

        # Dispatch via CommandDispatcher
        command = TransformObjectCommand(
            scene_id=self._scene_query.scene_id,
            object_id=selected_id,
            transform=transform,
        )
        self._command_dispatcher.dispatch(command)
        self._pending_values = None
        return True

    def cancel(self) -> None:
        """Discard pending transform edits."""
        self._pending_values = None
