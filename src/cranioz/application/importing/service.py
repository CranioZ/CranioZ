"""ImportApplicationService — coordinates a unified import operation.

Responsibilities (import_objects.md §9):

- Receive an ImportRequest.
- Validate the request and the selected definition.
- Resolve the handler from the ImportRegistry.
- Execute the handler through the TaskManager (ADR-0011).
- Verify the produced geometric type against the definition.
- Assign the object id and the classification.
- Commit through ImportObjectCommand (store + Scene, compensated).
- Return an ImportResult or raise a typed ImportOperationError.

The service is import-agnostic: it contains no category-specific
logic. It receives every runtime capability through dependency
injection (import_objects.md §17.1).

Provisional decisions, to be revisited:

- `scene_id` is injected at construction time because ImportContext
  does not carry it yet (import_objects.md §20, "Scene identity").
- The command dispatcher is the CommandDispatcher protocol
  (application/commands/dispatcher.py); in production it is backed by
  the CommandExecutor.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass

from cranioz.application.commands.dispatcher import CommandDispatcher
from cranioz.application.importing.contracts import (
    ImportedObject,
    ImportMetadata,
    ImportOrigin,
    ImportRequest,
    ImportResult,
    ImportSource,
    ImportWarning,
    ObjectId,
    SourceStructure,
)
from cranioz.application.importing.definitions.model import (
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.errors import (
    ImportCancelled,
    ImportCompatibilityError,
    ImportOperationError,
    ImportSourceError,
    UnsupportedImportFormat,
)
from cranioz.application.importing.handler import PreparedImportObject
from cranioz.application.importing.registry import ImportRegistry
from cranioz.application.scene.commands.scene_commands import ImportObjectCommand
from cranioz.application.tasks.base import (
    CancelToken,
    TaskCancelled,
    TaskHandle,
    TaskManager,
)
from cranioz.domain.scene.object_classification import ObjectClassification


@dataclass(frozen=True, kw_only=True)
class _ImportTaskResult:
    """Value produced by the worker Task and consumed by on_result."""

    result: ImportResult


class _ImportTask:
    """Worker Task that runs a single ImportRequest through a handler."""

    def __init__(
        self,
        request: ImportRequest,
        registry: ImportRegistry,
        dispatch: CommandDispatcher,
        scene_id: str,
    ) -> None:
        self._request = request
        self._registry = registry
        self._dispatch = dispatch
        self._scene_id = scene_id

    def run(
        self,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> _ImportTaskResult:
        definition = self._registry.definition(
            self._request.context.category,
            self._request.context.subcategory,
        )
        self._validate_source(self._request.source, definition)

        handler = self._registry.handler_for(
            self._request.context.category,
            self._request.context.subcategory,
        )
        prepared_objects: tuple[PreparedImportObject, ...] = handler.process(
            self._request, progress, cancel_token
        )

        if prepared_objects:
            first = prepared_objects[0]
            if first.geometric_type != definition.geometric_type:
                raise ImportCompatibilityError(
                    f"handler produced {first.geometric_type!r} but "
                    f"definition {self._request.context.category}."
                    f"{self._request.context.subcategory} expects "
                    f"{definition.geometric_type!r}"
                )

        cancel_token.raise_if_cancelled()

        object_ids: list[ObjectId] = []
        import_results: list[ImportedObject] = []
        classification = ObjectClassification(
            category=str(self._request.context.category),
            subcategory=str(self._request.context.subcategory),
        )

        for prepared in prepared_objects:
            object_id = ObjectId(str(uuid.uuid4()))
            display_name = _display_name_from(self._request, prepared.metadata)
            tags = _merge_tags(definition.default_tags, prepared.tags)

            self._dispatch.dispatch(
                ImportObjectCommand.new(
                    scene_id=self._scene_id,
                    object_id=object_id,
                    display_name=display_name,
                    payload=prepared.payload,
                    classification=classification,
                    import_metadata=prepared.metadata,
                    tags=tags,
                    is_reversible=False,
                )
            )

            object_ids.append(object_id)
            import_results.append(
                ImportedObject(
                    object_id=object_id,
                    geometric_type=prepared.geometric_type,
                    classification=classification,
                    metadata=prepared.metadata,
                )
            )

        all_warnings: list[ImportWarning] = []
        for prepared in prepared_objects:
            all_warnings.extend(prepared.warnings)

        return _ImportTaskResult(
            result=ImportResult(
                imported_objects=tuple(import_results),
                warnings=tuple(all_warnings),
            )
        )

    def _validate_source(
        self,
        source: ImportSource,
        definition: ImportSubcategoryDefinition,
    ) -> None:
        if source.origin is not ImportOrigin.FROM_FILE:
            raise UnsupportedImportFormat(
                f"origin {source.origin!r} is not supported in this slice"
            )
        if source.structure != definition.source_structure:
            raise ImportSourceError(
                f"source structure {source.structure!r} does not match "
                f"definition {definition.source_structure!r}"
            )
        if not source.paths:
            raise ImportSourceError("source has no paths")

        # Directory sources are validated structurally, not by suffix:
        # ``accepted_formats`` describes the files *inside* the directory,
        # and the handler's reader enforces them. Validating ``path.suffix``
        # on a directory would always fail because directories have no
        # suffix (Slice 4B.3.4).
        if source.structure is SourceStructure.DIRECTORY:
            for path in source.paths:
                if not path.is_dir():
                    raise ImportSourceError(f"source path is not a directory: {path}")
                if not path.is_dir():
                    raise ImportSourceError(f"source path is not a directory: {path}")
            return

        accepted = {_normalize_format(fmt) for fmt in definition.accepted_formats}
        for path in source.paths:
            if not path.exists():
                raise ImportSourceError(f"source path does not exist: {path}")
            if _normalize_format(path.suffix) not in accepted:
                raise UnsupportedImportFormat(
                    f"format {path.suffix!r} not accepted by definition "
                    f"(accepted: {definition.accepted_formats!r})"
                )


class ImportApplicationService:
    """Coordinates unified import operations (import_objects.md §9)."""

    def __init__(
        self,
        *,
        registry: ImportRegistry,
        task_manager: TaskManager,
        dispatch_command: CommandDispatcher,
        scene_id: str,
    ) -> None:
        if not scene_id:
            raise ValueError("scene_id must not be empty")
        self._registry = registry
        self._task_manager = task_manager
        self._dispatch_command = dispatch_command
        self._scene_id = scene_id

    def submit(
        self,
        request: ImportRequest,
        *,
        on_progress: Callable[[float], None] | None = None,
        on_result: Callable[[ImportResult], None] | None = None,
        on_error: Callable[[ImportOperationError], None] | None = None,
        on_cancel: Callable[[], None] | None = None,
    ) -> TaskHandle:
        """Validate and dispatch one ImportRequest; return its TaskHandle."""
        task = _ImportTask(
            request=request,
            registry=self._registry,
            dispatch=self._dispatch_command,
            scene_id=self._scene_id,
        )

        def _on_result(value: _ImportTaskResult) -> None:
            if on_result is not None:
                on_result(value.result)

        def _on_error(exc: BaseException) -> None:
            if on_error is None:
                return
            if isinstance(exc, TaskCancelled):
                on_error(ImportCancelled(str(exc)))
            elif isinstance(exc, ImportOperationError):
                on_error(exc)
            else:
                on_error(ImportOperationError(f"unexpected import failure: {exc!r}"))

        return self._task_manager.dispatch(
            task,
            on_progress=on_progress,
            on_result=_on_result,
            on_error=_on_error,
            on_cancel=on_cancel,
        )


def _display_name_from(request: ImportRequest, metadata: ImportMetadata) -> str:
    """Provisional display-name policy: metadata source name, else classification."""
    if metadata.source_name:
        return metadata.source_name
    return f"{request.context.category}.{request.context.subcategory}"


def _merge_tags(
    definition_tags: tuple[str, ...],
    handler_tags: tuple[str, ...],
) -> tuple[str, ...]:
    """Merge definition ``default_tags`` with handler-produced tags.

    Definition tags come first, followed by handler tags, deduplicating
    while preserving order. Tags are independent of ``ObjectClassification``.
    """
    return tuple(dict.fromkeys((*definition_tags, *handler_tags)))


def _normalize_format(value: str) -> str:
    """Strip a leading dot and lowercase a format token ('.STL' -> 'stl')."""
    return value.lower().lstrip(".")
