"""Modern segmented control widget inspired by Material 3 / Flutter."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPropertyAnimation,
    Qt,
    Signal,
)
from PySide6.QtGui import QKeyEvent, QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState

SegmentVariant = Literal["accent", "tonal"]
_VALID_VARIANTS: frozenset[str] = frozenset({"accent", "tonal"})


@dataclass(frozen=True)
class SegmentItem:
    """Declarative definition of a single segment option."""

    key: str
    label: str = ""
    icon_name: str | None = None
    tooltip: str = ""
    enabled: bool = True


class SegmentedControl(QFrame):
    """Mutually exclusive horizontal segmented control with a sliding indicator.

    All colors, borders, radii, and typography are driven by global QSS rules
    compiled by ``ThemeCompiler`` so the widget reacts automatically to runtime
    theme changes without depending on ``ThemeService``.

    Signals:
        selection_changed(str): emitted when the active segment changes via
            user interaction or ``set_selected(..., emit=True)``.
    """

    selection_changed = Signal(str)

    _ANIMATION_DURATION_MS = 160
    _TRACK_MARGIN = 3
    _ITEM_SPACING = 2

    def __init__(
        self,
        items: Sequence[SegmentItem] | None = None,
        *,
        icon_provider: IconProvider | None = None,
        variant: SegmentVariant = "accent",
        equal_width: bool = True,
        animated: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        if variant not in _VALID_VARIANTS:
            raise ValueError(f"unsupported segmented control variant: {variant!r}")

        self._icons = icon_provider
        self._variant: SegmentVariant = variant
        self._equal_width = equal_width
        self._animated = animated

        self._keys: list[str] = []
        self._buttons: dict[str, QPushButton] = {}
        self._icon_names: dict[str, str | None] = {}
        self._active_key: str | None = None
        self._has_positioned_indicator = False

        self.setObjectName("CraniozSegmentedControl")
        self.setProperty("class", "segmented-control")
        self.setProperty("variant", variant)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(self.tr("Segmented control"))

        self._indicator = QFrame(self)
        self._indicator.setObjectName("CraniozSegmentedControlIndicator")
        self._indicator.setProperty("role", "segmented-control-indicator")
        self._indicator.setProperty("variant", variant)
        self._indicator.setFrameShape(QFrame.Shape.NoFrame)
        self._indicator.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._indicator.hide()

        self._indicator_animation = QPropertyAnimation(
            self._indicator,
            b"geometry",
            self,
        )
        self._indicator_animation.setDuration(self._ANIMATION_DURATION_MS)
        self._indicator_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._button_group = QButtonGroup(self)
        self._button_group.setExclusive(True)

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(
            self._TRACK_MARGIN,
            self._TRACK_MARGIN,
            self._TRACK_MARGIN,
            self._TRACK_MARGIN,
        )
        self._layout.setSpacing(self._ITEM_SPACING)

        if items:
            for item in items:
                self.add_segment(
                    item.key,
                    item.label,
                    icon_name=item.icon_name,
                    tooltip=item.tooltip,
                    enabled=item.enabled,
                )

    # ----- Public API ---------------------------------------------------

    def variant(self) -> SegmentVariant:
        """Return the active visual variant (``'accent'`` or ``'tonal'``)."""
        return self._variant

    def set_variant(self, variant: SegmentVariant) -> None:
        """Switch between ``'accent'`` and ``'tonal'`` visual styles."""
        if variant not in _VALID_VARIANTS:
            raise ValueError(f"unsupported segmented control variant: {variant!r}")
        if variant == self._variant:
            return
        self._variant = variant
        self.setProperty("variant", variant)
        self._indicator.setProperty("variant", variant)
        self._repolish(self)
        self._repolish(self._indicator)
        for button in self._buttons.values():
            button.setProperty("variant", variant)
            self._repolish(button)

    def is_animated(self) -> bool:
        """Return whether indicator transitions are animated."""
        return self._animated

    def set_animated(self, animated: bool) -> None:
        """Enable or disable the sliding indicator animation."""
        self._animated = animated
        if not animated and self._indicator_animation.state() == QPropertyAnimation.State.Running:
            self._indicator_animation.stop()
            self._sync_indicator(animate=False)

    def add_segment(
        self,
        key: str,
        label: str = "",
        *,
        icon_name: str | None = None,
        tooltip: str = "",
        enabled: bool = True,
    ) -> None:
        """Append a new segment option identified by a unique non-empty key."""
        if not key:
            raise ValueError("segment key must not be empty")
        if key in self._buttons:
            raise ValueError(f"duplicate segment key: {key!r}")

        button = QPushButton(label, self)
        button.setObjectName("CraniozSegmentedControlItem")
        button.setProperty("role", "segmented-control-item")
        button.setProperty("variant", self._variant)
        button.setCheckable(True)
        button.setAutoDefault(False)
        button.setDefault(False)
        button.setEnabled(enabled)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        button.setSizePolicy(
            QSizePolicy.Policy.Expanding if self._equal_width else QSizePolicy.Policy.Minimum,
            QSizePolicy.Policy.Fixed,
        )
        if tooltip:
            button.setToolTip(tooltip)
        button.setAccessibleName(tooltip or label or key)
        button.clicked.connect(
            lambda checked=False, segment_key=key: self._on_button_clicked(
                segment_key,
                checked,
            )
        )
        button.installEventFilter(self)

        self._keys.append(key)
        self._buttons[key] = button
        self._icon_names[key] = icon_name
        self._button_group.addButton(button)
        stretch = 1 if self._equal_width else 0
        self._layout.addWidget(button, stretch=stretch)
        self._indicator.lower()
        self._refresh_button_icon(key)

    def remove_segment(self, key: str) -> None:
        """Remove the segment identified by ``key``."""
        button = self._require_button(key)
        was_active = self._active_key == key

        self._keys.remove(key)
        del self._buttons[key]
        del self._icon_names[key]
        self._button_group.removeButton(button)
        self._layout.removeWidget(button)
        button.removeEventFilter(self)
        button.deleteLater()

        if was_active:
            self._active_key = None
            self._has_positioned_indicator = False
            self._indicator_animation.stop()
            self._indicator.hide()
        else:
            self._sync_indicator(animate=False)

    def clear(self) -> None:
        """Remove all segments and reset selection state."""
        self._indicator_animation.stop()
        self._indicator.hide()
        self._has_positioned_indicator = False
        self._active_key = None

        for key in list(self._keys):
            button = self._buttons.pop(key)
            self._icon_names.pop(key, None)
            self._button_group.removeButton(button)
            self._layout.removeWidget(button)
            button.removeEventFilter(self)
            button.deleteLater()
        self._keys.clear()

    def segment_keys(self) -> list[str]:
        """Return segment keys in display order."""
        return list(self._keys)

    def selected_key(self) -> str | None:
        """Return the active segment key, or ``None`` if no segment is active."""
        return self._active_key

    def set_selected(self, key: str, *, emit: bool = False) -> None:
        """Select the segment identified by ``key``.

        Raises:
            KeyError: if ``key`` does not match any registered segment.
        """
        button = self._require_button(key)
        changed = self._active_key != key
        self._active_key = key

        button.setChecked(True)
        self._refresh_all_icons()
        self._sync_indicator(animate=changed and self._has_positioned_indicator and self._animated)

        if emit and changed:
            self.selection_changed.emit(key)

    def set_segment_label(self, key: str, label: str) -> None:
        """Update the visible text of a segment."""
        button = self._require_button(key)
        button.setText(label)
        if not button.toolTip():
            button.setAccessibleName(label or key)
        self._sync_indicator(animate=False)

    def set_segment_tooltip(self, key: str, tooltip: str) -> None:
        """Update the tooltip (and accessible name) of a segment."""
        button = self._require_button(key)
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip or button.text() or key)

    def set_segment_enabled(self, key: str, enabled: bool) -> None:
        """Enable or disable a segment."""
        button = self._require_button(key)
        button.setEnabled(enabled)

    def refresh_icons(self) -> None:
        """Re-request every segment icon from the configured ``IconProvider``."""
        self._refresh_all_icons()

    # ----- Qt event overrides -------------------------------------------

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self._layout.activate()
        self._sync_indicator(animate=False)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._sync_indicator(animate=False)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        if event.type() == QEvent.Type.LanguageChange:
            self.setAccessibleName(self.tr("Segmented control"))
        super().changeEvent(event)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            key = event.key()
            if key in (
                Qt.Key.Key_Left,
                Qt.Key.Key_Right,
                Qt.Key.Key_Home,
                Qt.Key.Key_End,
            ) and self._handle_navigation_key(watched, key):
                return True
        return super().eventFilter(watched, event)

    # ----- Internal helpers ---------------------------------------------

    def _require_button(self, key: str) -> QPushButton:
        return self._buttons[key]

    def _on_button_clicked(self, key: str, checked: bool = False) -> None:
        if not checked:
            return
        if self._active_key == key:
            return
        self._active_key = key
        self._refresh_all_icons()
        self._sync_indicator(animate=self._has_positioned_indicator and self._animated)
        self.selection_changed.emit(key)

    def _handle_navigation_key(self, watched: QObject, key: int) -> bool:
        enabled_keys = [k for k in self._keys if self._buttons[k].isEnabled()]
        if not enabled_keys:
            return False

        current_key = next(
            (k for k in enabled_keys if self._buttons[k] is watched),
            self._active_key,
        )
        if current_key not in enabled_keys or key == Qt.Key.Key_Home:
            target_key = enabled_keys[0]
        elif key == Qt.Key.Key_End:
            target_key = enabled_keys[-1]
        elif key == Qt.Key.Key_Right:
            index = enabled_keys.index(current_key)
            target_key = enabled_keys[(index + 1) % len(enabled_keys)]
        else:
            index = enabled_keys.index(current_key)
            target_key = enabled_keys[(index - 1) % len(enabled_keys)]

        target_button = self._buttons[target_key]
        target_button.setFocus(Qt.FocusReason.TabFocusReason)
        if target_key != self._active_key:
            self.set_selected(target_key, emit=True)
        return True

    def _sync_indicator(self, *, animate: bool) -> None:
        if self._active_key is None or self._active_key not in self._buttons:
            self._indicator.hide()
            return

        button = self._buttons[self._active_key]
        target = button.geometry()
        if target.isEmpty():
            return

        self._indicator.lower()
        if not animate or not self._indicator.isVisible():
            self._indicator_animation.stop()
            self._indicator.setGeometry(target)
            self._indicator.show()
            self._has_positioned_indicator = True
            return

        self._indicator_animation.stop()
        self._indicator_animation.setStartValue(self._indicator.geometry())
        self._indicator_animation.setEndValue(target)
        self._indicator_animation.start()
        self._has_positioned_indicator = True

    def _refresh_all_icons(self) -> None:
        for key in self._keys:
            self._refresh_button_icon(key)

    def _refresh_button_icon(self, key: str) -> None:
        button = self._buttons[key]
        icon_name = self._icon_names.get(key)
        if not icon_name:
            return
        state = IconState.SELECTED if self._active_key == key else IconState.DEFAULT
        if self._icons is not None:
            button.setIcon(self._icons.icon(icon_name, state=state))
        if button.icon().isNull() and not button.text():
            fallback = self._icons.text_glyph(icon_name) if self._icons else "?"
            button.setText(fallback or "?")

    @staticmethod
    def _repolish(widget: QWidget) -> None:
        style = widget.style()
        if style is not None:
            style.unpolish(widget)
            style.polish(widget)
        widget.update()
