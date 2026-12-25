
from __future__ import annotations

import getpass
import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon, QImageReader

LOGGER = logging.getLogger("trueclock.linux")


def _system_command_env() -> dict[str, str]:
    """Return an environment suitable for launching host Linux utilities.

    PyInstaller's ELF bootloader prepends its bundled libraries to
    LD_LIBRARY_PATH. That is correct for TrueClock itself, but host tools such
    as udisksctl and lsblk must use the system libraries. Otherwise a frozen
    app can fail to communicate with UDisks/DBus even though the same command
    works when main.py is run with the system Python.
    """
    env = os.environ.copy()
    original_library_path = env.pop("LD_LIBRARY_PATH_ORIG", None)
    if original_library_path is None:
        env.pop("LD_LIBRARY_PATH", None)
    else:
        env["LD_LIBRARY_PATH"] = original_library_path
    return env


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



def mount_configured_linux_storage(storage_path: str | Path) -> bool:
    """Ask UDisks2 to mount a configured removable volume when it is offline.

    This is intentionally Linux-only. For the standard desktop mount locations
    (/run/media/<user>/<volume> and /media/<user>/<volume>), the volume label is
    matched against ``lsblk`` and UDisks2 performs the mount. On GNOME/Fedora,
    any required authorization is handled by the desktop's PolicyKit agent;
    TrueClock never reads, stores, or forwards the user's password.

    Returns True only when the expected volume mount point is mounted.
    Unknown paths, ambiguous labels, missing utilities, and mount failures are
    left to the existing safe local-storage fallback.
    """
    if not sys.platform.startswith("linux"):
        return False

    configured = Path(storage_path).expanduser()
    mount_root: Path | None = None
    volume_label = ""
    for media_root in (Path("/run/media"), Path("/media")):
        try:
            relative = configured.relative_to(media_root)
        except ValueError:
            continue
        if len(relative.parts) < 3 or relative.parts[0] != getpass.getuser():
            continue
        volume_label = relative.parts[1]
        mount_root = media_root / relative.parts[0] / volume_label
        break

    if mount_root is None or not volume_label:
        return False
    if os.path.ismount(mount_root):
        return True

    lsblk = shutil.which("lsblk")
    udisksctl = shutil.which("udisksctl")
    if not lsblk or not udisksctl:
        LOGGER.warning("Cannot auto-mount configured storage: lsblk or udisksctl is unavailable")
        return False

    try:
        result = subprocess.run(
            [lsblk, "--json", "--paths", "--output", "PATH,FSTYPE,LABEL,UUID,MOUNTPOINTS"],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
            env=_system_command_env(),
        )
        devices = json.loads(result.stdout).get("blockdevices", [])

        def walk(items):
            for item in items:
                yield item
                yield from walk(item.get("children") or [])

        candidates = [
            item for item in walk(devices)
            if str(item.get("label") or "").casefold() == volume_label.casefold()
            and str(item.get("uuid") or "").strip()
            and str(item.get("fstype") or "").casefold() in {"ntfs", "ntfs3"}
        ]
        if len(candidates) != 1:
            LOGGER.warning(
                "Cannot safely identify configured NTFS volume %r (matches: %d)",
                volume_label, len(candidates),
            )
            return False

        volume_uuid = str(candidates[0]["uuid"]).strip()
        device_link = f"/dev/disk/by-uuid/{volume_uuid}"
        LOGGER.info("Requesting desktop mount for configured storage volume %s", volume_label)
        mount_result = subprocess.run(
            [udisksctl, "mount", "--block-device", device_link],
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
            env=_system_command_env(),
        )
        if mount_result.returncode != 0:
            LOGGER.warning(
                "UDisks2 could not mount configured storage volume %s: %s",
                volume_label, (mount_result.stderr or mount_result.stdout).strip(),
            )
            return False

        mounted = os.path.ismount(mount_root)
        if mounted:
            LOGGER.info("Configured storage volume mounted at %s", mount_root)
        else:
            LOGGER.warning(
                "UDisks2 reported a successful mount, but expected mount point is not mounted: %s",
                mount_root,
            )
        return mounted
    except (OSError, subprocess.SubprocessError, ValueError, TypeError) as error:
        LOGGER.warning("Could not auto-mount configured Linux storage: %s", error)
        return False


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
