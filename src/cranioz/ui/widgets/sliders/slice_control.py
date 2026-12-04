"""Compact floating slider used for slice navigation."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QCursor, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)


class SliceControl(QWidget):
    """A compact slice counter and slider that floats over a viewport.

    The widget includes a transparent bottom inset so the visible panel can be
    suspended above the viewport edge without reserving a layout row. It rests
    semi-transparent and reveals itself when clicked or approached by the
    pointer.
    """

    value_changed = Signal(int)

    _PANEL_HEIGHT = 28
    _DEFAULT_BOTTOM_MARGIN = 12
    _DEFAULT_WIDTH = 220
    _MINIMUM_WIDTH = 160
    _MAXIMUM_WIDTH = 320
    _DEFAULT_IDLE_OPACITY = 0.32
    _DEFAULT_REVEAL_DISTANCE = 28
    _DEFAULT_FADE_DELAY_MS = 900
    _REVEAL_DURATION_MS = 160
    _FADE_DURATION_MS = 280

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        object_name_prefix: str = "slice_control",
        bottom_margin: int = _DEFAULT_BOTTOM_MARGIN,
        idle_opacity: float = _DEFAULT_IDLE_OPACITY,
        reveal_distance: int = _DEFAULT_REVEAL_DISTANCE,
        fade_delay_ms: int = _DEFAULT_FADE_DELAY_MS,
    ) -> None:
        super().__init__(parent)
        if bottom_margin < 0:
            raise ValueError("bottom_margin must be >= 0")
        if not 0.0 <= idle_opacity <= 1.0:
            raise ValueError("idle_opacity must be between 0.0 and 1.0")
        if reveal_distance < 0:
            raise ValueError("reveal_distance must be >= 0")
        if fade_delay_ms < 0:
            raise ValueError("fade_delay_ms must be >= 0")

        self.setObjectName(f"{object_name_prefix}.overlay")
        self.setProperty("class", "slice-control-overlay")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumWidth(self._MINIMUM_WIDTH)
        self.setMaximumWidth(self._MAXIMUM_WIDTH)
        self.setFixedHeight(self._PANEL_HEIGHT + bottom_margin)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, bottom_margin)
        outer.setSpacing(0)

        self._panel = QFrame(self)
        self._panel.setObjectName(f"{object_name_prefix}.slice_control")
        self._panel.setProperty("class", "slice-control-panel")
        self._panel.setFixedHeight(self._PANEL_HEIGHT)

        panel_layout = QHBoxLayout(self._panel)
        panel_layout.setContentsMargins(10, 2, 10, 2)
        panel_layout.setSpacing(8)

        self._value_label = QLabel("0 / 0", self._panel)
        self._value_label.setObjectName(f"{object_name_prefix}.slice_label")
        self._value_label.setProperty("class", "slice-control-value")
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._value_label.setMinimumWidth(48)

        self._slider = QSlider(Qt.Orientation.Horizontal, self._panel)
        self._slider.setObjectName(f"{object_name_prefix}.slider")
        self._slider.setProperty("class", "slice-control-slider")
        self._slider.setMinimum(0)
        self._slider.setMaximum(0)
        self._slider.setValue(0)
        self._slider.setSingleStep(1)
        self._slider.setPageStep(10)

        panel_layout.addWidget(self._value_label)
        panel_layout.addWidget(self._slider, stretch=1)
        outer.addWidget(self._panel)

        self._slider.valueChanged.connect(self._on_value_changed)
        self._configure_visibility(idle_opacity, reveal_distance, fade_delay_ms)

    def _configure_visibility(
        self,
        idle_opacity: float,
        reveal_distance: int,
        fade_delay_ms: int,
    ) -> None:
        self._idle_opacity = idle_opacity
        self._reveal_distance = reveal_distance
        self._pointer_is_near = False
        self._watched_view_widgets: list[QWidget] = []

        self._opacity_effect = QGraphicsOpacityEffect(self)
        self._opacity_effect.setOpacity(idle_opacity)
        self.setGraphicsEffect(self._opacity_effect)

        self._opacity_animation = QPropertyAnimation(
            self._opacity_effect,
            b"opacity",
            self,
        )
        self._opacity_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._fade_timer = QTimer(self)
        self._fade_timer.setSingleShot(True)
        self._fade_timer.setInterval(fade_delay_ms)
        self._fade_timer.timeout.connect(self._fade_if_pointer_is_away)

        for watched in (self, self._panel, self._value_label, self._slider):
            watched.setMouseTracking(True)
            watched.installEventFilter(self)

    @property
    def slider(self) -> QSlider:
        """Return the underlying slider for view-specific signal wiring."""
        return self._slider

    @property
    def value_label(self) -> QLabel:
        """Return the slice counter label."""
        return self._value_label

    @property
    def minimum(self) -> int:
        return self._slider.minimum()

    @property
    def maximum(self) -> int:
        return self._slider.maximum()

    @property
    def value(self) -> int:
        return self._slider.value()

    @property
    def opacity(self) -> float:
        """Return the current rendered opacity."""
        return self._opacity_effect.opacity()

    @property
    def pointer_is_near(self) -> bool:
        """Return whether the pointer is inside the reveal area."""
        return self._pointer_is_near

    def watch_view(self, widget: QWidget) -> None:
        """Observe pointer proximity and clicks on a View's interactive area."""
        if widget in self._watched_view_widgets:
            return
        self._watched_view_widgets.append(widget)
        widget.setMouseTracking(True)
        widget.installEventFilter(self)

    def reveal(self) -> None:
        """Animate to full visibility."""
        self._animate_opacity(1.0, self._REVEAL_DURATION_MS)

    def fade(self) -> None:
        """Animate back to the resting opacity when the pointer is away."""
        if self._pointer_is_near:
            return
        self._animate_opacity(self._idle_opacity, self._FADE_DURATION_MS)

    def update_pointer_position(self, global_position: QPoint) -> None:
        """Update visibility based on pointer distance from the control."""
        if self._is_near_control(global_position):
            self._pointer_is_near = True
            self._fade_timer.stop()
            self.reveal()
            return

        if self._pointer_is_near:
            self._pointer_is_near = False
            self._schedule_fade()

    def set_range(self, minimum: int, maximum: int, value: int) -> None:
        """Set the slider range and current value without emitting signals."""
        if maximum < minimum:
            raise ValueError("maximum must be >= minimum")

        self._slider.blockSignals(True)
        try:
            self._slider.setMinimum(minimum)
            self._slider.setMaximum(maximum)
            self._slider.setValue(value)
        finally:
            self._slider.blockSignals(False)
        self._update_value_label()

    def set_value(self, value: int) -> None:
        """Set the current value without emitting ``value_changed``."""
        self._slider.blockSignals(True)
        try:
            self._slider.setValue(value)
        finally:
            self._slider.blockSignals(False)
        self._update_value_label()

    def _on_value_changed(self, value: int) -> None:
        self._update_value_label()
        self.value_changed.emit(value)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        is_view_widget = watched in self._watched_view_widgets
        is_control_widget = watched in (self, self._panel, self._value_label, self._slider)
        if not is_view_widget and not is_control_widget:
            return super().eventFilter(watched, event)

        event_type = event.type()
        if event_type in (QEvent.Type.Enter, QEvent.Type.MouseMove):
            if isinstance(event, QMouseEvent):
                self.update_pointer_position(event.globalPosition().toPoint())
            else:
                self.update_pointer_position(QCursor.pos())
        elif event_type == QEvent.Type.MouseButtonPress:
            if isinstance(event, QMouseEvent):
                self._handle_press(event.globalPosition().toPoint())
        elif event_type == QEvent.Type.Leave and is_view_widget:
            self._pointer_is_near = False
            self._schedule_fade()

        return super().eventFilter(watched, event)

    def _handle_press(self, global_position: QPoint) -> None:
        self.update_pointer_position(global_position)
        self.reveal()
        self._schedule_fade()

    def _schedule_fade(self) -> None:
        if not self._pointer_is_near:
            self._fade_timer.start()

    def _fade_if_pointer_is_away(self) -> None:
        if not self._pointer_is_near:
            self.fade()

    def _is_near_control(self, global_position: QPoint) -> bool:
        global_top_left = self.mapToGlobal(QPoint(0, 0))
        reveal_rect = (
            self.rect()
            .translated(global_top_left)
            .adjusted(
                -self._reveal_distance,
                -self._reveal_distance,
                self._reveal_distance,
                self._reveal_distance,
            )
        )
        return reveal_rect.contains(global_position)

    def _animate_opacity(self, target: float, duration_ms: int) -> None:
        if abs(self._opacity_effect.opacity() - target) < 0.001:
            return
        self._opacity_animation.stop()
        self._opacity_animation.setDuration(duration_ms)
        self._opacity_animation.setStartValue(self._opacity_effect.opacity())
        self._opacity_animation.setEndValue(target)
        self._opacity_animation.start()

    def _update_value_label(self) -> None:
        self._value_label.setText(f"{self._slider.value() + 1} / {self._slider.maximum() + 1}")
