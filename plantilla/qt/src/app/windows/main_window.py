"""The main window."""

from typing import override

from PySide6.QtCore import QByteArray, QCoreApplication, QSettings, Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QLabel, QMainWindow

# Where the window keeps its geometry and the state of its bars.
GEOMETRY = "window_geometry"
STATE = "window_state"


class MainWindow(QMainWindow):
    """The app's window: it comes back where it was closed."""

    def __init__(self) -> None:
        """Build the window and restore its geometry and state."""
        super().__init__()
        self.setWindowTitle(QCoreApplication.translate("MainWindow", "PRODUCTO"))
        content = QLabel(QCoreApplication.translate("MainWindow", "PRODUCTO"))
        content.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCentralWidget(content)
        settings = QSettings()
        geometry = settings.value(GEOMETRY)
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)
        state = settings.value(STATE)
        if isinstance(state, QByteArray):
            self.restoreState(state)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        """Save the geometry and the state before closing."""
        settings = QSettings()
        settings.setValue(GEOMETRY, self.saveGeometry())
        settings.setValue(STATE, self.saveState())
        super().closeEvent(event)
