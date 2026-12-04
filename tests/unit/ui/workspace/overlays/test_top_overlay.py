"""Tests for TopOverlay.

The TopOverlay is the first concrete Overlay. It materializes the
Top Bar geometry: a fixed-height widget anchored to the top of the
Central Region with fixed outer margins and no internal content margin.

The tests verify:

- Identity: overlay_id and target_region are stable constants.
- Widget: widget() returns the same QWidget across calls.
- Fixed height: the widget has a fixed height equal to the
  configured one.
- Reposition: given Bounds, the widget's geometry is computed with
  the documented margins and height.
- Narrow regions: the width is clamped to 0 instead of going
  negative.
- Visibility: set_visible toggles the widget's visibility without
  destroying it.
- Custom parameters: non-default height and margins work.
- content_layout(): exposes a QLayout for future content.

Block 5.5:
- ``minimum_width()`` is dynamic (sum of the three segments'
  sizeHints plus the layout margins/spacings).
- ``reposition()`` respects the Bounds it receives, even if
  narrower than ``minimum_width()``. The Workspace is responsible
  for keeping the Central Area wide enough.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QLayout, QPushButton, QWidget
from pytestqt.qtbot import QtBot

from cranioz.ui.workspace.areas.placement import Placement
from cranioz.ui.workspace.overlays.region import Bounds
from cranioz.ui.workspace.overlays.top_overlay import (
    TopOverlay,
    TopOverlayError,
)

# ----- Fixtures -----------------------------------------------------


@pytest.fixture
def overlay(qtbot: QtBot) -> TopOverlay:
    ov = TopOverlay()
    qtbot.addWidget(ov.widget())
    return ov


# ----- Identity -----------------------------------------------------


def test_overlay_id_is_stable(overlay: TopOverlay) -> None:
    assert overlay.overlay_id == "overlay.top_bar"


def test_target_region_is_central(overlay: TopOverlay) -> None:
    assert overlay.target_region is Placement.CENTRAL


def test_class_constants_are_accessible() -> None:
    assert TopOverlay.OVERLAY_ID == "overlay.top_bar"
    assert TopOverlay.TARGET_REGION is Placement.CENTRAL
    assert TopOverlay.DEFAULT_HEIGHT == 40
    assert TopOverlay.DEFAULT_MARGIN_X == 8
    assert TopOverlay.DEFAULT_MARGIN_Y == 8


# ----- Widget -------------------------------------------------------


def test_widget_returns_qwidget(overlay: TopOverlay) -> None:
    assert isinstance(overlay.widget(), QWidget)


def test_widget_is_a_qframe(overlay: TopOverlay) -> None:
    assert isinstance(overlay.widget(), QFrame)


def test_widget_is_stable_across_calls(overlay: TopOverlay) -> None:
    assert overlay.widget() is overlay.widget()


def test_widget_has_object_name(overlay: TopOverlay) -> None:
    assert overlay.widget().objectName() == "top_overlay"


def test_widget_uses_reusable_floating_glass_surface(overlay: TopOverlay) -> None:
    widget = overlay.widget()

    assert widget.property("surface") == "floating_glass"
    assert widget.property("role") == "top_bar"
    assert widget.testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
    # WA_TranslucentBackground also enables WA_NoSystemBackground and
    # prevents the alpha-composited QSS gradient from being painted.
    assert not widget.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    assert widget.styleSheet() == ""


def test_segment_containers_are_transparent_content_layers(overlay: TopOverlay) -> None:
    segments = (
        overlay.left_segment(),
        overlay.center_segment(),
        overlay.right_segment(),
    )

    for segment in segments:
        assert segment.property("class") == "top-overlay-content"


def test_widget_has_fixed_height(overlay: TopOverlay) -> None:
    widget = overlay.widget()
    assert widget.minimumHeight() == 40
    assert widget.maximumHeight() == 40


# ----- Reposition ---------------------------------------------------


def test_reposition_sets_geometry_according_to_bounds(
    overlay: TopOverlay,
) -> None:
    bounds = Bounds(x=100.0, y=50.0, width=800.0, height=600.0)
    overlay.reposition(bounds)

    geom = overlay.widget().geometry()
    # x = bounds.x + margin_x = 100 + 8 = 108
    # y = bounds.y + margin_y = 50 + 8 = 58
    # width = bounds.width - 2 * margin_x = 800 - 16 = 784
    # height = fixed_height = 40
    assert geom.x() == 108
    assert geom.y() == 58
    assert geom.width() == 784
    assert geom.height() == 40


def test_reposition_with_origin_bounds(overlay: TopOverlay) -> None:
    bounds = Bounds(x=0.0, y=0.0, width=1000.0, height=800.0)
    overlay.reposition(bounds)

    geom = overlay.widget().geometry()
    assert geom.x() == 8
    assert geom.y() == 8
    assert geom.width() == 1000 - 16
    assert geom.height() == 40


def test_reposition_respects_bounds_when_narrower_than_minimum(
    overlay: TopOverlay,
) -> None:
    """Block 5.5: the Top Bar respects the Region bounds, even if
    narrower than ``minimum_width()``.

    The previous behavior was to overflow the Region when narrower
    than ``minimum_width()``. The new behavior is to respect the
    bounds. The Workspace is responsible for keeping the Central Area
    wide enough (``_apply_default_splitter_sizes`` reserves at least
    ``minimum_width()`` for the Central Area).
    """
    bounds = Bounds(x=0.0, y=0.0, width=10.0, height=100.0)
    overlay.reposition(bounds)

    geom = overlay.widget().geometry()
    # 10 - 2 * 8 (margins) = -6 → clamped to 0.
    assert geom.width() == 0
    assert geom.height() == 40


def test_reposition_uses_bounds_width_when_above_minimum(
    overlay: TopOverlay,
) -> None:
    """Block 5.5: when the Region is wide enough, the Top Bar
    respects the Region's width (minus margins)."""
    bounds = Bounds(x=100.0, y=50.0, width=800.0, height=600.0)
    overlay.reposition(bounds)

    geom = overlay.widget().geometry()
    # 800 - 2*8 = 784 > min_width, so bounds width wins.
    assert geom.width() == 800 - 2 * 8
    assert geom.x() == 100 + 8
    assert geom.y() == 50 + 8


def test_minimum_width_is_zero_when_segments_empty(overlay: TopOverlay) -> None:
    """The default minimum is the layout's margins + spacings only
    (segments are empty in a fresh TopOverlay)."""
    # 2 * margin + 2 * spacing = 0 + 8 = 8
    assert overlay.minimum_width() == 8


def test_minimum_width_grows_with_content(qtbot: QtBot) -> None:
    """Adding content to the segments increases the minimum width."""
    overlay = TopOverlay()
    qtbot.addWidget(overlay.widget())

    before = overlay.minimum_width()

    # Add a 200x30 widget to the center segment.
    content = QLabel("x" * 20)
    content.setFixedWidth(200)
    content.setFixedHeight(30)
    overlay.set_center_content(content)

    after = overlay.minimum_width()
    assert after > before, f"before={before}, after={after}"


def test_reposition_is_idempotent(overlay: TopOverlay) -> None:
    bounds = Bounds(x=10.0, y=20.0, width=500.0, height=400.0)
    overlay.reposition(bounds)
    first = overlay.widget().geometry()

    overlay.reposition(bounds)
    second = overlay.widget().geometry()

    assert first == second


def test_reposition_can_be_called_multiple_times(
    overlay: TopOverlay,
) -> None:
    overlay.reposition(Bounds(x=0.0, y=0.0, width=100.0, height=100.0))
    overlay.reposition(Bounds(x=50.0, y=60.0, width=700.0, height=600.0))

    geom = overlay.widget().geometry()
    assert geom.x() == 58
    assert geom.y() == 68
    assert geom.width() == 700 - 16


# ----- Visibility ---------------------------------------------------


def test_overlay_starts_visible(overlay: TopOverlay) -> None:
    assert overlay.is_visible() is True


def test_set_visible_false_hides_widget(overlay: TopOverlay) -> None:
    overlay.set_visible(False)
    assert overlay.is_visible() is False
    assert overlay.widget().isVisible() is False


def test_set_visible_true_shows_widget(overlay: TopOverlay) -> None:
    overlay.set_visible(False)
    overlay.set_visible(True)
    assert overlay.is_visible() is True


def test_visibility_toggle_does_not_destroy_widget(
    overlay: TopOverlay,
) -> None:
    widget = overlay.widget()
    overlay.set_visible(False)
    overlay.set_visible(True)
    assert overlay.widget() is widget


# ----- Custom parameters --------------------------------------------


def test_custom_height(qtbot: QtBot) -> None:
    ov = TopOverlay(height=60)
    qtbot.addWidget(ov.widget())

    assert ov.height == 60
    assert ov.widget().minimumHeight() == 60
    assert ov.widget().maximumHeight() == 60

    ov.reposition(Bounds(x=0.0, y=0.0, width=100.0, height=100.0))
    assert ov.widget().geometry().height() == 60


def test_custom_margins(qtbot: QtBot) -> None:
    ov = TopOverlay(margin_x=20, margin_y=15)
    qtbot.addWidget(ov.widget())

    assert ov.margin_x == 20
    assert ov.margin_y == 15

    ov.reposition(Bounds(x=100.0, y=50.0, width=800.0, height=600.0))
    geom = ov.widget().geometry()
    assert geom.x() == 120  # 100 + 20
    assert geom.y() == 65  # 50 + 15
    assert geom.width() == 800 - 40  # 800 - 2*20


def test_zero_margins(qtbot: QtBot) -> None:
    ov = TopOverlay(margin_x=0, margin_y=0)
    qtbot.addWidget(ov.widget())

    ov.reposition(Bounds(x=10.0, y=20.0, width=100.0, height=100.0))
    geom = ov.widget().geometry()
    assert geom.x() == 10
    assert geom.y() == 20
    assert geom.width() == 100


# ----- Validation ---------------------------------------------------


def test_non_positive_height_raises() -> None:
    with pytest.raises(TopOverlayError, match="height"):
        TopOverlay(height=0)
    with pytest.raises(TopOverlayError, match="height"):
        TopOverlay(height=-1)


def test_negative_margin_x_raises() -> None:
    with pytest.raises(TopOverlayError, match="margin_x"):
        TopOverlay(margin_x=-1)


def test_negative_margin_y_raises() -> None:
    with pytest.raises(TopOverlayError, match="margin_y"):
        TopOverlay(margin_y=-1)


# ----- Content layout -----------------------------------------------


def test_content_layout_returns_qlayout(overlay: TopOverlay) -> None:
    layout = overlay.content_layout()
    assert isinstance(layout, QLayout)


def test_content_layout_is_stable(overlay: TopOverlay) -> None:
    assert overlay.content_layout() is overlay.content_layout()


def test_content_layout_has_no_internal_margin(overlay: TopOverlay) -> None:
    margins = overlay.content_layout().contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (
        0,
        0,
        0,
        0,
    )


# ----- set_left_content (ADR-0006) ----------------------------------


def test_set_left_content_adds_widget(qtbot: QtBot) -> None:
    overlay = TopOverlay()
    qtbot.addWidget(overlay.widget())

    button = QPushButton("Home")
    overlay.set_left_content(button)

    assert overlay.left_segment().isAncestorOf(button)


def test_set_left_content_replaces_previous_widget(qtbot: QtBot) -> None:
    overlay = TopOverlay()
    qtbot.addWidget(overlay.widget())

    first = QPushButton("First")
    second = QPushButton("Second")
    overlay.set_left_content(first)
    overlay.set_left_content(second)

    assert not overlay.left_segment().isAncestorOf(first)
    assert overlay.left_segment().isAncestorOf(second)


def test_set_left_content_with_none_clears(qtbot: QtBot) -> None:
    overlay = TopOverlay()
    qtbot.addWidget(overlay.widget())

    button = QPushButton("Home")
    overlay.set_left_content(button)
    overlay.set_left_content(None)

    assert not overlay.left_segment().isAncestorOf(button)


def test_set_left_content_does_not_affect_center_or_right(
    qtbot: QtBot,
) -> None:
    overlay = TopOverlay()
    qtbot.addWidget(overlay.widget())

    button = QPushButton("Home")
    overlay.set_left_content(button)

    assert overlay.left_segment().isAncestorOf(button)
    assert not overlay.center_segment().isAncestorOf(button)
    assert not overlay.right_segment().isAncestorOf(button)


# ----- Content injection (Phase 2, §10.10) ---------------------------


def _content_label(text: str) -> QLabel:
    """Build a QLabel with a stable objectName for assertions."""
    label = QLabel(text)
    label.setObjectName(f"test.content.{text}")
    return label


def _child_labels_of(layout) -> list[QLabel]:
    """Return the QLabel children currently hosted by a layout."""
    labels: list[QLabel] = []
    for i in range(layout.count()):
        item = layout.itemAt(i)
        widget = item.widget() if item is not None else None
        if isinstance(widget, QLabel):
            labels.append(widget)
    return labels


def test_set_center_content_injects_widget(qapp) -> None:
    overlay = TopOverlay()
    content = _content_label("modules")

    overlay.set_center_content(content)

    assert overlay.center_segment().layout().indexOf(content) != -1
    assert _child_labels_of(overlay.center_segment().layout()) == [content]


def test_set_center_content_replaces_previous(qapp) -> None:
    overlay = TopOverlay()
    first = _content_label("first")
    second = _content_label("second")

    overlay.set_center_content(first)
    overlay.set_center_content(second)

    labels = _child_labels_of(overlay.center_segment().layout())
    assert labels == [second]
    assert first not in labels


def test_set_center_content_with_none_clears(qapp) -> None:
    overlay = TopOverlay()
    content = _content_label("modules")

    overlay.set_center_content(content)
    overlay.set_center_content(None)

    assert _child_labels_of(overlay.center_segment().layout()) == []


def test_set_right_content_injects_widget(qapp) -> None:
    overlay = TopOverlay()
    content = _content_label("extras")

    overlay.set_right_content(content)

    assert overlay.right_segment().layout().indexOf(content) != -1
    assert _child_labels_of(overlay.right_segment().layout()) == [content]


def test_set_right_content_replaces_previous(qapp) -> None:
    overlay = TopOverlay()
    first = _content_label("first")
    second = _content_label("second")

    overlay.set_right_content(first)
    overlay.set_right_content(second)

    labels = _child_labels_of(overlay.right_segment().layout())
    assert labels == [second]
    assert first not in labels


def test_set_right_content_with_none_clears(qapp) -> None:
    overlay = TopOverlay()
    content = _content_label("extras")

    overlay.set_right_content(content)
    overlay.set_right_content(None)

    assert _child_labels_of(overlay.right_segment().layout()) == []


def test_three_segments_are_independent(qapp) -> None:
    """Left, Center, Right must not interfere with each other."""
    overlay = TopOverlay()
    left = _content_label("left")
    center = _content_label("center")
    right = _content_label("right")

    overlay.set_left_content(left)
    overlay.set_center_content(center)
    overlay.set_right_content(right)

    assert _child_labels_of(overlay.left_segment().layout()) == [left]
    assert _child_labels_of(overlay.center_segment().layout()) == [center]
    assert _child_labels_of(overlay.right_segment().layout()) == [right]


def test_center_and_right_are_symmetric_to_left(qapp) -> None:
    """Contract: all three injection methods behave identically.

    A single parametrized test would be less clear here; the explicit
    assertions make the symmetry visible to a reader of the test file.
    """
    overlay = TopOverlay()

    for setter, segment_getter in (
        (overlay.set_left_content, overlay.left_segment),
        (overlay.set_center_content, overlay.center_segment),
        (overlay.set_right_content, overlay.right_segment),
    ):
        widget = _content_label(f"content.{id(setter)}")
        setter(widget)
        assert segment_getter().layout().indexOf(widget) != -1
        setter(None)
        assert _child_labels_of(segment_getter().layout()) == []
