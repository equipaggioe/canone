"""The entry point: create the QApplication and open the main window."""

import sys
from importlib.metadata import version

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

# Registers resources.qrc, which pyside6-rcc compiles: the icon, the
# images of assets/ and the translations.
import app.rc_resources  # noqa: F401
from app import theme
from app.services import language
from app.windows.main_window import MainWindow


def main() -> None:
    """Create the QApplication and open the main window."""
    app = QApplication(sys.argv)
    # Before any QSettings: they name its file.
    app.setOrganizationName("PRODUCTO")
    app.setApplicationName("PRODUCTO")
    # The version lives only in pyproject.toml.
    app.setApplicationVersion(version("PRODUCTO-desktop"))
    app.setWindowIcon(QIcon(":/icon.png"))
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    # Before any widget reads its texts.
    language.install(app)
    theme.apply(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
