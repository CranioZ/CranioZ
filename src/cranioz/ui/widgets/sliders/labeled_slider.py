"""LabeledSlider: a QSlider paired with a label and value readout.

A reusable composite widget that presents a slider together with a text label
and the current numeric value. It is cataloged as ``SingleSlider`` in the
widget catalog (QSlider + optional label).

Consumers interact through ``label``, ``value``, ``minimum``, ``maximum`` and
the ``value_changed`` signal. Pass ``inline=True`` to place the label, slider
and value readout in one horizontal row. The internal QSlider and value label
are implementation details.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)


class LabeledSlider(QWidget):
    """A label + QSlider + value readout composite widget.

    The slider drives the public ``value``. The value label always reflects
    the current slider value. Changing the range clamps the current value to
    the new interval without emitting ``value_changed``. By default the label
    and value share a header row above the slider; with ``inline=True`` all
    three controls share a single horizontal row.
    """

    value_changed = Signal(int)

    def __init__(
        self,
        label: str = "",
        parent: QWidget | None = None,
        *,
        minimum: int = 0,
        maximum: int = 100,
        value: int = 0,
        orientation: Qt.Orientation = Qt.Orientation.Horizontal,
        inline: bool = False,
    ) -> None:
        super().__init__(parent)
        if maximum < minimum:
            raise ValueError("maximum must be >= minimum")
        if not minimum <= value <= maximum:
            raise ValueError("value must be within [minimum, maximum]")

        self._label_widget = QLabel(label, self)
        self._label_widget.setObjectName("CraniozLabeledSliderLabel")
        self._label_widget.setProperty("class", "labeled-slider-label")

        self._slider = QSlider(orientation, self)
        self._slider.setObjectName("CraniozLabeledSlider")
        self._slider.setProperty("class", "labeled-slider")
        self._slider.setMinimum(minimum)
        self._slider.setMaximum(maximum)
        self._slider.setValue(value)
        self._slider.setSingleStep(1)

        self._value_label = QLabel(self)
        self._value_label.setObjectName("CraniozLabeledSliderValue")
        self._value_label.setProperty("class", "labeled-slider-value")
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._value_label.setMinimumWidth(40)

        if inline:
            row_layout = QHBoxLayout(self)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            row_layout.addWidget(self._label_widget, 0, Qt.AlignmentFlag.AlignVCenter)
            row_layout.addWidget(self._slider, 1)
            row_layout.addWidget(self._value_label, 0, Qt.AlignmentFlag.AlignVCenter)
        else:
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(4)

            header = QHBoxLayout()
            header.setContentsMargins(0, 0, 0, 0)
            header.setSpacing(8)
            header.addWidget(self._label_widget)
            header.addStretch(1)
            header.addWidget(self._value_label)
            layout.addLayout(header)
            layout.addWidget(self._slider)

        self._slider.valueChanged.connect(self._on_value_changed)
        self._update_value_label()

        self.setAccessibleName(label or "Labeled slider")

    # ---- internals ---------------------------------------------------
    def _on_value_changed(self, value: int) -> None:
        self._update_value_label()
        self.value_changed.emit(value)

    def _update_value_label(self) -> None:
        self._value_label.setText(str(self._slider.value()))

    # ---- properties --------------------------------------------------
    @property
    def label(self) -> str:
        return self._label_widget.text()

    @label.setter
    def label(self, value: str) -> None:
        self._label_widget.setText(value)
        self.setAccessibleName(value or "Labeled slider")

    @property
    def value(self) -> int:
        return self._slider.value()

    @value.setter
    def value(self, value: int) -> None:
        self.set_value(value)

    @property
    def minimum(self) -> int:
        return self._slider.minimum()

    @property
    def maximum(self) -> int:
        return self._slider.maximum()

    @property
    def slider(self) -> QSlider:
        """Return the underlying QSlider for view-specific signal wiring."""
        return self._slider

    @property
    def label_widget(self) -> QLabel:
        """Return the text label widget."""
        return self._label_widget

    @property
    def value_label(self) -> QLabel:
        """Return the value readout label."""
        return self._value_label

    # ---- public methods ----------------------------------------------
    def set_label(self, text: str) -> None:
        self.label = text

    def set_value(self, value: int) -> None:
        """Set the current value without emitting ``value_changed``."""
        minimum = self._slider.minimum()
        maximum = self._slider.maximum()
        if not minimum <= value <= maximum:
            raise ValueError("value must be within [minimum, maximum]")
        self._slider.blockSignals(True)
        try:
            self._slider.setValue(value)
        finally:
            self._slider.blockSignals(False)
        self._update_value_label()

    def set_range(self, minimum: int, maximum: int) -> None:
        """Set the slider range and clamp the current value.

        The current value is clamped to the new interval without emitting
        ``value_changed``.
        """
        if maximum < minimum:
            raise ValueError("maximum must be >= minimum")
        self._slider.blockSignals(True)
        try:
            self._slider.setMinimum(minimum)
            self._slider.setMaximum(maximum)
            self._slider.setValue(max(minimum, min(maximum, self._slider.value())))
        finally:
            self._slider.blockSignals(False)
        self._update_value_label()
