"""Unit tests for the slider-based color control widget."""

from __future__ import annotations

import re

import pytest
from PySide6.QtWidgets import QComboBox, QLabel

from cranioz.ui.widgets.sliders import ColorControl, ColorModel, LabeledSlider


def _channels(control: ColorControl) -> list[LabeledSlider]:
    channels: list[LabeledSlider] = []
    for index in range(4):
        channel = control.findChild(LabeledSlider, f"CraniozColorControlChannel{index}")
        assert channel is not None
        channels.append(channel)
    return channels


def _gradient_stops(
    channel: LabeledSlider,
) -> list[tuple[float, tuple[int, int, int]]]:
    pattern = re.compile(r"stop:([0-9.]+)\s+rgb\((\d+),\s*(\d+),\s*(\d+)\)")
    return [
        (float(position), (int(red), int(green), int(blue)))
        for position, red, green, blue in pattern.findall(channel.slider.styleSheet())
    ]


def test_defaults_to_rgb_with_normalized_color(qtbot) -> None:
    control = ColorControl(color=(0.2, 0.4, 0.6))
    qtbot.addWidget(control)

    assert control.model is ColorModel.RGB
    assert control.color == pytest.approx((0.2, 0.4, 0.6))
    channels = _channels(control)
    assert [channel.value for channel in channels[:3]] == [51, 102, 153]
    assert [channel.label for channel in channels[:3]] == ["R", "G", "B"]
    assert channels[3].isHidden() is True

    combo = control.findChild(QComboBox, "CraniozColorControlModel")
    assert combo is not None
    assert [combo.itemText(index) for index in range(combo.count())] == [
        "RGB",
        "CMYK",
        "HSV",
        "Hue / Chroma / Value",
    ]


def test_switching_model_converts_channels_without_changing_color(qtbot) -> None:
    control = ColorControl(color=(0.2, 0.4, 0.6))
    qtbot.addWidget(control)
    emitted: list[tuple[float, float, float]] = []
    control.color_changed.connect(emitted.append)
    channels = _channels(control)

    control.set_model(ColorModel.CMYK)
    assert control.model is ColorModel.CMYK
    assert control.color == pytest.approx((0.2, 0.4, 0.6))
    assert [channel.value for channel in channels] == [67, 33, 0, 40]
    assert all(not channel.isHidden() for channel in channels)

    control.set_model(ColorModel.HSV)
    assert [channel.value for channel in channels[:3]] == [210, 67, 60]
    assert [channel.label for channel in channels[:3]] == ["H", "S", "V"]

    control.set_model(ColorModel.HCV)
    assert [channel.value for channel in channels[:3]] == [210, 67, 60]
    assert [channel.label for channel in channels[:3]] == ["H", "C", "V"]

    control.set_model(ColorModel.RGB)
    assert [channel.value for channel in channels[:3]] == [51, 102, 153]
    assert channels[3].isHidden() is True
    assert emitted == []


def test_rgb_channel_change_emits_normalized_color(qtbot) -> None:
    control = ColorControl(color=(0.0, 0.0, 0.0))
    qtbot.addWidget(control)
    emitted: list[tuple[float, float, float]] = []
    control.color_changed.connect(emitted.append)
    red = _channels(control)[0]

    red.slider.setValue(128)

    assert control.color == pytest.approx((128 / 255.0, 0.0, 0.0))
    assert len(emitted) == 1
    assert emitted[0] == control.color


def test_cmyk_channel_changes_convert_to_rgb(qtbot) -> None:
    control = ColorControl(color=(1.0, 1.0, 1.0))
    qtbot.addWidget(control)
    control.set_model(ColorModel.CMYK)
    cyan, _magenta, _yellow, key = _channels(control)

    cyan.slider.setValue(50)
    assert control.color == pytest.approx((0.5, 1.0, 1.0))

    key.slider.setValue(50)
    assert control.color == pytest.approx((0.25, 0.5, 0.5))


def test_hsv_and_hcv_channel_changes_convert_to_rgb(qtbot) -> None:
    control = ColorControl(color=(1.0, 0.0, 0.0))
    qtbot.addWidget(control)
    channels = _channels(control)

    control.set_model(ColorModel.HSV)
    channels[0].slider.setValue(120)
    assert control.color == pytest.approx((0.0, 1.0, 0.0))

    control.set_color((1.0, 0.0, 0.0))
    control.set_model(ColorModel.HCV)
    channels[0].slider.setValue(240)
    assert control.color == pytest.approx((0.0, 0.0, 1.0))
    channels[1].slider.setValue(50)
    assert control.color == pytest.approx((0.5, 0.5, 1.0))
    channels[2].slider.setValue(50)
    assert control.color == pytest.approx((0.25, 0.25, 0.5))


def test_black_converts_to_cmyk_key_channel(qtbot) -> None:
    control = ColorControl(color=(0.0, 0.0, 0.0))
    qtbot.addWidget(control)

    control.set_model(ColorModel.CMYK)

    assert [channel.value for channel in _channels(control)] == [0, 0, 0, 100]


def test_set_color_updates_channels_without_emitting(qtbot) -> None:
    control = ColorControl(color=(0.0, 0.0, 0.0))
    qtbot.addWidget(control)
    emitted: list[tuple[float, float, float]] = []
    control.color_changed.connect(emitted.append)

    control.set_color((0.2, 0.4, 0.6))

    assert control.color == pytest.approx((0.2, 0.4, 0.6))
    assert [channel.value for channel in _channels(control)[:3]] == [51, 102, 153]
    assert emitted == []


def test_channel_tracks_sit_between_label_and_value(qtbot) -> None:
    control = ColorControl(color=(0.2, 0.4, 0.6))
    qtbot.addWidget(control)
    control.resize(360, 240)
    control.show()
    qtbot.waitExposed(control)

    channels = _channels(control)[:3]
    for channel in channels:
        label = channel.findChild(QLabel, "CraniozLabeledSliderLabel")
        value = channel.findChild(QLabel, "CraniozLabeledSliderValue")
        assert label is not None
        assert value is not None
        label_geometry = label.geometry()
        track_geometry = channel.slider.geometry()
        value_geometry = value.geometry()
        assert label_geometry.right() < track_geometry.left()
        assert track_geometry.right() < value_geometry.left()
        assert abs(label_geometry.center().y() - track_geometry.center().y()) <= 2
        assert abs(value_geometry.center().y() - track_geometry.center().y()) <= 2

    track_lefts = {channel.slider.geometry().left() for channel in channels}
    assert len(track_lefts) == 1


def test_rgb_channel_tracks_show_dynamic_gradients(qtbot) -> None:
    control = ColorControl(color=(0.2, 0.4, 0.6))
    qtbot.addWidget(control)
    red, green, blue = _channels(control)[:3]

    assert _gradient_stops(red) == [
        (0.0, (0, 102, 153)),
        (1.0, (255, 102, 153)),
    ]
    assert _gradient_stops(green) == [
        (0.0, (51, 0, 153)),
        (1.0, (51, 255, 153)),
    ]
    assert _gradient_stops(blue) == [
        (0.0, (51, 102, 0)),
        (1.0, (51, 102, 255)),
    ]

    red.slider.setValue(255)

    assert _gradient_stops(green) == [
        (0.0, (255, 0, 153)),
        (1.0, (255, 255, 153)),
    ]
    assert _gradient_stops(blue) == [
        (0.0, (255, 102, 0)),
        (1.0, (255, 102, 255)),
    ]


def test_hsv_channel_tracks_show_spectrum_and_updated_ranges(qtbot) -> None:
    control = ColorControl(color=(1.0, 0.0, 0.0))
    qtbot.addWidget(control)
    control.set_model(ColorModel.HSV)
    hue, saturation, value = _channels(control)[:3]

    assert [color for _position, color in _gradient_stops(hue)] == [
        (255, 0, 0),
        (255, 255, 0),
        (0, 255, 0),
        (0, 255, 255),
        (0, 0, 255),
        (255, 0, 255),
        (255, 0, 0),
    ]
    assert _gradient_stops(saturation) == [
        (0.0, (255, 255, 255)),
        (1.0, (255, 0, 0)),
    ]
    assert _gradient_stops(value) == [
        (0.0, (0, 0, 0)),
        (1.0, (255, 0, 0)),
    ]

    hue.slider.setValue(120)

    assert _gradient_stops(saturation) == [
        (0.0, (255, 255, 255)),
        (1.0, (0, 255, 0)),
    ]
    assert _gradient_stops(value) == [
        (0.0, (0, 0, 0)),
        (1.0, (0, 255, 0)),
    ]


def test_cmyk_channel_tracks_show_channel_gradients(qtbot) -> None:
    control = ColorControl(color=(1.0, 1.0, 1.0))
    qtbot.addWidget(control)
    control.set_model(ColorModel.CMYK)
    cyan, magenta, yellow, key = _channels(control)

    assert _gradient_stops(cyan) == [(0.0, (255, 255, 255)), (1.0, (0, 255, 255))]
    assert _gradient_stops(magenta) == [(0.0, (255, 255, 255)), (1.0, (255, 0, 255))]
    assert _gradient_stops(yellow) == [(0.0, (255, 255, 255)), (1.0, (255, 255, 0))]
    assert _gradient_stops(key) == [(0.0, (255, 255, 255)), (1.0, (0, 0, 0))]

    cyan.slider.setValue(50)

    assert control.color == pytest.approx((0.5, 1.0, 1.0))
    assert _gradient_stops(magenta) == [
        (0.0, (128, 255, 255)),
        (1.0, (128, 0, 255)),
    ]


@pytest.mark.parametrize(
    "color",
    [
        (1.5, 0.0, 0.0),
        (-0.1, 0.0, 0.0),
        (float("nan"), 0.0, 0.0),
        (0.5, 0.5),
    ],
)
def test_invalid_color_is_rejected(qtbot, color: tuple[float, ...]) -> None:
    control = ColorControl()
    qtbot.addWidget(control)

    with pytest.raises(ValueError, match="color"):
        control.set_color(color)  # type: ignore[arg-type]
