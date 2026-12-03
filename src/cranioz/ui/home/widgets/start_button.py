"""StartButton — the icon-only "start planning" action.

The button is positioned by the parent HomePage in the bottom-right
corner. Its chrome is transparent, so only the SVG icon is visible. It
is disabled until the user has selected both a project and a flow.

The button does not know about project_id or flow_id. It only emits
`start_requested()` when clicked. The HomePage owns the state and
emits the full `project_open_requested(project_id, flow_id)` signal.

Styling is owned by the global QSS emitted by ``ThemeCompiler``. The
button only toggles its ``state`` property (``enabled`` / ``disabled``)
and repolishes itself; it never calls ``setStyleSheet``.

The icon is resolved via ``IconProvider``. Its state changes from
``IconState.DISABLED`` to ``IconState.READY`` when both the project
and flow are selected, using the theme's success color when ready.

The objectName uses underscores, not dots. Qt Style Sheets treat "."
as a class separator; a QSS selector ``#home_page.start_button``
would not match an objectName of ``"home_page.start_button"``. The
underscore form matches literally. See the QSS documentation on
selector syntax.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QPushButton, QWidget

from cranioz.infrastructure.i18n import tr
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState


class StartButton(QPushButton):
    """Transparent icon button for starting a planning session."""

    FIXED_SIZE: int = 55
    ICON_SIZE: int = 55

    start_requested = Signal()

    def __init__(
        self,
        icon_provider: IconProvider,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_provider = icon_provider
        self.setObjectName("home_page_start_button")
        self.setFixedSize(self.FIXED_SIZE, self.FIXED_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(tr("homepage.start_button.label", "Start"))
        self.setIconSize(QSize(self.ICON_SIZE, self.ICON_SIZE))
        self.setProperty("state", "disabled")
        self.setEnabled(False)
        self._set_state_icon(ready=False)
        self._repolish()
        self.clicked.connect(self.start_requested)

    def set_ready(self, ready: bool) -> None:
        """Enable (green) or disable (grey) the button."""
        self.setEnabled(ready)
        self.setProperty("state", "enabled" if ready else "disabled")
        self._set_state_icon(ready)
        self._repolish()

    def is_ready(self) -> bool:
        """Return True if the button is currently enabled."""
        return self.isEnabled()

    def _set_state_icon(self, ready: bool) -> None:
        """Use the icon provider's ready or disabled semantic color."""
        state = IconState.READY if ready else IconState.DISABLED
        self.setIcon(self._icon_provider.icon("start", size=self.ICON_SIZE, state=state))

    def _repolish(self) -> None:
        """Re-evaluate the stylesheet after a dynamic property changed."""
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
