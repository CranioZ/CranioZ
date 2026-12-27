"""Deterministic composition of menu definitions and contributions."""

from __future__ import annotations

from dataclasses import dataclass

from cranioz.ui.menus.base.definition import (
    MenuContribution,
    MenuDefinitionError,
    MenuItemDef,
    _validate_unique_item_ids,
)
from cranioz.ui.menus.base.registry import MenuNotFoundError, MenuRegistry


class MenuCompositionError(ValueError):
    """Raised when a set of definitions cannot be composed into a menu."""


@dataclass(frozen=True)
class ComposedMenu:
    """Fully resolved items for one menu."""

    id: str
    items: tuple[MenuItemDef, ...]


@dataclass(frozen=True)
class _Entry:
    item: MenuItemDef
    group: str | None
    source_rank: int
    contribution_key: tuple[int, int, str] | None
    item_index: int


class MenuComposer:
    """Composes registry content into deterministic, renderer-ready menus.

    Group order rules:

    - Groups declared by the base menu retain first-appearance order.
    - New groups introduced by contributions are appended in contribution
      order and first-appearance order within each contribution.
    - A contribution's ``order`` sorts ascending.
    - ``priority`` breaks equal-order ties, highest first.
    - ``contribution_id`` is the final stable tie-breaker.

    Item order rules:

    - Items are sorted by ``order`` inside each group.
    - Base items precede contributed items when equal.
    - Contributed items use their contribution ordering and declaration
      index when still equal.
    """

    def __init__(self, registry: MenuRegistry) -> None:
        self._registry = registry

    def compose(self, menu_id: str) -> ComposedMenu:
        return self._compose(menu_id, ())

    def _compose(self, menu_id: str, path: tuple[str, ...]) -> ComposedMenu:
        if menu_id in path:
            cycle = " -> ".join((*path, menu_id))
            raise MenuCompositionError(f"cyclic menu reference: {cycle}")

        base = self._registry.menu(menu_id)
        contributions = self._ordered_contributions(menu_id)
        entries = self._build_entries(base.items, contributions)
        group_order = self._group_order(base.items, contributions)

        grouped: dict[str | None, list[_Entry]] = {group: [] for group in group_order}
        for entry in entries:
            grouped[entry.group].append(entry)

        ordered_items: list[MenuItemDef] = []
        for group in group_order:
            ordered_items.extend(
                entry.item for entry in sorted(grouped[group], key=self._inside_group_key)
            )

        items = tuple(ordered_items)
        try:
            _validate_unique_item_ids(items)
        except MenuDefinitionError as exc:
            raise MenuCompositionError(
                f"menu {menu_id!r} composes duplicate item identifiers"
            ) from exc

        next_path = (*path, menu_id)
        for item in items:
            self._validate_item_references(item, next_path)

        return ComposedMenu(id=menu_id, items=items)

    def _ordered_contributions(self, menu_id: str) -> tuple[MenuContribution, ...]:
        return tuple(
            sorted(
                self._registry.contributions_for(menu_id),
                key=lambda contribution: (
                    contribution.order,
                    -contribution.priority,
                    contribution.contribution_id,
                ),
            )
        )

    @staticmethod
    def _group_for(item: MenuItemDef, contribution: MenuContribution | None) -> str | None:
        if item.group is not None:
            return item.group
        if contribution is not None:
            return contribution.group
        return None

    def _build_entries(
        self,
        base_items: tuple[MenuItemDef, ...],
        contributions: tuple[MenuContribution, ...],
    ) -> list[_Entry]:
        entries = [
            _Entry(
                item=item,
                group=self._group_for(item, None),
                source_rank=0,
                contribution_key=None,
                item_index=index,
            )
            for index, item in enumerate(base_items)
        ]

        for contribution in contributions:
            contribution_key = (
                contribution.order,
                -contribution.priority,
                contribution.contribution_id,
            )
            entries.extend(
                _Entry(
                    item=item,
                    group=self._group_for(item, contribution),
                    source_rank=1,
                    contribution_key=contribution_key,
                    item_index=index,
                )
                for index, item in enumerate(contribution.items)
            )
        return entries

    def _group_order(
        self,
        base_items: tuple[MenuItemDef, ...],
        contributions: tuple[MenuContribution, ...],
    ) -> tuple[str | None, ...]:
        groups: list[str | None] = []
        for group in (self._group_for(item, None) for item in base_items):
            if group not in groups:
                groups.append(group)
        for contribution in contributions:
            for item in contribution.items:
                group = self._group_for(item, contribution)
                if group not in groups:
                    groups.append(group)
        return tuple(groups)

    @staticmethod
    def _inside_group_key(entry: _Entry) -> tuple[int, int, tuple[int, int, str], int]:
        contribution_key = entry.contribution_key or (0, 0, "")
        return (
            entry.item.order,
            entry.source_rank,
            contribution_key,
            entry.item_index,
        )

    def _validate_item_references(
        self,
        item: MenuItemDef,
        path: tuple[str, ...],
    ) -> None:
        if item.target_menu_id is not None:
            try:
                self._compose(item.target_menu_id, path)
            except MenuNotFoundError as exc:
                raise MenuCompositionError(
                    f"submenu {item.id!r} references unknown menu {item.target_menu_id!r}"
                ) from exc
        for child in item.children:
            self._validate_item_references(child, path)
