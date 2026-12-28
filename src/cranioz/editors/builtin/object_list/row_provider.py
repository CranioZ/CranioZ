"""Row extraction, sorting, filtering and display-property coercion for the object list."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from zlib import crc32

from PySide6.QtGui import QColor, QPalette

from cranioz.application.scene.scene_query import SceneQuery
from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.domain_object_store import DomainObjectStore, StoredObject
from cranioz.editors.builtin.object_list.model import (
    _DEFAULT_COLOR_TOKENS,
    _PROPERTY_CONTAINERS,
    ObjectDisplayProperties,
    ObjectListSortMode,
    ObjectRow,
)
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.theme.service import ThemeService

_LEGACY_DISPLAY_DEFAULTS = ObjectDisplayProperties(
    visible=True,
    color="",
    manipulation_locked=False,
    opacity=1.0,
    tags=(),
)


class ObjectRowProvider:
    """Build object rows from the Scene query and domain object store."""

    def __init__(
        self,
        *,
        scene_query: SceneQuery | None,
        domain_object_store: DomainObjectStore | None,
        translation_service: TranslationService | None = None,
        theme_service: ThemeService | None = None,
    ) -> None:
        self._scene_query = scene_query
        self._domain_object_store = domain_object_store
        self._translation_service = translation_service
        self._theme_service = theme_service

    # ----- Collection --------------------------------------------------

    def collect_rows(self) -> list[ObjectRow]:
        if self._scene_query is None or self._domain_object_store is None:
            return []

        rows: list[ObjectRow] = []
        for scene_index, object_id in enumerate(self._scene_query.list_objects()):
            if not self._domain_object_store.contains(object_id):
                continue
            record = self._domain_object_store.get_record(object_id)
            payload = record.payload
            kind_key = self.kind_key(record)
            display_name = (
                record.display_name
                if record.display_name and record.display_name != object_id
                else self.display_name(object_id, payload)
            )
            rows.append(
                ObjectRow(
                    object_id=object_id,
                    display_name=display_name,
                    kind_key=kind_key,
                    kind_label=self.kind_label(kind_key, record),
                    scene_index=scene_index,
                    created_at=self.created_at(payload),
                    properties=(
                        self.record_display_properties(object_id, record)
                        or self.display_properties(object_id, payload)
                    ),
                    parent_id=self.parent_id(object_id),
                )
            )
        return rows

    def parent_id(self, object_id: str) -> str | None:
        """Return the Scene parent of ``object_id`` when the query supports it."""
        get_parent = getattr(self._scene_query, "get_parent", None)
        if not callable(get_parent):
            return None
        try:
            value = get_parent(object_id)
        except Exception:
            return None
        return value if isinstance(value, str) and value else None

    # ----- Sorting -----------------------------------------------------

    def sorted_rows(self, rows: list[ObjectRow], sort_mode: ObjectListSortMode) -> list[ObjectRow]:
        if sort_mode is ObjectListSortMode.ALPHABETICAL:
            return sorted(
                rows,
                key=lambda row: (
                    row.display_name.casefold(),
                    row.object_id.casefold(),
                ),
            )
        newest_first = sort_mode is ObjectListSortMode.NEWEST_FIRST
        return sorted(rows, key=lambda row: self.chronological_key(row, newest_first))

    @staticmethod
    def chronological_key(row: ObjectRow, newest_first: bool) -> tuple[bool, float, int, str]:
        if row.created_at is None:
            scene_index = -row.scene_index if newest_first else row.scene_index
            return (True, 0.0, scene_index, row.display_name.casefold())
        timestamp = row.created_at.timestamp()
        return (
            False,
            -timestamp if newest_first else timestamp,
            row.scene_index,
            row.display_name.casefold(),
        )

    @classmethod
    def created_at(cls, payload: Any) -> datetime | None:
        owners = (
            payload,
            cls._safe_attribute(payload, "provenance"),
            cls._safe_attribute(payload, "metadata"),
        )
        attributes = (
            "created_at",
            "creation_timestamp",
            "import_timestamp",
            "imported_at",
        )
        for owner in owners:
            for attribute in attributes:
                value = cls._safe_attribute(owner, attribute)
                parsed = cls._parse_datetime(value)
                if parsed is not None:
                    return parsed
        return None

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=UTC)
            return value.astimezone(UTC)
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
            return ObjectRowProvider._parse_datetime(parsed)
        return None

    # ----- Filtering ---------------------------------------------------

    @staticmethod
    def matches(row: ObjectRow, query: str) -> bool:
        haystack = " ".join(
            (
                row.display_name,
                row.object_id,
                row.kind_label,
                row.kind_key,
                *row.properties.tags,
            )
        ).casefold()
        return query in haystack

    @classmethod
    def available_tags(cls, rows: list[ObjectRow]) -> tuple[str, ...]:
        """Return the sorted unique tags across all rows.

        Tags are collected from the complete scene membership (rows before
        any text or tag filtering), so the filter menu always reflects the
        full catalog of tags available to the user.
        """
        tags: set[str] = set()
        for row in rows:
            tags.update(row.properties.tags)
        return tuple(sorted(tags))

    # ----- Canonical display properties --------------------------------

    def record_display_properties(
        self,
        object_id: str,
        record: StoredObject,
    ) -> ObjectDisplayProperties | None:
        """Return canonical display properties, or None for legacy records.

        A record is "legacy" when every display field is still at its
        default. Legacy records fall back to payload introspection so
        objects imported before 4B.4.1 keep their previous presentation.
        """
        if (
            record.visible is True
            and record.color is None
            and record.manipulation_locked is False
            and record.opacity == 1.0
            and record.tags == ()
        ):
            return None
        color = record.color
        if color is None:
            color = self.default_property_color(object_id)
        return ObjectDisplayProperties(
            visible=record.visible,
            color=color,
            manipulation_locked=record.manipulation_locked,
            opacity=record.opacity,
            tags=record.tags,
        )

    def display_properties(
        self,
        object_id: str,
        payload: Any,
    ) -> ObjectDisplayProperties:
        visible_value = self.property_value(
            payload,
            ("visible", "is_visible", "visibility"),
        )
        visible = self.coerce_bool(visible_value, default=True)

        locked_value = self.property_value(
            payload,
            (
                "manipulation_locked",
                "locked",
                "is_locked",
                "manipulation_lock",
            ),
        )
        if locked_value is None:
            editable_value = self.property_value(payload, ("editable", "is_editable"))
            manipulation_locked = not self.coerce_bool(editable_value, default=True)
        else:
            manipulation_locked = self.coerce_bool(locked_value, default=False)

        color_value = self.property_value(
            payload,
            (
                "display_color",
                "object_color",
                "color",
                "colour",
                "tint",
            ),
        )
        color = self.coerce_color(color_value)
        if color is None:
            color = self.default_property_color(object_id)

        opacity_value = self.property_value(
            payload,
            ("opacity", "alpha", "display_opacity"),
        )
        opacity = self.coerce_opacity(opacity_value, default=1.0)

        tags_value = self.property_value(
            payload,
            ("tags", "object_tags", "labels"),
        )
        return ObjectDisplayProperties(
            visible=visible,
            color=color,
            manipulation_locked=manipulation_locked,
            opacity=opacity,
            tags=self.coerce_tags(tags_value),
        )

    @classmethod
    def property_value(
        cls,
        payload: Any,
        names: tuple[str, ...],
    ) -> Any:
        queue: list[tuple[Any, int]] = [(payload, 0)]
        seen: set[int] = set()
        while queue:
            owner, depth = queue.pop(0)
            if owner is None or id(owner) in seen:
                continue
            seen.add(id(owner))
            for name in names:
                value = cls._safe_member(owner, name)
                if value is not None:
                    return value
            if depth >= 2 or isinstance(owner, (str, bytes)):
                continue
            for container_name in _PROPERTY_CONTAINERS:
                nested = cls._safe_member(owner, container_name)
                if nested is not None and nested is not owner:
                    queue.append((nested, depth + 1))
        return None

    @staticmethod
    def _safe_member(value: Any, name: str) -> Any:
        if isinstance(value, Mapping):
            try:
                return value.get(name)
            except Exception:
                return None
        return ObjectRowProvider._safe_attribute(value, name)

    @staticmethod
    def coerce_bool(value: Any, *, default: bool) -> bool:
        if value is None:
            return default
        raw_value = getattr(value, "value", value)
        if isinstance(raw_value, bool):
            return raw_value
        if isinstance(raw_value, (int, float)):
            return bool(raw_value)
        if isinstance(raw_value, str):
            normalized = raw_value.strip().casefold()
            if normalized in {"1", "true", "yes", "on", "visible", "shown", "locked"}:
                return True
            if normalized in {"0", "false", "no", "off", "hidden", "unlocked"}:
                return False
        return default

    @staticmethod
    def coerce_opacity(value: Any, *, default: float) -> float:
        if value is None or isinstance(value, bool):
            return default
        try:
            opacity = float(value)
        except (TypeError, ValueError):
            return default
        if 1.0 < opacity <= 100.0:
            opacity /= 100.0
        return min(1.0, max(0.0, opacity))

    @staticmethod
    def coerce_color(value: Any) -> str | None:
        if isinstance(value, QColor):
            return value.name(QColor.NameFormat.HexArgb)
        if isinstance(value, str):
            color = QColor(value.strip())
            if color.isValid():
                return color.name(QColor.NameFormat.HexArgb)
        if isinstance(value, (tuple, list)) and len(value) >= 3:
            components: list[int] = []
            for component in value[:3]:
                try:
                    number = float(component)
                except (TypeError, ValueError):
                    return None
                components.append(round(number * 255) if 0.0 <= number <= 1.0 else round(number))
            if all(0 <= component <= 255 for component in components):
                return QColor(*components).name(QColor.NameFormat.HexArgb)
        return None

    @staticmethod
    def coerce_tags(value: Any) -> tuple[str, ...]:
        if value is None:
            return ()
        if isinstance(value, str):
            raw_items: tuple[Any, ...] = tuple(value.split(","))
        elif isinstance(value, Mapping):
            raw_items = tuple(
                tag
                for tag, enabled in value.items()
                if ObjectRowProvider.coerce_bool(enabled, default=True)
            )
        elif isinstance(value, (list, tuple, set, frozenset)):
            raw_items = tuple(value)
        else:
            return ()

        tags: list[str] = []
        for raw_item in raw_items:
            tag = raw_item
            if isinstance(raw_item, Mapping):
                tag = raw_item.get("label") or raw_item.get("name") or raw_item.get("title") or ""
            text = str(tag).strip() if tag is not None else ""
            if text and text not in tags:
                tags.append(text)
        return tuple(tags)

    def default_property_color(self, object_id: str) -> str:
        color_index = crc32(object_id.encode("utf-8")) % len(_DEFAULT_COLOR_TOKENS)
        if self._theme_service is not None:
            token = _DEFAULT_COLOR_TOKENS[color_index]
            return QColor(self._theme_service.color(token)).name(QColor.NameFormat.HexArgb)
        palette_roles = (
            QPalette.ColorRole.Highlight,
            QPalette.ColorRole.Link,
            QPalette.ColorRole.BrightText,
            QPalette.ColorRole.Midlight,
            QPalette.ColorRole.Text,
        )
        return QPalette().color(palette_roles[color_index]).name(QColor.NameFormat.HexArgb)

    def display_name(self, object_id: str, payload: Any) -> str:
        for attribute in ("display_name", "name", "label", "title"):
            value = self._safe_attribute(payload, attribute)
            if isinstance(value, str) and value.strip():
                return value.strip()

        metadata = self._safe_attribute(payload, "metadata")
        for attribute in ("series_description", "study_description"):
            value = self._safe_attribute(metadata, attribute)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return object_id

    @staticmethod
    def _safe_attribute(value: Any, name: str) -> Any:
        if value is None:
            return None
        try:
            return getattr(value, name, None)
        except Exception:
            return None

    # ----- Kind / grouping ---------------------------------------------

    @classmethod
    def kind_key(cls, record: StoredObject) -> str:
        classification = record.classification
        if classification is not None:
            # Use category for grouping, subcategory for display
            return classification.category
        if isinstance(record.payload, Volume):
            return "volume"
        if isinstance(record.payload, Mesh):
            return "mesh"
        return "object"

    def kind_label(self, kind_key: str, record: StoredObject) -> str:
        classification = record.classification
        label: str
        if classification is not None:
            category = classification.category
            subcategory = classification.subcategory
            if category == "scans" and subcategory == "arches":
                label = self._tr("object_list.type.scans_arches", "Arches")
            elif category == "volume" and subcategory == "dicom":
                label = self._tr("object_list.type.volume_dicom", "DICOM Volume")
            elif category == "group":
                label = self._tr("object_list.type.group", "Group")
            else:
                label = f"{category}.{subcategory}"
        elif kind_key == "volume":
            label = self._tr("object_list.type.volume", "Volume")
        elif kind_key == "mesh":
            label = self._tr("object_list.type.mesh", "Mesh")
        elif record.payload is not None and type(record.payload) is not str:
            label = type(record.payload).__name__
        else:
            label = self._tr("object_list.type.object", "Object")
        return label

    def group_label(self, kind_key: str) -> str:
        # Map category keys to group labels
        group_map = {
            "scans": self._tr("object_list.group.scans", "Scans"),
            "volume": self._tr("object_list.group.volumes", "Volumes"),
            "teeth": self._tr("object_list.group.teeth", "Teeth"),
            "radiographs": self._tr("object_list.group.radiographs", "Radiographs"),
            "photographs": self._tr("object_list.group.photographs", "Photographs"),
            "mesh": self._tr("object_list.group.meshes", "Meshes"),
            "meshes": self._tr("object_list.group.meshes", "Meshes"),
            "graphics": self._tr("object_list.group.graphics", "Graphics"),
            "facial_implants": self._tr("object_list.group.facial_implants", "Facial Implants"),
            "dental_implants": self._tr("object_list.group.dental_implants", "Dental Implants"),
            "articulators": self._tr("object_list.group.articulators", "Articulators"),
            "group": self._tr("object_list.group.groups", "Groups"),
        }
        return group_map.get(kind_key, self._tr("object_list.group.others", "Other objects"))

    @staticmethod
    def kind_order(grouped: dict[str, list[ObjectRow]]) -> tuple[str, ...]:
        preferred = tuple(key for key in ("volume", "mesh", "object") if key in grouped)
        remaining = tuple(sorted(set(grouped) - set(preferred)))
        return preferred + remaining

    # ----- Translation -------------------------------------------------

    def _tr(self, key: str, source: str, **params: Any) -> str:
        if self._translation_service is None:
            try:
                return source.format(**params)
            except (KeyError, IndexError, ValueError):
                return source
        return self._translation_service.tr(key, source, **params)
