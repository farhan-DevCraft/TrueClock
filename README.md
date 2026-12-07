# TrueClock – Free & Open-Source Desktop Clock for Windows and Linux

**TrueClock** is a modern, free, and open-source desktop clock application built with **Python 3.10+** and **PySide6**.

Designed as a powerful alternative to the default Windows clock, TrueClock brings essential time-management tools together in one polished, customizable desktop application.

Whether you're using Windows 10, Windows 11, Windows LTSC, macOS, or Linux, TrueClock provides a complete desktop clock experience without requiring Microsoft Store access or additional font downloads.

**Digital Clock · Analog Clock · Calendar · Timer · Stopwatch · Alarms · World Clock**

---

## ✨ Features

TrueClock combines multiple useful time-management tools in one application:

- **Digital Clock** – A large, clear digital clock with customizable time formats.
- **Analog Clock** – A custom-drawn analog clock with a smooth sweeping second hand.
- **Calendar** – A monthly calendar with date selection and current-day highlighting.
- **Countdown Timer** – Presets, custom durations, pause/resume, extensions, and completion alerts.
- **Stopwatch** – Centisecond precision, unlimited laps, and lap statistics.
- **Multiple Alarms** – Custom labels, weekday repetition, snooze, and audible alerts.
- **World Clock** – Track multiple cities and IANA time zones with live time and UTC offsets.
- **Customizable Themes** – Light and dark modes with five accent color presets.
- **Personalized Settings** – Configure clock formats, animations, calendar preferences, and more.

## 🖥️ Why TrueClock?

Not everyone has access to the Microsoft Store, and the default clock experience may not provide all the tools users need.

TrueClock aims to offer a modern, convenient alternative:

- Free and open-source.
- No Microsoft Store required.
- Suitable for Windows LTSC installations.
- Supports Windows, macOS, and Linux.
- Multiple time-management tools in one application.
- Customizable interface and themes.
- No extra fonts or network access required.

## 📸 Screenshots

<!-- Add application screenshots here -->

*Screenshots coming soon.*

## 📦 Requirements

| Component | Version |
| --- | --- |
| Python | 3.10 or newer (3.11 / 3.12 recommended) |
| PySide6 | 6.6 - 6.x |
| tzdata | Any recent release (time zone database on Windows) |
| Operating System | Windows 10/11, macOS 12+, or a modern Linux desktop |

## 🚀 Installation

### 1. Get the project

Clone the repository or download the source code, then enter the project directory:

```bash
cd TrueClock
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
```

Activate it:

**Windows:**
```bash
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## ▶️ Running TrueClock

Start the application with:

```bash
python main.py
```

No extra fonts or network access are required. The interface is drawn at runtime; the bundled icon is used for application and desktop integration.

## 🏗️ Project Structure

```text
TrueClock/
├── main.py                     # entry point: QApplication, crash guard, bootstrap
├── requirements.txt
├── README.md
└── app/
    ├── config.py               # constants, default settings, Settings service
    ├── storage.py              # atomic JSON persistence with backup recovery
    ├── theme.py                # palettes, accent presets, generated Qt stylesheet
    ├── models.py               # Alarm / Lap domain objects + formatting helpers
    ├── services/
    │   ├── clock_service.py    # single tick engine, drift-free second boundaries
    │   ├── alarm_service.py    # alarm CRUD, scheduling, snooze queue
    │   ├── timer_service.py    # countdown timer state machine
    │   ├── stopwatch_service.py# monotonic stopwatch with lap statistics
    │   └── world_clock.py      # zoneinfo helpers and offset formatting
    └── ui/
        ├── main_window.py      # shell: sidebar navigation + stacked pages
        ├── widgets.py          # reusable painted components (cards, ring, switch)
        ├── analog_clock.py     # custom-painted analog dial
        ├── digital_clock.py    # large digital readout
        ├── calendar_panel.py   # month grid with navigation and selection
        ├── timer_view.py       # timer page
        ├── stopwatch_view.py   # stopwatch page with lap table
        ├── alarms_view.py      # alarm list page
        ├── alarm_dialog.py     # create / edit alarm
        ├── world_clock_view.py # world clock page
        └── settings_view.py    # preferences page
```

## 🧩 Architecture

TrueClock follows a layered, signal-driven architecture:

- **Persistence Layer** – `storage.JsonStore` writes JSON atomically using a temporary file and `os.replace`, while maintaining a `.bak` backup to protect against interrupted writes.
- **Domain Layer** – `models.py` contains plain dataclasses with explicit `to_dict()` and `from_dict()` serialization. Qt objects do not leak into the domain models.
- **Service Layer** – Services manage application state and expose Qt signals such as `tick`, `state_changed`, `finished`, and `changed`. Views subscribe to these signals and update their presentation.
- **Presentation Layer** – Custom widgets use `QPainter` for the analog clock, progress ring, and toggle switch, providing scalable rendering without requiring external image assets.
- **Theme Layer** – `ThemeManager` generates a complete Qt stylesheet from the selected palette and accent color, applying theme changes throughout the application, including open dialogs.

All duration measurements use `time.monotonic()`, while a 50 ms `QTimer` drives updates and painting. The event loop remains responsive while the clock, timer, stopwatch, and alarms operate concurrently.

## ⚙️ Features in Detail

### Clock and Calendar
- Analog and digital clock displays.
- Smooth sweeping second hand.
- Weekday and date display.
- Monthly calendar with navigation.

### Alarms and Timer
- Choose from six built-in sounds or a custom audio file for each alarm and the timer.
- Set how long each alarm or timer alert plays (1–3,600 seconds; 30 seconds by default).
- Closing the main window hides TrueClock in the system tray; use the tray menu
  to reopen it, stop the timer sound, or quit the application. If the desktop does
  not provide a tray, launching TrueClock again restores the hidden window;
  `Ctrl+Q` quits TrueClock after reopening it.
- Today and selected-date highlighting.

### Countdown Timer
- Preset and custom durations.
- Start, pause, resume, and reset.
- Add 1 or 5 minutes.
- Visual progress ring.
- Completion alert.

### Stopwatch
- Centisecond precision.
- Unlimited lap recording.
- Fastest and slowest lap highlighting.
- Reset confirmation.

### Alarms
- Create and manage multiple alarms.
- Custom alarm labels.
- Weekday repetition patterns.
- Enable and disable individual alarms.
- Next-run preview.
- Snooze queue.
- Audible alerts with dismiss and snooze actions.

### World Clock
- Add and remove IANA time zones.
- Live time updates.
- UTC offset information.
- Day-relative labels.

### Settings and Customization
- Light and dark themes.
- Five accent color presets.
- 12-hour and 24-hour clock formats.
- Show or hide seconds.
- Smooth analog second hand.
- Blinking digital clock colon.
- Animation toggle.
- Custom snooze duration.
- First day of the week.
- Open application data directory.
- Reset settings to defaults.

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+1` .. `Ctrl+6` | Switch page |
| `Ctrl+T` | Toggle light / dark theme |
| `Space` | Start / pause the active timer or stopwatch |
| `Ctrl+R` | Reset the active timer or stopwatch |
| `Ctrl+N` | Create a new alarm (on the alarms page) |
| `Esc` | Close the current dialog |

## 💾 Data Storage

TrueClock automatically saves settings, alarms, and world clock entries between application launches.

Application data is stored in the standard configuration directory for each platform:

| Operating System | Data Directory |
| --- | --- |
| Windows | `%APPDATA%\TrueClock` |
| macOS | `~/Library/Application Support/TrueClock` |
| Linux | `~/.config/TrueClock` |

## 🔧 Troubleshooting

### Blank window on Linux

Make sure your session is not forcing the `offscreen` Qt platform plugin. Try:

```bash
QT_QPA_PLATFORM=xcb python main.py
```

### Blurry text on Windows

The application opts into fractional HiDPI scaling in `main.py`. Leave it enabled.

### A time zone is missing

Install or upgrade `tzdata`, which provides the IANA time zone database used by Python's `zoneinfo`.

```bash
pip install --upgrade tzdata
```

### Settings look incorrect after editing

Delete `settings.json` from the application data directory. TrueClock will rebuild the default settings on the next launch.

## 🌍 Cross-Platform Support

TrueClock is designed for:

- Windows 10 and Windows 11
- Windows LTSC
- macOS 12 and newer
- Modern Linux desktop environments

## 📄 License

See the repository's license file for licensing terms.

## 🤝 Contributing

Contributions, bug reports, feature suggestions, and improvements are welcome.

If you find a problem or have an idea that could make TrueClock better, feel free to open an issue or submit a pull request.

---

**TrueClock – A modern desktop clock, built for everyone.**