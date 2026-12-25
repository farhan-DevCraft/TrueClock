"""TrueClock - a professional desktop clock suite built with PySide6.

This module is the process entry point. It is deliberately thin: it prepares
the Qt application object, installs a crash guard that keeps the UI alive,
hands control to the theme engine and finally shows the main window.

Run with::

    python main.py
"""

from __future__ import annotations

import logging
import sys
import traceback
from types import TracebackType

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from app.linux_integration import (
    create_linux_shortcut,
    mount_configured_linux_storage,
    resource_path,
)
from app.single_instance import create_instance_server
from app.config import (
    APP_NAME,
    APP_VERSION,
    DATA_DIR,
    LOG_FILE,
    ORGANIZATION,
    Settings,
    default_settings,
)
from app.storage import JsonStore
from app.theme import ThemeManager
from app.ui.main_window import MainWindow


def configure_logging() -> logging.Logger:
    """Send diagnostics to both a rotating file and the console."""
    logger = logging.getLogger("trueclock")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s  %(levelname)-8s %(name)s: %(message)s")

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    return logger


def install_exception_hook(logger: logging.Logger) -> None:
    """Report unexpected errors without tearing the application down.

    A clock that disappears because one slot raised is a bad clock. The hook
    logs the full traceback and shows a non-blocking message instead.
    """

    def hook(
        exc_type: type[BaseException],
        exc_value: BaseException,
        exc_tb: TracebackType | None,
    ) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return

        logger.error(
            "Unhandled exception\n%s",
            "".join(traceback.format_exception(exc_type, exc_value, exc_tb)),
        )
        if QApplication.instance() is not None:
            QMessageBox.critical(
                None,
                f"{APP_NAME} - unexpected error",
                "Something went wrong, but the application kept running.\n\n"
                f"{exc_type.__name__}: {exc_value}\n\n"
                f"Full details were written to:\n{LOG_FILE}",
            )

    sys.excepthook = hook


def main() -> int:
    # Fractional scaling keeps the custom painted widgets crisp on HiDPI screens.
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(ORGANIZATION)
    app.setFont(QFont("Inter", 10))
    app.setWindowIcon(QIcon(str(resource_path("trueclock.ico"))))
    app.setQuitOnLastWindowClosed(False)

    instance_server = create_instance_server(app)
    if instance_server is None:
        return 0

    logger = configure_logging()
    install_exception_hook(logger)

    store = JsonStore(DATA_DIR / "settings.json", defaults=default_settings())
    settings = Settings(store)
    # On Linux, request a desktop-managed mount before Settings chooses its
    # safe local fallback. UDisks2/PolicyKit owns any authentication dialog.
    # This branch is a no-op on Windows and macOS.
    configured_storage = settings.get("storage_directory", "")
    if configured_storage and sys.platform.startswith("linux"):
        mount_configured_linux_storage(configured_storage)

    try:
        active_data_dir = settings.data_directory
    except OSError as error:
        QMessageBox.critical(
            None,
            f"{APP_NAME} - storage unavailable",
            "TrueClock could not create or write to its local data folder.\\n\\n"
            f"{error}",
        )
        return 1

    if settings.storage_warning:
        QMessageBox.warning(
            None,
            f"{APP_NAME} - using local storage",
            settings.storage_warning,
        )
    theme = ThemeManager(settings, app)
    theme.apply()

    create_linux_shortcut()

    window = MainWindow(settings=settings, theme=theme)
    window.set_instance_server(instance_server)

    window.show()

    logger.info("%s %s started (data directory: %s)", APP_NAME, APP_VERSION, active_data_dir)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())