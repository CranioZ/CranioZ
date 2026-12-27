"""Visual catalog for all CranioZ UI widgets grouped by category.

Run with::

    uv run python scripts/debug/ui/widgets/debug_catalog.py

This is a manual inspection tool, not an automated test. It scans the widgets
under ``src/cranioz/ui/widgets/`` organized by category and renders live
interactive previews (or clear placeholder notices for empty module files)
alongside a category sidebar, theme switcher, and signal log.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.icons.unicode import UnicodeIconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode, ThemeName
from cranioz.ui.widgets.advanced import (
    EmptyAreaDoubleClickFilter,
    ProgressBar,
    SearchField,
    TaskProgressSurface,
)
from cranioz.ui.widgets.buttons import IconButton, PrimaryButton
from cranioz.ui.widgets.files import FileNavigator
from cranioz.ui.widgets.forms import (
    DateField,
    FilePicker,
    FilePickerMode,
    FormCombo,
    FormField,
    FormRow,
    SignaturePreview,
)
from cranioz.ui.widgets.lists import DragHandle
from cranioz.ui.widgets.navigation import (
    EyeToggleButton,
    IconSidebar,
    SegmentedControl,
    SegmentItem,
    VisibilityToggle,
)
from cranioz.ui.widgets.sections import CollapsibleSection, DragList
from cranioz.ui.widgets.sliders import ColorControl, ColorModel, LabeledSlider, SliceControl


@dataclass(frozen=True)
class WidgetEntry:
    """Metadata describing a widget entry in a catalog category."""

    name: str
    module: str
    description: str
    implemented: bool = True


def _make_signature_pixmap() -> QPixmap:
    """Create a simple sample signature pixmap for preview purposes."""
    pixmap = QPixmap(320, 100)
    pixmap.fill(Qt.GlobalColor.white)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(QColor(30, 50, 110))
    painter.drawLine(24, 68, 92, 34)
    painter.drawLine(92, 34, 128, 72)
    painter.drawLine(128, 72, 198, 28)
    painter.drawLine(198, 28, 276, 62)
    painter.end()
    return pixmap


def _make_card(
    entry: WidgetEntry,
    body_widget: QWidget | None = None,
) -> QFrame:
    """Build a framed catalog card displaying metadata and a widget preview."""
    card = QFrame()
    card.setFrameShape(QFrame.Shape.StyledPanel)
    card.setObjectName("CatalogWidgetCard")

    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)

    header = QHBoxLayout()
    title = QLabel(entry.name)
    title.setProperty("role", "subtitle")
    header.addWidget(title)

    status_badge = QLabel("Implemented" if entry.implemented else "Placeholder (empty file)")
    status_badge.setProperty("role", "caption")
    status_badge.setStyleSheet(
        "padding: 2px 8px; border-radius: 8px; border: 1px solid palette(mid);"
    )
    header.addStretch(1)
    header.addWidget(status_badge)
    layout.addLayout(header)

    module_label = QLabel(entry.module)
    module_label.setProperty("role", "caption")
    module_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(module_label)

    desc_label = QLabel(entry.description)
    desc_label.setWordWrap(True)
    layout.addWidget(desc_label)

    if body_widget is not None:
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        layout.addWidget(body_widget)

    return card


def _wrap_scroll(content: QWidget) -> QScrollArea:
    """Wrap a category page widget in a smooth vertical scroll area."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidget(content)
    return scroll


class WidgetCatalogWindow(QWidget):
    """Main window presenting all CranioZ widgets grouped by category."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — Widget Catalog")
        self.resize(1200, 820)

        configuration = ConfigurationManager(
            store_provider=InMemoryConfigurationStoreProvider(),
            event_publisher=EventBus(),
        )
        for definition in builtin_setting_definitions():
            configuration.register_definition(definition)
        self._theme_service = ThemeService(
            configuration_manager=configuration,
            configuration_context=ConfigurationContext(application_id="cranioz"),
            default_mode=ThemeMode.DARK,
        )
        self._icon_provider = UnicodeIconProvider(theme_service=self._theme_service)
        self._double_click_filter: EmptyAreaDoubleClickFilter | None = None
        self._double_click_count = 0
        self._icon_buttons: list[IconButton] = []
        self._primary_buttons: list[PrimaryButton] = []

        self._signal_label = QLabel("Last event: —")
        self._signal_label.setProperty("role", "caption")

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Filter categories…")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.textChanged.connect(self._filter_categories)

        self._category_list = QListWidget()
        self._category_list.setFixedWidth(220)
        self._category_list.currentRowChanged.connect(self._on_category_selected)

        self._stack = QStackedWidget()

        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Dark", ThemeName.DARK)
        self._theme_combo.addItem("Light", ThemeName.LIGHT)
        self._theme_combo.currentIndexChanged.connect(self._on_theme_changed)

        self._categories: list[tuple[str, int, Callable[[], QWidget]]] = [
            ("advanced", 4, self._build_advanced_page),
            ("buttons", 2, self._build_buttons_page),
            ("files", 1, self._build_files_page),
            ("forms", 6, self._build_forms_page),
            ("headers", 1, self._build_headers_page),
            ("lists", 1, self._build_lists_page),
            ("navigation", 4, self._build_navigation_page),
            ("sections", 2, self._build_sections_page),
            ("sliders", 3, self._build_sliders_page),
        ]

        self._build_ui()
        self._apply_theme()

    # ---- layout --------------------------------------------------

    def _build_ui(self) -> None:
        header = QHBoxLayout()
        title = QLabel("CranioZ Widget Catalog")
        title.setProperty("role", "title")
        total_widgets = sum(count for _, count, _ in self._categories)
        subtitle = QLabel(f"{len(self._categories)} categories · {total_widgets} widget modules")
        subtitle.setProperty("role", "caption")

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_col.addWidget(title)
        title_col.addWidget(subtitle)

        header.addLayout(title_col)
        header.addStretch(1)
        header.addWidget(QLabel("Theme:"))
        header.addWidget(self._theme_combo)

        sidebar = QVBoxLayout()
        sidebar.setSpacing(8)
        sidebar.addWidget(self._search_input)
        sidebar.addWidget(self._category_list, 1)

        for name, count, builder in self._categories:
            item = QListWidgetItem(f"{name.title()} ({count})")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self._category_list.addItem(item)
            self._stack.addWidget(_wrap_scroll(builder()))

        body = QHBoxLayout()
        body.setSpacing(12)
        body.addLayout(sidebar)
        body.addWidget(self._stack, 1)

        footer = QHBoxLayout()
        footer.addWidget(self._signal_label, 1)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)
        root.addLayout(header)
        root.addLayout(body, 1)
        root.addLayout(footer)

        if self._category_list.count() > 0:
            self._category_list.setCurrentRow(0)

    def _page_shell(self, title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 16)
        layout.setSpacing(12)

        heading = QLabel(title)
        heading.setProperty("role", "title")
        layout.addWidget(heading)

        desc = QLabel(subtitle)
        desc.setProperty("role", "caption")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        return page, layout

    # ---- category pages ------------------------------------------

    def _build_advanced_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Advanced",
            "Composite widgets and reusable interaction filters under cranioz.ui.widgets.advanced.",
        )

        # ProgressBar
        pb_box = QWidget()
        pb_layout = QVBoxLayout(pb_box)
        pb_layout.setContentsMargins(0, 0, 0, 0)
        progress_bar = ProgressBar()
        progress_bar.setValue(45)
        indeterminate_check = QCheckBox("Indeterminate mode")
        indeterminate_check.toggled.connect(
            lambda checked: (
                progress_bar.set_indeterminate(checked),
                self._log(f"ProgressBar.indeterminate = {checked}"),
            )
        )
        pb_controls = QHBoxLayout()
        pb_controls.addWidget(indeterminate_check)
        for val in (0, 25, 50, 75, 100):
            btn = QPushButton(f"{val}%")
            btn.clicked.connect(
                lambda _c=False, v=val: (
                    indeterminate_check.setChecked(False),
                    progress_bar.setValue(v),
                    self._log(f"ProgressBar.value = {v}"),
                )
            )
            pb_controls.addWidget(btn)
        pb_controls.addStretch(1)
        pb_layout.addWidget(progress_bar)
        pb_layout.addLayout(pb_controls)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "ProgressBar",
                    "cranioz.ui.widgets.advanced.progress_bar",
                    "QProgressBar wrapper with explicit determinate and indeterminate modes.",
                ),
                pb_box,
            )
        )

        # SearchField
        search = SearchField(self._icon_provider, placeholder="Search patients or studies…")
        search.search_requested.connect(
            lambda text: self._log(f"SearchField.search_requested({text!r})")
        )
        search.text_changed.connect(lambda text: self._log(f"SearchField.text_changed({text!r})"))
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "SearchField",
                    "cranioz.ui.widgets.advanced.search_field",
                    "Search input with leading search icon button and trailing clear button.",
                ),
                search,
            )
        )

        # TaskProgressSurface (embedded preview)
        task_box = QWidget()
        task_layout = QVBoxLayout(task_box)
        task_layout.setContentsMargins(0, 0, 0, 0)
        surface = TaskProgressSurface()
        surface.setWindowFlags(Qt.WindowType.Widget)
        surface.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        surface.setMaximumWidth(460)
        surface.on_progress(62.0)

        state_row = QHBoxLayout()
        for label, action in (
            ("Reset (Idle)", surface.reset),
            ("Running 62%", lambda: (surface.reset(), surface.on_progress(62.0))),
            ("Indeterminate", lambda: (surface.reset(), surface.on_progress(-1.0))),
            ("Failed", lambda: (surface.reset(), surface.on_error(RuntimeError("Sample error")))),
            ("Cancelled", lambda: (surface.reset(), surface.on_progress(10.0), surface.on_cancel())),
        ):
            btn = QPushButton(label)
            btn.clicked.connect(
                lambda _c=False, fn=action, lbl=label: (
                    fn(),
                    self._log(f"TaskProgressSurface -> {lbl}"),
                )
            )
            state_row.addWidget(btn)
        state_row.addStretch(1)
        task_layout.addWidget(surface)
        task_layout.addLayout(state_row)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "TaskProgressSurface",
                    "cranioz.ui.widgets.advanced.task_progress_surface",
                    "Non-modal progress surface reflecting TaskHandle lifecycle states.",
                ),
                task_box,
            )
        )

        # EmptyAreaDoubleClickFilter
        empty_area = QFrame()
        empty_area.setFrameShape(QFrame.Shape.StyledPanel)
        empty_area.setMinimumHeight(64)
        empty_label = QLabel("Double-click anywhere in this empty area (count: 0)", empty_area)
        empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout = QVBoxLayout(empty_area)
        empty_layout.addWidget(empty_label)

        def on_empty_dbl_click() -> None:
            self._double_click_count += 1
            empty_label.setText(
                f"Double-click anywhere in this empty area (count: {self._double_click_count})"
            )
            self._log(f"EmptyAreaDoubleClickFilter fired (#{self._double_click_count})")

        self._double_click_filter = EmptyAreaDoubleClickFilter(
            callback=on_empty_dbl_click,
            parent=self,
        )
        self._double_click_filter.watch(empty_area)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "EmptyAreaDoubleClickFilter",
                    "cranioz.ui.widgets.advanced.empty_area_double_click_filter",
                    "Event filter invoking a callback on left double-click over empty widget space.",
                ),
                empty_area,
            )
        )

        layout.addStretch(1)
        return page

    def _build_buttons_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Buttons",
            "Action button widgets under cranioz.ui.widgets.buttons.",
        )

        # IconButton
        icon_box = QWidget()
        icon_layout = QVBoxLayout(icon_box)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_row = QHBoxLayout()
        icon_row.setSpacing(12)

        btn_home = IconButton("home", self._icon_provider, tooltip="Home")
        btn_home.clicked.connect(lambda: self._log("IconButton(home).clicked"))

        btn_checkable = IconButton(
            "settings",
            self._icon_provider,
            tooltip="Settings",
            checkable=True,
        )
        btn_checkable.toggled.connect(
            lambda checked: self._log(f"IconButton(settings).toggled({checked})")
        )

        btn_checked = IconButton(
            "eye-open",
            self._icon_provider,
            tooltip="Visible",
            checkable=True,
            checked=True,
        )
        btn_checked.toggled.connect(
            lambda checked: self._log(f"IconButton(eye-open).toggled({checked})")
        )

        btn_disabled = IconButton(
            "clear",
            self._icon_provider,
            tooltip="Clear (disabled)",
            enabled=False,
        )
        btn_disabled.clicked.connect(lambda: self._log("IconButton(clear).clicked"))

        btn_large = IconButton(
            "search",
            self._icon_provider,
            tooltip="Search (size 36)",
            size=36,
        )
        btn_large.clicked.connect(lambda: self._log("IconButton(search, 36).clicked"))

        btn_fallback = IconButton("edit", tooltip="Fallback without provider")
        btn_fallback.clicked.connect(lambda: self._log("IconButton(fallback).clicked"))

        self._icon_buttons.extend(
            [btn_home, btn_checkable, btn_checked, btn_disabled, btn_large]
        )

        for label, button in (
            ("Default", btn_home),
            ("Checkable", btn_checkable),
            ("Checked", btn_checked),
            ("Disabled", btn_disabled),
            ("Size 36", btn_large),
            ("No provider", btn_fallback),
        ):
            col = QVBoxLayout()
            col.setSpacing(4)
            caption = QLabel(label)
            caption.setProperty("role", "caption")
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)
            col.addWidget(caption)
            icon_row.addLayout(col)
        icon_row.addStretch(1)

        toggle_icon = QCheckBox("Enable Disabled IconButton")
        toggle_icon.toggled.connect(btn_disabled.setEnabled)
        icon_layout.addLayout(icon_row)
        icon_layout.addWidget(toggle_icon, alignment=Qt.AlignmentFlag.AlignLeft)

        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "IconButton",
                    "cranioz.ui.widgets.buttons.icon_button",
                    "Square transparent QToolButton with checkable state, configurable size, "
                    "and IconProvider resolution with text fallback.",
                ),
                icon_box,
            )
        )

        # PrimaryButton
        primary_box = QWidget()
        primary_layout = QVBoxLayout(primary_box)
        primary_layout.setContentsMargins(0, 0, 0, 0)
        primary_row = QHBoxLayout()
        primary_row.setSpacing(12)

        btn_continue = PrimaryButton("Continue")
        btn_continue.clicked.connect(lambda: self._log("PrimaryButton(Continue).clicked"))

        btn_search = PrimaryButton(
            "Search",
            icon_name="search",
            icon_provider=self._icon_provider,
            tooltip="Run search",
        )
        btn_search.clicked.connect(lambda: self._log("PrimaryButton(Search).clicked"))

        btn_primary_disabled = PrimaryButton(
            "Disabled",
            icon_name="settings",
            icon_provider=self._icon_provider,
            enabled=False,
        )
        btn_primary_disabled.clicked.connect(lambda: self._log("PrimaryButton(Disabled).clicked"))

        self._primary_buttons.extend([btn_continue, btn_search, btn_primary_disabled])

        for button in self._primary_buttons:
            primary_row.addWidget(button)
        primary_row.addStretch(1)

        toggle_primary = QCheckBox("Enable Disabled PrimaryButton")
        toggle_primary.toggled.connect(btn_primary_disabled.setEnabled)
        primary_layout.addLayout(primary_row)
        primary_layout.addWidget(toggle_primary, alignment=Qt.AlignmentFlag.AlignLeft)

        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "PrimaryButton",
                    "cranioz.ui.widgets.buttons.primary_button",
                    "Primary call-to-action QPushButton styled via global theme tokens, "
                    "with optional logical icon.",
                ),
                primary_box,
            )
        )
        layout.addStretch(1)
        return page

    def _build_files_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Files",
            "Reusable file-system browsing widgets under cranioz.ui.widgets.files.",
        )
        navigator = FileNavigator()
        navigator.setMinimumHeight(420)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "FileNavigator",
                    "cranioz.ui.widgets.files.file_navigator",
                    "Presentation-only file-system navigator with sidebar, toolbar, and filtering.",
                ),
                navigator,
            )
        )
        layout.addStretch(1)
        return page

    def _build_forms_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Forms",
            "System form input and preview widgets under cranioz.ui.widgets.forms.",
        )

        date_field = DateField(label="Appointment date", date=QDate.currentDate())
        date_field.date_changed.connect(
            lambda d: self._log(f"DateField.date_changed({d.toString('dd/MM/yyyy')})")
        )
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "DateField",
                    "cranioz.ui.widgets.forms.date_field",
                    "Labeled QDateEdit wrapper with calendar popup and configurable display format.",
                ),
                date_field,
            )
        )

        pickers = QWidget()
        pickers_layout = QVBoxLayout(pickers)
        pickers_layout.setContentsMargins(0, 0, 0, 0)
        for label, mode in (
            ("Open file", FilePickerMode.OPEN_FILE),
            ("Open directory", FilePickerMode.OPEN_DIRECTORY),
            ("Save file", FilePickerMode.SAVE_FILE),
        ):
            picker = FilePicker(label=label, mode=mode)
            picker.path_changed.connect(
                lambda path, lbl=label: self._log(f"FilePicker[{lbl}].path_changed({path!r})")
            )
            pickers_layout.addWidget(picker)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "FilePicker",
                    "cranioz.ui.widgets.forms.file_picker",
                    "Label, read-only path field, and browse button supporting file/dir/save modes.",
                ),
                pickers,
            )
        )

        combo = FormCombo(label="Role")
        combo.add_items([("Surgeon", "surgeon"), ("Assistant", "assistant"), ("Admin", "admin")])
        combo.current_changed.connect(lambda val: self._log(f"FormCombo.current_changed({val!r})"))
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "FormCombo",
                    "cranioz.ui.widgets.forms.form_combo",
                    "Labeled QComboBox composite emitting itemData on selection change.",
                ),
                combo,
            )
        )

        fields = QWidget()
        fields_layout = QVBoxLayout(fields)
        fields_layout.setContentsMargins(0, 0, 0, 0)
        name_field = FormField(label="Full name")
        name_field.placeholder = "e.g. Alice Silva"
        name_field.text_changed.connect(lambda t: self._log(f"FormField.text_changed({t!r})"))
        readonly_field = FormField(label="Read-only identifier")
        readonly_field.text = "CRZ-2026-0001"
        readonly_field.read_only = True
        fields_layout.addWidget(name_field)
        fields_layout.addWidget(readonly_field)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "FormField",
                    "cranioz.ui.widgets.forms.form_field",
                    "Labeled QLineEdit composite with placeholder, read_only, and editing signals.",
                ),
                fields,
            )
        )

        city = FormField(label="City")
        city.placeholder = "e.g. São Paulo"
        state = FormField(label="State")
        state.placeholder = "e.g. SP"
        form_row = FormRow()
        form_row.add_field(city, stretch=2)
        form_row.add_field(state, stretch=1)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "FormRow",
                    "cranioz.ui.widgets.forms.form_row",
                    "Horizontal multi-column container for arranging form widgets with stretch.",
                ),
                form_row,
            )
        )

        sig_box = QWidget()
        sig_layout = QVBoxLayout(sig_box)
        sig_layout.setContentsMargins(0, 0, 0, 0)
        sig_row = QHBoxLayout()
        sig_empty = SignaturePreview()
        sig_filled = SignaturePreview()
        sig_filled.set_signature(_make_signature_pixmap())
        sig_row.addWidget(sig_empty)
        sig_row.addWidget(sig_filled)
        toggle_btn = QPushButton("Toggle empty / filled states")

        def toggle_signatures() -> None:
            if sig_empty.has_signature:
                sig_empty.clear()
                sig_filled.set_signature(_make_signature_pixmap())
            else:
                sig_empty.set_signature(_make_signature_pixmap())
                sig_filled.clear()
            self._log("SignaturePreview states toggled")

        toggle_btn.clicked.connect(toggle_signatures)
        sig_layout.addLayout(sig_row)
        sig_layout.addWidget(toggle_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "SignaturePreview",
                    "cranioz.ui.widgets.forms.signature_preview",
                    "Displays an aspect-preserving signature pixmap or a dashed empty state.",
                ),
                sig_box,
            )
        )

        layout.addStretch(1)
        return page

    def _build_headers_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Headers",
            "Section header modules under cranioz.ui.widgets.headers.",
        )
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "SectionHeader",
                    "cranioz.ui.widgets.headers.section_header",
                    "Module file exists in the repository but is currently empty.",
                    implemented=False,
                )
            )
        )
        layout.addStretch(1)
        return page

    def _build_lists_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Lists",
            "List helper widgets under cranioz.ui.widgets.lists.",
        )
        handle_row = QWidget()
        row_layout = QHBoxLayout(handle_row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        with_icon = DragHandle(icon_provider=self._icon_provider)
        with_icon.drag_started.connect(lambda: self._log("DragHandle (icon).drag_started"))
        plain = DragHandle()
        plain.drag_started.connect(lambda: self._log("DragHandle (fallback).drag_started"))
        row_layout.addWidget(with_icon)
        row_layout.addWidget(QLabel("With IconProvider"))
        row_layout.addSpacing(24)
        row_layout.addWidget(plain)
        row_layout.addWidget(QLabel("Without IconProvider (text fallback)"))
        row_layout.addStretch(1)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "DragHandle",
                    "cranioz.ui.widgets.lists.drag_handle",
                    "Static drag affordance tool button used in reorderable lists and sections.",
                ),
                handle_row,
            )
        )
        layout.addStretch(1)
        return page

    def _build_navigation_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Navigation",
            "Visibility toggles, sidebars, and segmented controls under cranioz.ui.widgets.navigation.",
        )

        eye_row = QWidget()
        eye_layout = QHBoxLayout(eye_row)
        eye_layout.setContentsMargins(0, 0, 0, 0)
        eye = EyeToggleButton(self._icon_provider)
        eye.visibility_changed.connect(
            lambda visible: self._log(f"EyeToggleButton.visibility_changed({visible})")
        )
        eye_layout.addWidget(eye)
        eye_layout.addWidget(QLabel("Toggle to switch eye icon and accessible name"))
        eye_layout.addStretch(1)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "EyeToggleButton",
                    "cranioz.ui.widgets.navigation.eye_toggle_button",
                    "Checkable eye icon button emitting visibility_changed(bool).",
                ),
                eye_row,
            )
        )

        sidebar_box = QWidget()
        sidebar_layout = QHBoxLayout(sidebar_box)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        icon_sidebar = IconSidebar(self._icon_provider)
        icon_sidebar.add_item("home", "home", "Home")
        icon_sidebar.add_item("open", "open", "Open study")
        icon_sidebar.add_item("ceph", "module_cephalometry", "Cephalometry")
        icon_sidebar.add_item("guides", "module_guides", "Surgical guides")
        icon_sidebar.set_active("home")
        icon_sidebar.setFixedWidth(56)
        icon_sidebar.setMinimumHeight(180)
        active_label = QLabel("Active item: home")
        icon_sidebar.item_selected.connect(
            lambda key: (
                active_label.setText(f"Active item: {key}"),
                self._log(f"IconSidebar.item_selected({key!r})"),
            )
        )
        sidebar_layout.addWidget(icon_sidebar)
        sidebar_layout.addWidget(active_label)
        sidebar_layout.addStretch(1)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "IconSidebar",
                    "cranioz.ui.widgets.navigation.icon_sidebar",
                    "Vertical navigation bar with mutually exclusive icon buttons.",
                ),
                sidebar_box,
            )
        )

        seg_box = QWidget()
        seg_layout = QVBoxLayout(seg_box)
        seg_layout.setContentsMargins(0, 0, 0, 0)
        seg_accent = SegmentedControl(
            [
                SegmentItem("axial", "Axial"),
                SegmentItem("coronal", "Coronal"),
                SegmentItem("sagittal", "Sagittal"),
                SegmentItem("volume", "3D View"),
            ],
            variant="accent",
        )
        seg_accent.set_selected("axial")
        seg_accent.selection_changed.connect(
            lambda key: self._log(f"SegmentedControl[accent].selection_changed({key!r})")
        )
        seg_tonal = SegmentedControl(
            [
                SegmentItem("day", "Day"),
                SegmentItem("week", "Week"),
                SegmentItem("month", "Month"),
                SegmentItem("year", "Year", enabled=False, tooltip="Unavailable"),
            ],
            variant="tonal",
        )
        seg_tonal.set_selected("week")
        seg_tonal.selection_changed.connect(
            lambda key: self._log(f"SegmentedControl[tonal].selection_changed({key!r})")
        )
        anim_check = QCheckBox("Animated sliding indicator")
        anim_check.setChecked(True)
        anim_check.toggled.connect(
            lambda checked: (seg_accent.set_animated(checked), seg_tonal.set_animated(checked))
        )
        seg_layout.addWidget(QLabel("Accent variant:"))
        seg_layout.addWidget(seg_accent)
        seg_layout.addWidget(QLabel("Tonal variant (with disabled item):"))
        seg_layout.addWidget(seg_tonal)
        seg_layout.addWidget(anim_check)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "SegmentedControl",
                    "cranioz.ui.widgets.navigation.segmented_control",
                    "Mutually exclusive horizontal segmented control with accent/tonal variants.",
                ),
                seg_box,
            )
        )

        vis_toggle = VisibilityToggle("Show Agenda tab")
        vis_toggle.toggled.connect(lambda checked: self._log(f"VisibilityToggle = {checked}"))
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "VisibilityToggle",
                    "cranioz.ui.widgets.navigation.visibility_toggle",
                    "Generic semantic visible/hidden checkbox defaulting to checked.",
                ),
                vis_toggle,
            )
        )

        layout.addStretch(1)
        return page

    def _build_sections_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Sections",
            "Expandable and reorderable section containers under cranioz.ui.widgets.sections.",
        )

        section = CollapsibleSection(
            "Acquisition Parameters",
            draggable=True,
            subtitle="DICOM metadata summary",
            icon_provider=self._icon_provider,
        )
        section.set_status("OK", severity="success")
        section.set_body_widget(QLabel("Slice thickness: 0.30 mm · kVp: 120 · mA: 5.0"))
        section.expanded_changed.connect(
            lambda exp: self._log(f"CollapsibleSection.expanded_changed({exp})")
        )
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "CollapsibleSection",
                    "cranioz.ui.widgets.sections.collapsible_section",
                    "Expandable section with optional subtitle, status badge, and drag handle.",
                ),
                section,
            )
        )

        drag_box = QWidget()
        drag_layout = QVBoxLayout(drag_box)
        drag_layout.setContentsMargins(0, 0, 0, 0)
        drag_list = DragList()
        for key, title in (
            ("documents", "Documents"),
            ("schedule", "Schedule"),
            ("procedures", "Procedures"),
            ("budgets", "Budgets"),
        ):
            item = CollapsibleSection(title, draggable=True, icon_provider=self._icon_provider)
            item.set_body_widget(QLabel(f"Content for {title}"))
            drag_list.add_section(key, item)

        order_label = QLabel()

        def update_order(keys: list[str]) -> None:
            order_label.setText(f"Order: {' → '.join(keys)}")
            self._log(f"DragList.order_changed({keys})")

        drag_list.order_changed.connect(update_order)
        order_label.setText(f"Order: {' → '.join(drag_list.keys())}")
        drag_layout.addWidget(drag_list)
        drag_layout.addWidget(order_label)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "DragList",
                    "cranioz.ui.widgets.sections.drag_list",
                    "Reorderable vertical list of CollapsibleSection items with stable string keys.",
                ),
                drag_box,
            )
        )

        layout.addStretch(1)
        return page

    def _build_sliders_page(self) -> QWidget:
        page, layout = self._page_shell(
            "Sliders",
            "Slider-based composite widgets under cranioz.ui.widgets.sliders.",
        )

        color_box = QWidget()
        color_layout = QHBoxLayout(color_box)
        color_layout.setContentsMargins(0, 0, 0, 0)
        color_control = ColorControl(color=(0.35, 0.62, 0.85), model=ColorModel.RGB)
        swatch = QFrame()
        swatch.setFixedSize(72, 72)
        swatch.setFrameShape(QFrame.Shape.StyledPanel)

        def update_swatch(rgb: object) -> None:
            if not isinstance(rgb, tuple) or len(rgb) != 3:
                return
            r, g, b = (int(round(c * 255)) for c in rgb)
            swatch.setStyleSheet(f"background-color: rgb({r}, {g}, {b}); border-radius: 6px;")
            self._log(f"ColorControl.color_changed({rgb[0]:.2f}, {rgb[1]:.2f}, {rgb[2]:.2f})")

        color_control.color_changed.connect(update_swatch)
        update_swatch(color_control.color)
        color_layout.addWidget(color_control, 1)
        color_layout.addWidget(swatch, alignment=Qt.AlignmentFlag.AlignTop)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "ColorControl",
                    "cranioz.ui.widgets.sliders.color_control",
                    "RGB/CMYK/HSV/HCV channel slider editor with live gradients.",
                ),
                color_box,
            )
        )

        slider_box = QWidget()
        slider_layout = QVBoxLayout(slider_box)
        slider_layout.setContentsMargins(0, 0, 0, 0)
        stacked = LabeledSlider("Opacity", minimum=0, maximum=100, value=65)
        stacked.value_changed.connect(
            lambda v: self._log(f"LabeledSlider[stacked].value_changed({v})")
        )
        inline = LabeledSlider("Contrast", minimum=-100, maximum=100, value=15, inline=True)
        inline.value_changed.connect(
            lambda v: self._log(f"LabeledSlider[inline].value_changed({v})")
        )
        slider_layout.addWidget(stacked)
        slider_layout.addWidget(inline)
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "LabeledSlider",
                    "cranioz.ui.widgets.sliders.labeled_slider",
                    "QSlider paired with label and numeric readout (stacked or inline).",
                ),
                slider_box,
            )
        )

        slice_control = SliceControl(idle_opacity=1.0)
        slice_control.set_range(0, 240, 120)
        slice_control.value_changed.connect(
            lambda v: self._log(f"SliceControl.value_changed({v})")
        )
        layout.addWidget(
            _make_card(
                WidgetEntry(
                    "SliceControl",
                    "cranioz.ui.widgets.sliders.slice_control",
                    "Compact floating slice counter and slider designed for viewport overlays.",
                ),
                slice_control,
            )
        )

        layout.addStretch(1)
        return page

    # ---- handlers ------------------------------------------------

    def _filter_categories(self, query: str) -> None:
        normalized = query.strip().lower()
        for row in range(self._category_list.count()):
            item = self._category_list.item(row)
            name = str(item.data(Qt.ItemDataRole.UserRole)).lower()
            item.setHidden(bool(normalized) and normalized not in name)

    def _on_category_selected(self, row: int) -> None:
        if 0 <= row < self._stack.count():
            self._stack.setCurrentIndex(row)

    def _on_theme_changed(self) -> None:
        theme_name = self._theme_combo.currentData()
        mode = ThemeMode.DARK if theme_name is ThemeName.DARK else ThemeMode.LIGHT
        self._theme_service.set_mode(mode)
        self._apply_theme()
        self._log(f"Theme changed to {mode.value}")

    def _apply_theme(self) -> None:
        self._theme_service.compiler().apply(self._theme_service.compiled())
        self._icon_provider.invalidate_cache()
        for button in self._icon_buttons:
            button.refresh_icon()
        for button in self._primary_buttons:
            button.refresh_icon()

    def _log(self, message: str) -> None:
        self._signal_label.setText(f"Last event: {message}")


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = WidgetCatalogWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
