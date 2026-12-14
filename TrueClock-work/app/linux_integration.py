
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon, QImageReader

LOGGER = logging.getLogger("trueclock.linux")


def resource_path(relative_path: str) -> Path:
    """Find resources in both source and PyInstaller builds."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / relative_path


def desktop_quote(value: str) -> str:
    """Quote a value according to Desktop Entry Exec syntax."""
    value = value.replace("\\", "\\\\")
    value = value.replace('"', '\\"')
    value = value.replace("`", "\\`")
    value = value.replace("$", "\\$")
    return f'"{value}"'


def create_linux_shortcut() -> bool:
    """Install/update the user's Linux desktop launcher and icon."""

    if not sys.platform.startswith("linux"):
        return False

    try:
        # Directories
        data_home = Path(
            os.environ.get(
                "XDG_DATA_HOME",
                Path.home() / ".local" / "share"
            )
        )

        hicolor_dir = data_home / "icons" / "hicolor"
        icon_128_dir = hicolor_dir / "128x128" / "apps"
        icon_256_dir = hicolor_dir / "256x256" / "apps"
        applications_dir = data_home / "applications"

        icon_128_dir.mkdir(parents=True, exist_ok=True)
        icon_256_dir.mkdir(parents=True, exist_ok=True)
        applications_dir.mkdir(parents=True, exist_ok=True)

        index_theme = hicolor_dir / "index.theme"
        if not index_theme.is_file():
            system_index_theme = Path("/usr/share/icons/hicolor/index.theme")
            if system_index_theme.is_file():
                shutil.copy2(system_index_theme, index_theme)
            else:
                index_theme.write_text(
                    "[Icon Theme]\n"
                    "Name=Hicolor\n"
                    "Directories=128x128/apps,256x256/apps\n\n"
                    "[128x128/apps]\n"
                    "Size=128\n"
                    "Type=Fixed\n"
                    "Context=Applications\n\n"
                    "[256x256/apps]\n"
                    "Size=256\n"
                    "Type=Fixed\n"
                    "Context=Applications\n",
                    encoding="utf-8",
                )

        # Prefer the original multi-resolution icon so the launcher gets its largest frame.
        source_icon = resource_path("trueclock.ico")
        if not source_icon.is_file():
            source_icon = resource_path("trueclock.png")

        if not source_icon.is_file():
            LOGGER.warning("TrueClock icon was not found: %s", source_icon)
            return False

        # Normalize the source icon to PNG for the freedesktop icon theme.
        installed_icon = icon_256_dir / "trueclock.png"
        reader = QImageReader(str(source_icon))
        largest_image = 0
        largest_area = 0
        for index in range(reader.imageCount()):
            if reader.jumpToImage(index):
                size = reader.size()
                area = size.width() * size.height()
                if area > largest_area:
                    largest_image = index
                    largest_area = area
        reader.jumpToImage(largest_image)
        image = reader.read()
        if image.isNull() or not image.save(str(installed_icon), "PNG"):
            LOGGER.warning("Could not convert TrueClock icon to PNG: %s", source_icon)
            return False

        icon_128 = icon_128_dir / "trueclock.png"
        scaled_image = image.scaled(
            128,
            128,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        if scaled_image.isNull() or not scaled_image.save(str(icon_128), "PNG"):
            LOGGER.warning("Could not save 128x128 TrueClock icon: %s", icon_128)
            return False

        application = QGuiApplication.instance()
        if application is not None:
            application.setDesktopFileName("trueclock")
            application.setWindowIcon(QIcon(str(installed_icon)))

        cache_updater = shutil.which("gtk-update-icon-cache")
        if cache_updater:
            subprocess.run(
                [cache_updater, "-f", "-t", str(hicolor_dir)],
                check=True,
                capture_output=True,
                text=True,
            )
        else:
            LOGGER.warning("gtk-update-icon-cache is unavailable; GNOME may need a relogin to refresh icons")

        # Determine application command
        if getattr(sys, "frozen", False):
            executable = Path(sys.executable).resolve()
            exec_command = desktop_quote(str(executable))
        else:
            project_root = Path(__file__).resolve().parent.parent
            executable = Path(sys.executable).resolve()
            script = project_root / "main.py"

            exec_command = (
                desktop_quote(str(executable))
                + " "
                + desktop_quote(str(script))
            )

        # Create desktop entry
        desktop_file = applications_dir / "trueclock.desktop"

        content = f"""[Desktop Entry]
Version=1.0
Type=Application
Name=TrueClock
GenericName=Clock
Comment=Precision time, beautifully organised.
Exec={exec_command}
Icon=trueclock
Terminal=false
Categories=Utility;Clock;
StartupNotify=true
"""

        desktop_file.write_text(content, encoding="utf-8")
        desktop_file.chmod(0o755)

        LOGGER.info("Linux launcher installed: %s", desktop_file)
        return True

    except Exception:
        LOGGER.exception("Could not install Linux desktop launcher")
        return False
