#!/usr/bin/env python
"""Visual debugging script for Object List tag filter and column chips.

Usage:
    uv run python scripts/visual_object_list_tags.py

Inspects tag filter rendering (dark/light) and column chip painting in isolation.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure src is on path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QStyleOptionViewItem,
)

from cranioz.ui.theme.compiler import ThemeCompiler
from cranioz.ui.theme.tokens import DARK_TOKENS, LIGHT_TOKENS


def build_tag_palette(tokens) -> list[QColor]:
    """Derive pastel tag colors from existing tokens (no new tokens)."""
    c = tokens.colors
    # Derive from feedback + surface tokens, ensuring contrast
    base_colors = [
        QColor(c.feedback_success),      # green
        QColor(c.feedback_warning),      # yellow/amber
        QColor(c.feedback_information),  # blue
    ]
    pastels = []
    for bc in base_colors:
        # Blend with background_panel for pastel effect
        bg = QColor(c.background_panel)
        r = int(bc.red() * 0.3 + bg.red() * 0.7)
        g = int(bc.green() * 0.3 + bg.green() * 0.7)
        b = int(bc.blue() * 0.3 + bg.blue() * 0.7)
        pastels.append(QColor(r, g, b))
    return pastels


def paint_tag_chip(painter: QPainter, rect, text: str, color: QColor, text_color: QColor, selected: bool = False):
    """Paint a tag chip matching delegate style."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    chip_height = min(20, rect.height() - 4)
    x = rect.left() + 4
    font_metrics = QFontMetrics(painter.font())
    text_width = font_metrics.horizontalAdvance(text)
    chip_width = min(rect.width() - 8, text_width + 16)
    chip = QRectF(x, rect.center().y() - chip_height / 2, chip_width, chip_height)

    if selected:
        painter.setPen(color.darker(130))
        painter.setBrush(color.lighter(110))
    else:
        painter.setPen(color.darker(120))
        painter.setBrush(color)

    painter.drawRoundedRect(chip, 4, 4)
    painter.setPen(text_color)
    painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, text)
    painter.restore()


class TagFilterWidget(QWidget):
    """Visible tag filter matching the reference design."""
    
    def __init__(self, tags: list[str], theme_tokens, parent=None):
        super().__init__(parent)
        self._tags = ["Todos"] + tags
        self._theme_tokens = theme_tokens
        self._palette = build_tag_palette(theme_tokens)
        self._active = set()
        self._filter_text = ""
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        
        # Scrollable tag rows
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setFixedHeight(120)
        
        self._tag_container = QWidget()
        self._tag_layout = QVBoxLayout(self._tag_container)
        self._tag_layout.setContentsMargins(0, 0, 0, 0)
        self._tag_layout.setSpacing(2)
        scroll.setWidget(self._tag_container)
        layout.addWidget(scroll)
        
        # Filter tags field
        self._filter_edit = QLineEdit()
        self._filter_edit.setPlaceholderText("Filtrar etiquetas")
        self._filter_edit.textChanged.connect(self._on_filter_changed)
        layout.addWidget(self._filter_edit)
        
        self._rebuild_tags()
    
    def _on_filter_changed(self, text: str):
        self._filter_text = text.strip().lower()
        self._rebuild_tags()
    
    def _rebuild_tags(self):
        # Clear existing
        for i in reversed(range(self._tag_layout.count())):
            item = self._tag_layout.takeAt(i)
            if item.widget():
                item.widget().deleteLater()
        
        filtered_tags = [t for t in self._tags if not self._filter_text or self._filter_text in t.lower()]
        # Always show "Todos" at top
        if "Todos" in filtered_tags:
            filtered_tags.remove("Todos")
            filtered_tags = ["Todos"] + filtered_tags
        
        for idx, tag in enumerate(filtered_tags):
            btn = QToolButton()
            btn.setCheckable(True)
            btn.setChecked(tag in self._active)
            btn.setText(tag)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(28)
            
            color = self._palette[(idx - 1) % len(self._palette)] if tag != "Todos" else self._palette[0]
            text_color = QColor(self._theme_tokens.colors.text_primary)
            
            # Style via palette (not hardcoded QSS)
            is_dark = self._theme_tokens.name.value == "dark"
            bg = color.name()
            border = color.darker(120).name()
            sel_bg = color.lighter(110).name() if is_dark else color.darker(110).name()
            sel_border = color.name()
            
            if tag == "Todos":
                base_style = f"""
                    QToolButton {{
                        background-color: {bg};
                        color: {text_color.name()};
                        border: 1px solid {border};
                        border-radius: 4px;
                        padding: 2px 8px;
                        text-align: center;
                    }}
                    QToolButton:checked {{
                        background-color: {sel_bg};
                        border: 2px solid {sel_border};
                        font-weight: bold;
                    }}
                    QToolButton:hover {{
                        background-color: {color.lighter(105).name()};
                    }}
                """
            else:
                base_style = f"""
                    QToolButton {{
                        background-color: {bg};
                        color: {text_color.name()};
                        border: 1px solid {border};
                        border-radius: 4px;
                        padding: 2px 8px;
                        text-align: center;
                    }}
                    QToolButton:checked {{
                        background-color: {sel_bg};
                        border: 2px solid {sel_border};
                    }}
                    QToolButton:hover {{
                        background-color: {color.lighter(105).name()};
                    }}
                """
            btn.setStyleSheet(base_style)
            btn.clicked.connect(lambda checked, t=tag: self._toggle_tag(t, checked))
            self._tag_layout.addWidget(btn)
        
        self._tag_layout.addStretch(1)
    
    def _toggle_tag(self, tag: str, checked: bool):
        if tag == "Todos":
            if checked:
                self._active.clear()
                # Uncheck all others
                for i in range(self._tag_layout.count()):
                    w = self._tag_layout.itemAt(i).widget()
                    if isinstance(w, QToolButton) and w.text() != "Todos":
                        w.setChecked(False)
            else:
                # "Todos" unchecked -> keep as is (will be rechecked if nothing else)
                pass
        else:
            if checked:
                self._active.add(tag)
                # Uncheck "Todos" if it was checked
                for i in range(self._tag_layout.count()):
                    w = self._tag_layout.itemAt(i).widget()
                    if isinstance(w, QToolButton) and w.text() == "Todos":
                        w.setChecked(False)
            else:
                self._active.discard(tag)
                if not self._active:
                    # Re-check "Todos"
                    for i in range(self._tag_layout.count()):
                        w = self._tag_layout.itemAt(i).widget()
                        if isinstance(w, QToolButton) and w.text() == "Todos":
                            w.setChecked(True)
        print(f"Active tags: {self._active}")
    
    def active_tags(self) -> set[str]:
        return self._active.copy()


class TagColumnDemo(QWidget):
    """Demo of Tags column chip painting (from delegate)."""
    
    def __init__(self, theme_tokens, parent=None):
        super().__init__(parent)
        self._theme_tokens = theme_tokens
        self._palette = build_tag_palette(theme_tokens)
        self.setMinimumHeight(200)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(16)
        
        # Sample data
        samples = [
            ("Single tag", ("Dentes",)),
            ("Two tags", ("Ossos", "Mandíbula")),
            ("Three tags", ("Implantes", "Dentes", "Superfície")),
            ("Empty", ()),
        ]
        
        for label, tags in samples:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            
            lbl = QLabel(label)
            lbl.setFixedWidth(100)
            lbl.setStyleSheet(f"color: {self._theme_tokens.colors.text_secondary};")
            row_layout.addWidget(lbl)
            
            # Paint area
            paint_widget = TagPaintWidget(tags, self._palette, self._theme_tokens)
            paint_widget.setFixedHeight(28)
            row_layout.addWidget(paint_widget, 1)
            
            layout.addWidget(row)
        
        layout.addStretch(1)


class TagPaintWidget(QWidget):
    """Widget that paints tags like the delegate."""
    
    def __init__(self, tags: tuple[str, ...], palette: list[QColor], theme_tokens, parent=None):
        super().__init__(parent)
        self._tags = tags
        self._palette = palette
        self._theme_tokens = theme_tokens
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        
        font = QFont()
        font.setPointSize(11)
        painter.setFont(font)
        
        x = 4
        right = self.width() - 4
        
        if not self._tags:
            text_color = QColor(self._theme_tokens.colors.text_secondary)
            painter.setPen(text_color)
            painter.drawText(
                self.rect().adjusted(4, 0, -4, 0),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                "—"
            )
            return
        
        for idx, tag in enumerate(self._tags):
            remaining = right - x
            if remaining < 16:
                break
            font_metrics = QFontMetrics(painter.font())
            text = font_metrics.elidedText(tag, Qt.TextElideMode.ElideRight, remaining - 10)
            chip_width = min(remaining, font_metrics.horizontalAdvance(text) + 14)
            chip_height = min(20, self.height() - 6)
            
            chip_rect = QRectF(
                x,
                self.rect().center().y() - chip_height / 2,
                chip_width,
                chip_height,
            )
            
            color = self._palette[idx % len(self._palette)]
            is_dark = self._theme_tokens.name.value == "dark"
            
            if is_dark:
                painter.setPen(color.darker(130))
                painter.setBrush(color)
            else:
                painter.setPen(color.darker(110))
                painter.setBrush(color.lighter(110))
            
            painter.drawRoundedRect(chip_rect, 4, 4)
            
            text_color = QColor(self._theme_tokens.colors.text_primary)
            painter.setPen(text_color)
            painter.drawText(chip_rect, Qt.AlignmentFlag.AlignCenter, text)
            
            x += chip_width + 4


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    
    # Compile both themes
    dark_compiled = ThemeCompiler().compile(DARK_TOKENS)
    light_compiled = ThemeCompiler().compile(LIGHT_TOKENS)
    
    # Apply dark theme for the demo
    app.setStyleSheet(dark_compiled.qss)
    
    # Sample tags
    sample_tags = ["Dentes", "Ossos", "Implantes", "Mandíbula", "Maxila", "Superfície", "Radiografias", "Fotografias"]
    
    window = QWidget()
    window.setWindowTitle("Object List Tags - Visual Debug (Dark Theme)")
    window.resize(500, 700)
    
    main_layout = QVBoxLayout(window)
    main_layout.setContentsMargins(8, 8, 8, 8)
    main_layout.setSpacing(16)
    
    # Tag Filter
    filter_group = QLabel("Filtro de Etiquetas (referência)")
    filter_group.setStyleSheet("font-weight: bold; font-size: 13pt;")
    main_layout.addWidget(filter_group)
    
    tag_filter = TagFilterWidget(sample_tags, DARK_TOKENS)
    tag_filter.setFixedHeight(180)
    main_layout.addWidget(tag_filter)
    
    # Object filter (existing)
    obj_filter = QLineEdit()
    obj_filter.setPlaceholderText("Filtrar objetos")
    obj_filter.setFixedHeight(32)
    main_layout.addWidget(QLabel("Filtrar objetos (existente)"))
    main_layout.addWidget(obj_filter)
    
    # Tags column demo
    col_demo = TagColumnDemo(DARK_TOKENS)
    main_layout.addWidget(QLabel("Coluna Tags (chips no delegate)"))
    main_layout.addWidget(col_demo)
    
    # Theme toggle
    toggle_layout = QHBoxLayout()
    for name, tokens, compiled in [
        ("Dark", DARK_TOKENS, dark_compiled),
        ("Light", LIGHT_TOKENS, light_compiled),
    ]:
        btn = QToolButton()
        btn.setText(name)
        btn.setCheckable(True)
        btn.setFixedHeight(36)
        def make_handler(t, c):
            return lambda checked: (app.setStyleSheet(c.qss), print(f"Switched to {t.name.value}"))
        btn.clicked.connect(make_handler(tokens, compiled))
        toggle_layout.addWidget(btn)
    toggle_layout.addStretch(1)
    main_layout.addLayout(toggle_layout)
    
    # Default to dark
    toggle_layout.itemAt(0).widget().setChecked(True)
    
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())