"""ColorControl: edit an RGB color through model-specific channel sliders.

The control offers four interchangeable color representations:

- ``RGB``: red, green and blue channels on a 0-255 scale.
- ``CMYK``: cyan, magenta, yellow and key (black) channels on a 0-100 scale.
- ``HSV``: hue (0-360 degrees), saturation and value (0-100).
- ``HCV``: dental Hue, Chroma and Value approximation, mapped to HSV hue,
  saturation and value respectively (0-360, 0-100, 0-100).

The ``HCV`` mode is a UI approximation of dental shade coordinates and does
not implement a colorimetric Munsell or shade-guide conversion model.

The widget owns a canonical normalized RGB color in ``[0, 1]``. Changing the
representation converts the canonical color for display without modifying it.
Each channel slider renders a live gradient across its range while the other
channels remain at their current values.
"""

from __future__ import annotations

import colorsys
import math
from enum import StrEnum

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QVBoxLayout, QWidget

from .labeled_slider import LabeledSlider

_RGB = "rgb"
_CMYK = "cmyk"
_HSV = "hsv"
_HCV = "hcv"


class ColorModel(StrEnum):
    """Color representation edited by the channel sliders."""

    RGB = _RGB
    CMYK = _CMYK
    HSV = _HSV
    HCV = _HCV


_MODEL_LABELS = {
    ColorModel.RGB: "RGB",
    ColorModel.CMYK: "CMYK",
    ColorModel.HSV: "HSV",
    ColorModel.HCV: "Hue / Chroma / Value",
}

_MODEL_ORDER: tuple[ColorModel, ...] = (
    ColorModel.RGB,
    ColorModel.CMYK,
    ColorModel.HSV,
    ColorModel.HCV,
)

_CHANNEL_SPECS: dict[ColorModel, tuple[tuple[str, str, int], ...]] = {
    ColorModel.RGB: (("R", "Red", 255), ("G", "Green", 255), ("B", "Blue", 255)),
    ColorModel.CMYK: (
        ("C", "Cyan", 100),
        ("M", "Magenta", 100),
        ("Y", "Yellow", 100),
        ("K", "Key (black)", 100),
    ),
    ColorModel.HSV: (("H", "Hue", 360), ("S", "Saturation", 100), ("V", "Value", 100)),
    ColorModel.HCV: (("H", "Hue", 360), ("C", "Chroma", 100), ("V", "Value", 100)),
}


def _clamp_unit(value: float) -> float:
    return max(0.0, min(1.0, value))


def _validate_rgb(color: tuple[float, float, float]) -> tuple[float, float, float]:
    if not isinstance(color, tuple) or len(color) != 3:
        raise ValueError("color must be a three-component RGB tuple")
    red, green, blue = color
    for channel in (red, green, blue):
        if not isinstance(channel, (int, float)) or isinstance(channel, bool):
            raise ValueError("color components must be finite values between 0.0 and 1.0")
        if not math.isfinite(channel) or not 0.0 <= float(channel) <= 1.0:
            raise ValueError("color components must be finite values between 0.0 and 1.0")
    return (float(red), float(green), float(blue))


def _rgb_to_cmyk(color: tuple[float, float, float]) -> tuple[float, float, float, float]:
    red, green, blue = color
    key = 1.0 - max(red, green, blue)
    if key >= 1.0:
        return (0.0, 0.0, 0.0, 1.0)
    denominator = 1.0 - key
    cyan = (1.0 - red - key) / denominator
    magenta = (1.0 - green - key) / denominator
    yellow = (1.0 - blue - key) / denominator
    return (
        _clamp_unit(cyan),
        _clamp_unit(magenta),
        _clamp_unit(yellow),
        _clamp_unit(key),
    )


def _cmyk_to_rgb(color: tuple[float, float, float, float]) -> tuple[float, float, float]:
    cyan, magenta, yellow, key = color
    remaining = 1.0 - _clamp_unit(key)
    return (
        _clamp_unit((1.0 - _clamp_unit(cyan)) * remaining),
        _clamp_unit((1.0 - _clamp_unit(magenta)) * remaining),
        _clamp_unit((1.0 - _clamp_unit(yellow)) * remaining),
    )


def _rgb_to_hsv(color: tuple[float, float, float]) -> tuple[float, float, float]:
    hue, saturation, value = colorsys.rgb_to_hsv(*color)
    return (hue, saturation, value)


def _hsv_to_rgb(hue: float, saturation: float, value: float) -> tuple[float, float, float]:
    red, green, blue = colorsys.hsv_to_rgb(
        _clamp_unit(hue),
        _clamp_unit(saturation),
        _clamp_unit(value),
    )
    return (_clamp_unit(red), _clamp_unit(green), _clamp_unit(blue))


_ColorStops = tuple[tuple[float, tuple[float, float, float]], ...]


def _format_rgb(color: tuple[float, float, float]) -> str:
    red, green, blue = (round(_clamp_unit(channel) * 255) for channel in color)
    return f"rgb({red}, {green}, {blue})"


def _contrast_outline(color: tuple[float, float, float]) -> str:
    red, green, blue = color
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    if luminance > 0.5:
        return "rgba(20, 20, 20, 220)"
    return "rgba(245, 245, 245, 235)"


def _channel_gradient_stops(
    model: ColorModel,
    channel: int,
    values: tuple[int, ...],
) -> _ColorStops:
    """Return RGB gradient stops for one channel with the others fixed."""
    if model is ColorModel.RGB:
        channels = [values[index] / 255.0 for index in range(3)]
        low = [*channels]
        high = [*channels]
        low[channel] = 0.0
        high[channel] = 1.0
        return (
            (0.0, (low[0], low[1], low[2])),
            (1.0, (high[0], high[1], high[2])),
        )
    if model is ColorModel.CMYK:
        channels = [values[index] / 100.0 for index in range(4)]
        low = [*channels]
        high = [*channels]
        low[channel] = 0.0
        high[channel] = 1.0
        return (
            (0.0, _cmyk_to_rgb((low[0], low[1], low[2], low[3]))),
            (1.0, _cmyk_to_rgb((high[0], high[1], high[2], high[3]))),
        )
    hue = values[0] / 360.0
    saturation = values[1] / 100.0
    value = values[2] / 100.0
    if channel == 0:
        return tuple((step / 6.0, _hsv_to_rgb(step / 6.0, saturation, value)) for step in range(7))
    if channel == 1:
        return (
            (0.0, _hsv_to_rgb(hue, 0.0, value)),
            (1.0, _hsv_to_rgb(hue, 1.0, value)),
        )
    return (
        (0.0, _hsv_to_rgb(hue, saturation, 0.0)),
        (1.0, _hsv_to_rgb(hue, saturation, 1.0)),
    )


def _channel_stylesheet(
    stops: _ColorStops,
    handle_color: tuple[float, float, float],
) -> str:
    gradient = ", ".join(f"stop:{position:.4f} {_format_rgb(color)}" for position, color in stops)
    handle = _format_rgb(handle_color)
    return (
        "QSlider { background: transparent; min-height: 26px; max-height: 26px; }\n"
        "QSlider::groove:horizontal {\n"
        "    height: 12px;\n"
        "    border-radius: 6px;\n"
        "    border: 1px solid rgba(0, 0, 0, 80);\n"
        f"    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, {gradient});\n"
        "}\n"
        "QSlider::sub-page:horizontal, QSlider::add-page:horizontal {\n"
        "    background: transparent;\n"
        "    border: none;\n"
        "    border-radius: 6px;\n"
        "}\n"
        "QSlider::handle:horizontal {\n"
        "    width: 14px;\n"
        "    height: 14px;\n"
        "    margin: -3px 0;\n"
        "    border-radius: 9px;\n"
        f"    background-color: {handle};\n"
        f"    border: 2px solid {_contrast_outline(handle_color)};\n"
        "}\n"
    )


class ColorControl(QWidget):
    """Edit a normalized RGB color using RGB, CMYK, HSV, or dental HCV sliders.

    Consumers interact through ``color``, ``model``, ``set_color``,
    ``set_model`` and the ``color_changed`` signal. ``set_color`` and
    ``set_model`` update the presentation without emitting ``color_changed``.
    """

    color_changed = Signal(object)  # tuple[float, float, float]

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        color: tuple[float, float, float] = (0.8, 0.8, 0.8),
        model: ColorModel = ColorModel.RGB,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("CraniozColorControl")
        self._color = _validate_rgb(color)
        self._model = model

        self._combo = QComboBox(self)
        self._combo.setObjectName("CraniozColorControlModel")
        self._combo.setAccessibleName("Color representation")
        for candidate in _MODEL_ORDER:
            self._combo.addItem(_MODEL_LABELS[candidate], candidate.value)
        self._combo.setCurrentIndex(self._combo.findData(model.value))

        self._sliders: tuple[LabeledSlider, ...] = tuple(
            LabeledSlider(parent=self, inline=True) for _ in range(4)
        )
        self._channel_styles: list[str] = [""] * 4
        for index, slider in enumerate(self._sliders):
            slider.setObjectName(f"CraniozColorControlChannel{index}")
            slider.setProperty("class", "color-control-channel")
            slider.label_widget.setMinimumWidth(18)
            slider.value_changed.connect(
                lambda value, channel=index: self._on_channel_changed(channel, value)
            )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._combo)
        for slider in self._sliders:
            layout.addWidget(slider)

        self._combo.currentIndexChanged.connect(self._on_model_changed)
        self._refresh_channels()

    # ---- properties --------------------------------------------------
    @property
    def color(self) -> tuple[float, float, float]:
        """Return the current normalized RGB color."""
        return self._color

    @property
    def model(self) -> ColorModel:
        """Return the active color representation."""
        return self._model

    # ---- public methods ----------------------------------------------
    def set_color(self, color: tuple[float, float, float]) -> None:
        """Set the normalized RGB color without emitting ``color_changed``."""
        validated = _validate_rgb(color)
        if validated == self._color:
            return
        self._color = validated
        self._refresh_channels()

    def set_model(self, model: ColorModel) -> None:
        """Change the active color representation without altering the color."""
        index = self._combo.findData(model.value)
        if index < 0:
            raise ValueError(f"unsupported color model: {model!r}")
        self._combo.setCurrentIndex(index)

    # ---- internals ---------------------------------------------------
    def _on_model_changed(self, index: int) -> None:
        raw_value = self._combo.itemData(index)
        if raw_value is None:
            return
        try:
            model = ColorModel(raw_value)
        except ValueError:
            return
        if model is self._model:
            return
        self._model = model
        self._refresh_channels()

    def _on_channel_changed(self, channel: int, value: int) -> None:
        del channel, value
        self._color = self._color_from_sliders()
        self._refresh_gradients()
        self.color_changed.emit(self._color)

    def _channel_values(self) -> tuple[int, ...]:
        return tuple(slider.value for slider in self._sliders)

    def _color_from_sliders(self) -> tuple[float, float, float]:
        values = self._channel_values()
        if self._model is ColorModel.RGB:
            return _validate_rgb(
                (
                    values[0] / 255.0,
                    values[1] / 255.0,
                    values[2] / 255.0,
                )
            )
        if self._model is ColorModel.CMYK:
            return _cmyk_to_rgb(
                (
                    values[0] / 100.0,
                    values[1] / 100.0,
                    values[2] / 100.0,
                    values[3] / 100.0,
                )
            )
        hue = values[0] / 360.0
        secondary = values[1] / 100.0
        value = values[2] / 100.0
        return _hsv_to_rgb(hue, secondary, value)

    def _refresh_channels(self) -> None:
        values = self._display_values()
        specs = _CHANNEL_SPECS[self._model]
        for index, slider in enumerate(self._sliders):
            if index >= len(specs):
                slider.hide()
                continue
            label, accessible_name, maximum = specs[index]
            slider.set_label(label)
            slider.set_range(0, maximum)
            slider.set_value(values[index])
            slider.slider.setAccessibleName(accessible_name)
            slider.setAccessibleName(accessible_name)
            slider.show()
        self._refresh_gradients()

    def _refresh_gradients(self) -> None:
        values = self._display_values()
        specs = _CHANNEL_SPECS[self._model]
        for index, slider in enumerate(self._sliders):
            if index >= len(specs):
                continue
            style = _channel_stylesheet(
                _channel_gradient_stops(self._model, index, values),
                self._color,
            )
            if style == self._channel_styles[index]:
                continue
            slider.slider.setStyleSheet(style)
            self._channel_styles[index] = style

    def _display_values(self) -> tuple[int, ...]:
        if self._model is ColorModel.RGB:
            red, green, blue = self._color
            return (round(red * 255), round(green * 255), round(blue * 255))
        if self._model is ColorModel.CMYK:
            cyan, magenta, yellow, key = _rgb_to_cmyk(self._color)
            return (
                round(cyan * 100),
                round(magenta * 100),
                round(yellow * 100),
                round(key * 100),
            )
        hue, saturation, value = _rgb_to_hsv(self._color)
        return (round(hue * 360), round(saturation * 100), round(value * 100))
