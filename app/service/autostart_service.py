
from pathlib import Path
import os
import platform
import shlex
import subprocess
import sys


class AutostartService:
    APP_NAME = "TrueClock"

    @staticmethod
    def _launch_command():
        if getattr(sys, "frozen", False):
            return [str(Path(sys.executable).resolve())]

        script = Path(sys.argv[0]).resolve()

        executable = sys.executable

        # Avoid opening a console window on Windows.
        if platform.system() == "Windows":
            pythonw = Path(executable).with_name("pythonw.exe")
            if pythonw.exists():
                executable = str(pythonw)

        return [executable, str(script)]

    @staticmethod
    def _desktop_quote(value):
        value = str(value)
        value = value.replace("\\", "\\\\")
        value = value.replace('"', '\\"')
        value = value.replace("`", "\\`")
        value = value.replace("$", "\\$")
        return f'"{value}"'

    @classmethod
    def set_enabled(cls, enabled: bool):
        system = platform.system()

        if system == "Windows":
            cls._set_windows(enabled)

        elif system == "Linux":
            cls._set_linux(enabled)

        else:
            raise OSError(
                f"Autostart is not supported on {system}"
            )

    @classmethod
    def _set_windows(cls, enabled):
        import winreg

        key_path = (
            r"Software\Microsoft\Windows"
            r"\CurrentVersion\Run"
        )

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            key_path,
            0,
            winreg.KEY_SET_VALUE
        ) as key:

            if enabled:
                command = subprocess.list2cmdline(
                    cls._launch_command()
                )

                winreg.SetValueEx(
                    key,
                    cls.APP_NAME,
                    0,
                    winreg.REG_SZ,
                    command
                )
            else:
                try:
                    winreg.DeleteValue(key, cls.APP_NAME)
                except FileNotFoundError:
                    pass

    @classmethod
    def _set_linux(cls, enabled):
        config_home = Path(
            os.environ.get(
                "XDG_CONFIG_HOME",
                Path.home() / ".config"
            )
        )

        autostart_dir = config_home / "autostart"
        desktop_file = (
            autostart_dir / "trueclock.desktop"
        )

        if not enabled:
            desktop_file.unlink(missing_ok=True)
            return

        command = " ".join(
            cls._desktop_quote(arg)
            for arg in cls._launch_command()
        )

        working_dir = str(Path.cwd().resolve())

        content = f"""[Desktop Entry]
Type=Application
Name=TrueClock
Comment=Precision time and task manager
Exec={command}
Path={cls._desktop_quote(working_dir)}
Terminal=false
X-GNOME-Autostart-enabled=true
"""

        autostart_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        desktop_file.write_text(
            content,
            encoding="utf-8"
        )

    @classmethod
    def is_enabled(cls):
        system = platform.system()

        if system == "Linux":
            config_home = Path(
                os.environ.get(
                    "XDG_CONFIG_HOME",
                    Path.home() / ".config"
                )
            )

            return (
                config_home
                / "autostart"
                / "trueclock.desktop"
            ).is_file()

        if system == "Windows":
            import winreg

            key_path = (
                r"Software\Microsoft\Windows"
                r"\CurrentVersion\Run"
            )

            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    key_path,
                    0,
                    winreg.KEY_QUERY_VALUE
                ) as key:
                    winreg.QueryValueEx(
                        key,
                        cls.APP_NAME
                    )
                    return True

            except FileNotFoundError:
                return False

        return False
