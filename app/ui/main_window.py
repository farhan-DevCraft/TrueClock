"""Application shell: sidebar navigation, live header and the stacked pages.

The window owns the services. Every view receives them by constructor injection,
which keeps the pages free of globals and makes the data flow one-directional:
services emit signals, views render, views call service methods.
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QFont, QKeySequence, QShortcut
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from app.config import APP_NAME, APP_TAGLINE, APP_VERSION, Settings
from app.models import format_clock
from app.service.alarm_service import AlarmService
from app.service.clock_service import ClockService
from app.service.stopwatch_service import StopwatchService
from app.service.timer_service import TimerService
from app.theme import ThemeManager
from app.ui.alarm_popup import AlarmPopup
from app.ui.alarms_view import AlarmsView
from app.ui.clock_view import ClockView
from app.ui.settings_view import SettingsView
from app.ui.stopwatch_view import StopwatchView
from app.ui.timer_view import TimerView
from app.ui.world_clock_view import WorldClockView

PAGES = (
    ("Clock", "clock"),
    ("Timer", "timer"),
    ("Stopwatch", "stopwatch"),
    ("Alarms", "alarms"),
    ("World clock", "world"),
    ("Settings", "settings"),
)


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._popups: list[AlarmPopup] = []
        self._allow_close = False
        self._shutdown_complete = False

        # --- services ---------------------------------------------------------
        self._alarms = AlarmService(settings.store_for_alarms(), self)
        self._timer = TimerService(self)
        self._stopwatch = StopwatchService(self)
        self._clock = ClockService(self._alarms, self)

        self._build_ui()
        self._build_tray_icon()
        self._wire_shortcuts()
        self._restore_geometry()

        # --- live wiring ------------------------------------------------------
        self._clock.tick.connect(self._on_tick)
        self._clock.second_changed.connect(self._on_second)
        self._clock.alarm_due.connect(self._on_alarm_due)
        self._alarms.changed.connect(self._update_next_alarm)

        self._next_alarm_timer = QTimer(self)
        self._next_alarm_timer.setInterval(30_000)
        self._next_alarm_timer.timeout.connect(self._update_next_alarm)
        self._next_alarm_timer.start()

        self._update_next_alarm()
        self._clock.start()
        application = QApplication.instance()
        if application is not None:
            application.aboutToQuit.connect(self._shutdown)

    # --------------------------------------------------------------------- build
    def _build_ui(self) -> None:
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.setMinimumSize(QSize(1000, 660))

        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)

        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        shell.addWidget(self._build_sidebar())

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(16)

        content_layout.addLayout(self._build_top_bar())

        self._stack = QStackedWidget()
        self._clock_view = ClockView(self._settings, self._theme)
        self._timer_view = TimerView(self._timer, self._settings, self._theme)
        self._stopwatch_view = StopwatchView(self._stopwatch, self._settings, self._theme)
        self._alarms_view = AlarmsView(self._alarms, self._settings, self._theme)
        self._world_view = WorldClockView(self._settings, self._theme)
        self._settings_view = SettingsView(self._settings, self._theme)

        for view in (
            self._clock_view,
            self._timer_view,
            self._stopwatch_view,
            self._alarms_view,
            self._world_view,
            self._settings_view,
        ):
            self._stack.addWidget(view)

        content_layout.addWidget(self._stack, 1)
        shell.addWidget(content, 1)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(228)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(6)

        brand = QLabel(APP_NAME)
        brand.setObjectName("h2")
        layout.addWidget(brand)

        tagline = QLabel(APP_TAGLINE)
        tagline.setObjectName("faint")
        tagline.setWordWrap(True)
        layout.addWidget(tagline)

        layout.addSpacing(18)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons: list[QPushButton] = []

        for index, (label, _key) in enumerate(PAGES):
            button = QPushButton(label)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, page=index: self._go_to(page))
            self._nav_group.addButton(button, index)
            self._nav_buttons.append(button)
            layout.addWidget(button)

        self._nav_buttons[0].setChecked(True)

        layout.addStretch(1)

        self._theme_button = QPushButton("Light theme")
        self._theme_button.setObjectName("ghost")
        self._theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme_button.clicked.connect(self._toggle_theme)
        layout.addWidget(self._theme_button)

        version = QLabel(f"Version {APP_VERSION}")
        version.setObjectName("faint")
        layout.addWidget(version)

        return sidebar

    def _build_top_bar(self) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.setSpacing(12)

        self._next_alarm_label = QLabel("No alarms scheduled")
        self._next_alarm_label.setObjectName("muted")
        bar.addWidget(self._next_alarm_label)
        bar.addStretch(1)

        self._clock_chip = QLabel("--:--:--")
        chip_font = QFont("JetBrains Mono")
        chip_font.setPixelSize(15)
        chip_font.setWeight(QFont.Weight.DemiBold)
        self._clock_chip.setFont(chip_font)
        self._clock_chip.setObjectName("accent")
        bar.addWidget(self._clock_chip)

        return bar

    # ------------------------------------------------------------------ shortcuts
    def _wire_shortcuts(self) -> None:
        for index in range(len(PAGES)):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.activated.connect(lambda page=index: self._go_to(page))

        bindings = (
            ("Ctrl+T", self._toggle_theme),
            ("Ctrl+R", self._reset_active),
            ("Ctrl+N", self._alarms_view.create_alarm),
            ("Space", self._toggle_active),
        )
        for sequence, handler in bindings:
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(handler)

        quit_shortcut = QShortcut(QKeySequence("Ctrl+Q"), self)
        quit_shortcut.activated.connect(self._quit_application)

    def _build_tray_icon(self) -> None:
        self._tray_icon = QSystemTrayIcon(self.windowIcon(), self)
        self._tray_icon.setToolTip(APP_NAME)

        menu = QMenu(self)
        show_action = menu.addAction(f"Open {APP_NAME}")
        show_action.triggered.connect(self._show_from_tray)
        stop_sound_action = menu.addAction("Stop timer sound")
        stop_sound_action.triggered.connect(self._timer_view.stop_sound)
        menu.addSeparator()
        quit_action = menu.addAction(f"Quit {APP_NAME}")
        quit_action.triggered.connect(self._quit_application)

        self._tray_icon.setContextMenu(menu)
        self._tray_icon.activated.connect(self._on_tray_activated)
        self._tray_icon.show()

    def set_instance_server(self, server: QLocalServer) -> None:
        self._instance_server = server
        server.newConnection.connect(self._on_instance_connection)
        self._on_instance_connection()

    def _on_instance_connection(self) -> None:
        while self._instance_server.hasPendingConnections():
            client = self._instance_server.nextPendingConnection()
            client.setProperty("command_buffer", b"")
            client.readyRead.connect(
                lambda socket=client: self._read_instance_command(socket)
            )
            client.disconnected.connect(client.deleteLater)
            if client.bytesAvailable():
                self._read_instance_command(client)

    def _read_instance_command(self, client: QLocalSocket) -> None:
        buffered = client.property("command_buffer")
        command = bytes(buffered or b"") + bytes(client.readAll())
        if b"\n" not in command:
            client.setProperty("command_buffer", command)
            return
        if command.partition(b"\n")[0] == b"show":
            self._show_from_tray()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in {
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        }:
            self._show_from_tray()

    def _show_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_application(self) -> None:
        self._allow_close = True
        self.close()
        QApplication.quit()

    def _shutdown(self) -> None:
        if self._shutdown_complete:
            return
        self._shutdown_complete = True
        self._clock.stop()
        self._next_alarm_timer.stop()
        self._timer.reset()
        if self._stopwatch.is_running:
            self._stopwatch.pause()
        self._timer_view.stop_sound()
        for popup in list(self._popups):
            popup.close()
        self._tray_icon.hide()

    def _go_to(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        self._nav_buttons[index].setChecked(True)

    def _toggle_theme(self) -> None:
        self._settings.set("theme", "light" if self._theme.is_dark else "dark")

    def _toggle_active(self) -> None:
        index = self._stack.currentIndex()
        if index == 1:
            self._timer_view.toggle()
        elif index == 2:
            self._stopwatch.toggle()

    def _reset_active(self) -> None:
        index = self._stack.currentIndex()
        if index == 1:
            self._timer.reset()
        elif index == 2:
            self._stopwatch.reset()

    # --------------------------------------------------------------------- ticks
    def _on_tick(self, moment: datetime) -> None:
        self._clock_view.set_time(moment)

    def _on_second(self, moment: datetime) -> None:
        self._clock_view.set_time(moment)
        self._world_view.set_time(moment)
        self._clock_chip.setText(
            format_clock(
                moment,
                use_24h=self._settings.use_24h,
                show_seconds=bool(self._settings.get("show_seconds", True)),
            )
        )

    def _update_next_alarm(self) -> None:
        upcoming = self._alarms.next_alarm(datetime.now())
        if upcoming is None:
            self._next_alarm_label.setText("No alarms scheduled")
            return

        alarm, moment = upcoming
        self._next_alarm_label.setText(
            f"Next alarm {moment.strftime('%a %H:%M')}  ·  {alarm.label}"
        )

    # -------------------------------------------------------------------- alarms
    def _on_alarm_due(self, alarm) -> None:
        popup = AlarmPopup(alarm, self._settings, self._theme, self)
        popup.snoozed.connect(self._on_snooze)
        popup.finished.connect(lambda *_: self._forget_popup(popup))
        self._popups.append(popup)
        popup.show()
        popup.raise_()
        popup.activateWindow()

    def _on_snooze(self, alarm, minutes: int) -> None:
        self._alarms.snooze(alarm, minutes)

    def _forget_popup(self, popup: AlarmPopup) -> None:
        if popup in self._popups:
            self._popups.remove(popup)
        popup.deleteLater()

    # ------------------------------------------------------------------ geometry
    def _restore_geometry(self) -> None:
        window = self._settings.get("window", {}) or {}
        width = int(window.get("width", 1200))
        height = int(window.get("height", 780))
        self.resize(max(1000, width), max(660, height))

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt naming
        self._settings.set(
            "window",
            {"width": self.width(), "height": self.height()},
        )
        if not self._allow_close:
            self.hide()
            event.ignore()
            return

        self._shutdown()
        super().closeEvent(event)