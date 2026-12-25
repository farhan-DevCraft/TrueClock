# TrueClock – Free Open-Source Desktop Clock for Windows, Linux & macOS

**TrueClock** is a free, open-source, modern desktop clock application built with **Python 3.10+ and PySide6**. It combines a digital clock, analog clock, calendar, alarm clock, countdown timer, stopwatch, and world clock in one lightweight, customizable desktop application.

Designed as an all-in-one time management solution, TrueClock provides essential clock and productivity tools without requiring Microsoft Store access, additional font downloads, or a permanent internet connection.

Whether you use **Windows 10, Windows 11, Windows LTSC, Linux, or macOS**, TrueClock brings reliable timekeeping and everyday scheduling features to your desktop.

**Digital Clock · Analog Clock · Alarm Clock · Calendar · Countdown Timer · Stopwatch · World Clock · Tasks**

---

## 📸 Screenshots

Take a look at TrueClock's clean, modern desktop interface.

### Desktop Clock and Calendar

View the current time with a large analog clock, digital clock, and interactive monthly calendar in one convenient dashboard.

![TrueClock desktop clock application showing an analog clock, digital clock, and monthly calendar](screenshots/Clock.webp)

### Precision Stopwatch

Track elapsed time, record laps, and compare lap times with the built-in precision stopwatch.

![TrueClock desktop stopwatch application with lap recording interface](screenshots/clock-stopwatch.webp)

---

## 📥 Download TrueClock

**Current source version: 1.2.4.** Downloadable release packages, when published, are listed on the [TrueClock Releases page](https://github.com/farhan-DevCraft/TrueClock/releases).

Choose the package for your operating system:

| Platform | Build output |
| --- | --- |
| Windows (64-bit) | `TrueClock-Windows.zip` |
| Linux (64-bit) | `TrueClock-Linux.zip` |
| macOS | `TrueClock-macOS.zip` (created by the release workflow) |

The GitHub Actions release workflow builds these packages from a version tag and attaches them to a draft release. No direct download URL is assumed before that release is published.

**Prefer to build from source?** Follow the [installation instructions](#-installation) below.

> **macOS:** A macOS package is not listed here because a downloadable macOS release asset is not currently provided. Check the [Releases page](https://github.com/farhan-DevCraft/TrueClock/releases) for future availability.

---

## ✨ Key Features

TrueClock combines multiple timekeeping and productivity tools into a single desktop application.

- **Digital Clock** – Large, clear digital time display with optional blinking colon and 12/24-hour formats.
- **Analog Clock** – Custom-drawn analog clock with smooth sweeping second hand.
- **Calendar** – Interactive monthly calendar with month navigation, current date highlighting, and date selection.
- **Countdown Timer** – Custom durations, quick presets, pause/resume, time extensions, visual progress ring, and completion alerts.
- **Stopwatch** – High-resolution stopwatch with centisecond display, unlimited lap recording, and fastest/slowest lap highlighting.
- **Alarm Clock** – Multiple alarms with custom labels, weekday repetition, snooze functionality, and customizable alarm sounds.
- **World Clock** – Display the current time in multiple cities using IANA time zones, UTC offsets, and relative day indicators.
- **System Tray Integration** – Keep TrueClock running in the background while alarms and timers continue working.
- **Single-Instance Support** – Prevent duplicate application instances and restore the existing window when launching TrueClock again.
- **Customizable Themes** – Light and dark themes with five accent color presets.
- **Audio Alerts** – Six built-in alarm sounds and support for custom local audio files.
- **Task Management** – Active and confirmed task views, recurring daily tasks, per-task reset times, and configurable automatic cleanup.
- **Flexible Data Storage** – Choose a shared folder or mounted drive for task and alarm data.

Completed regular tasks are automatically removed after the configured confirmation period (60 seconds by default). Daily tasks remain confirmed for 5 seconds by default, then wait for their per-task reset time (06:00 by default). These values can be changed in Settings. The storage folder can be changed from Settings → Data; mount and unlock an external drive before starting TrueClock.

---

## 🖥️ Why Choose TrueClock?

Many default desktop clock applications offer only basic timekeeping features or lack advanced functionality on minimal operating system installations.

TrueClock provides a complete desktop clock and time management experience in one application.

### What Makes TrueClock Different?

- **Free and Open Source** – Distributed under the MIT License.
- **No Microsoft Store Required** – Suitable for Windows LTSC and systems without Microsoft Store access.
- **Cross-Platform Design** – Supports Windows, Linux, and macOS.
- **All-in-One Desktop Clock** – Digital clock, analog clock, calendar, alarms, timer, stopwatch, and world clock.
- **Lightweight Architecture** – Built with Python and PySide6 using native Qt widgets.
- **Offline-Friendly** – Core application features work without requiring an internet connection.
- **Customizable Interface** – Switch themes, accent colors, and time formats.
- **Local Data Storage** – User preferences and scheduling data are stored locally.

---

## 💻 Supported Platforms

| Operating System | Support |
| --- | --- |
| Windows 10 | Supported |
| Windows 11 | Supported |
| Windows LTSC | Supported |
| Linux | Supported |
| macOS 12+ | Supported |

**Note:** Actual compatibility may depend on the operating system version, Qt platform plugins, and available desktop environment features.

---

## 📦 Requirements

| Component | Requirement |
| --- | --- |
| Python | 3.10 or newer |
| PySide6 | 6.6 or newer |
| tzdata | IANA time zone database (required on Windows when system data is unavailable) |
| Operating System | Windows 10/11, macOS 12+, or a modern Linux desktop |

Python 3.11 or 3.12 is recommended.

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/farhan-DevCraft/TrueClock.git
cd TrueClock
```

### 2. Create a Virtual Environment

Using a virtual environment is recommended to keep project dependencies isolated.

```bash
python -m venv .venv
```

**Windows:**

```powershell
.venv\Scripts\activate
```

**Linux and macOS:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Launch TrueClock

```bash
python main.py
```

TrueClock should now launch on your desktop.

---

## 🏗️ Project Structure

The project follows a modular architecture that separates application services, user interface components, data models, and configuration management.

```text
TrueClock/
├── main.py
├── requirements.txt
├── trueclock.ico
├── LICENSE
├── README.md
│
├── screenshots/
│   ├── Clock.webp
│   └── clock-stopwatch.webp
│
├── audio/
│   ├── Alarm_1.mp3
│   ├── Alarm_2.mp3
│   ├── Alarm_3.mp3
│   ├── Alarm_4.mp3
│   ├── Alarm_5.mp3
│   └── Alarm_6.mp3
│
├── .github/
│   └── workflows/
│       └── build.yml
│
└── app/
    ├── config.py
    ├── storage.py
    ├── theme.py
    ├── models.py
    ├── audio.py
    ├── single_instance.py
    ├── linux_integration.py
    │
    ├── service/
    │   ├── clock_service.py
    │   ├── alarm_service.py
    │   ├── timer_service.py
    │   ├── stopwatch_service.py
    │   └── world_clock.py
    │
    └── ui/
        ├── main_window.py
        ├── widgets.py
        ├── analog_clock.py
        ├── digital_clock.py
        ├── calendar_panel.py
        ├── timer_view.py
        ├── stopwatch_view.py
        ├── alarms_view.py
        ├── alarm_dialog.py
        ├── alarm_popup.py
        ├── world_clock_view.py
        └── settings_view.py
```

### Directory Overview

| File / Directory | Description |
| --- | --- |
| `main.py` | Application entry point, bootstrap, and crash guard |
| `app/config.py` | Application constants, default settings, and configuration |
| `app/storage.py` | Local JSON persistence and backup recovery |
| `app/theme.py` | Theme palettes, accent colors, and Qt stylesheets |
| `app/models.py` | Alarm and stopwatch lap data models |
| `app/audio.py` | Audio playback engine |
| `app/single_instance.py` | Single-instance management |
| `app/linux_integration.py` | Linux desktop integration |
| `app/service/` | Core timekeeping and scheduling services |
| `app/ui/` | Main window, views, dialogs, and custom widgets |
| `audio/` | Built-in alarm sound files |
| `screenshots/` | Application screenshots |
| `.github/workflows/` | Automated build workflows |

---

## 🧩 Application Architecture

TrueClock uses a modular, layered, signal-driven architecture to keep its application logic organized and maintainable.

### 1. Persistence Layer

**File:** `app/storage.py`

Handles local application data and configuration persistence.

Features include:

- JSON-based data storage.
- Atomic file writes using temporary files and `os.replace`.
- Backup file generation.
- Recovery from backup files to help prevent data loss.

### 2. Domain Layer

**File:** `app/models.py`

Contains the core application data models.

Features include:

- Python dataclasses.
- Alarm data models.
- Stopwatch lap models.
- Explicit `to_dict()` and `from_dict()` serialization methods.
- Separation of domain data from UI dependencies.

### 3. Service Layer

**Directory:** `app/service/`

Responsible for the application's timekeeping and scheduling logic.

| Service | Responsibility |
| --- | --- |
| `clock_service.py` | Clock updates and drift-free second-boundary synchronization |
| `alarm_service.py` | Alarm management, scheduling, and snooze queue |
| `timer_service.py` | Countdown timer state management |
| `stopwatch_service.py` | Stopwatch timing and lap statistics |
| `world_clock.py` | IANA time zones and UTC offset formatting |

The services use monotonic timing where appropriate and Qt signals to communicate state changes to the user interface.

### 4. Presentation Layer

**Directory:** `app/ui/`

Provides the graphical user interface using PySide6.

Custom-painted components use Qt's `QPainter` framework to render scalable interface elements, including:

- Analog clock faces.
- Digital clock displays.
- Circular timer progress indicators.
- Custom switches and interface cards.

### 5. Theme Engine

**File:** `app/theme.py`

Provides centralized theme management.

Features include:

- Light and dark color palettes.
- Five accent color presets.
- Dynamic Qt stylesheet generation.
- Consistent styling across the main window and dialogs.

---

## ⚙️ Features in Detail

### 🕒 Digital and Analog Clock

TrueClock provides two complementary clock interfaces.

**Digital Clock:**

- Large and readable time display.
- 12-hour and 24-hour formats.
- Optional blinking colon.
- Current weekday and date display.

**Analog Clock:**

- Custom-drawn clock face.
- Smooth sweeping second hand.
- Scalable rendering using Qt painting.

### 📅 Interactive Calendar

The integrated monthly calendar makes date navigation simple.

Features include:

- Monthly calendar view.
- Previous and next month navigation.
- Highlighting the current date.
- Interactive date selection.

### ⏱️ Countdown Timer

A customizable countdown timer for everyday tasks, productivity sessions, and reminders.

Features include:

- Quick duration presets.
- Custom countdown durations.
- Start, pause, and resume controls.
- One-minute and five-minute extensions.
- Circular visual progress indicator.
- Completion alerts.

### ⏲️ Precision Stopwatch

A stopwatch designed for accurate elapsed-time tracking.

Features include:

- Centisecond display.
- Start, pause, and reset controls.
- Unlimited lap recording.
- Lap time statistics.
- Automatic fastest and slowest lap highlighting.

### 🔔 Alarm Clock and Audio Alerts

TrueClock includes a flexible alarm management system.

Features include:

- Multiple independent alarms.
- Custom alarm labels.
- Weekday repetition schedules.
- Snooze functionality.
- Snooze queue management.
- Next alarm execution preview.
- Built-in alarm sounds.
- Custom local audio files.
- Configurable alert duration.

Six built-in audio files are included:

`Alarm_1.mp3` through `Alarm_6.mp3`

The configurable alert duration supports values from 1 to 3,600 seconds, with a default of 30 seconds.

### 🌍 World Clock

Keep track of time across different cities and time zones.

Features include:

- Multiple city entries.
- IANA time zone support.
- Live local time display.
- UTC offset information.
- Relative day indicators.

### 🎨 Themes and Personalization

Customize the application's appearance and behavior.

Available settings include:

- Light theme.
- Dark theme.
- Five accent color presets.
- 12-hour and 24-hour time formats.
- Blinking colon toggle.
- Custom snooze durations.

### 🖥️ System Tray and Background Operation

TrueClock supports background operation through system tray integration.

Features include:

- Minimize to the system tray.
- Keep timers and alarms running while the main window is hidden.
- Restore the existing application window.
- Tray menu actions for reopening the application.
- Silence active alerts.
- Clean application exit using `Ctrl + Q`.

Single-instance support also helps prevent multiple copies of the application from running simultaneously.

---

## ⌨️ Keyboard Shortcuts

TrueClock provides keyboard shortcuts for common application actions.

| Shortcut | Action |
| --- | --- |
| `Ctrl + 1` to `Ctrl + 6` | Switch between application views |
| `Ctrl + T` | Toggle Light / Dark theme |
| `Space` | Start or pause the active timer or stopwatch |
| `Ctrl + R` | Reset the active timer or stopwatch |
| `Ctrl + N` | Create a new alarm on the Alarms page |
| `Ctrl + Q` | Quit TrueClock |
| `Esc` | Close the active dialog |

---

## 💾 Configuration and Data Storage

TrueClock stores user preferences, alarms, and world clock settings locally in the application's configuration directory.

The intended data locations are:

| Operating System | Application Data Directory |
| --- | --- |
| Windows | `%APPDATA%\TrueClock` |
| macOS | `~/Library/Application Support/TrueClock` |
| Linux | `~/.config/TrueClock` |

Application data is stored locally using JSON files.

Atomic persistence and backup recovery help protect saved settings against interrupted writes.

If a custom storage folder (for example, an external drive) is unavailable or not writable at startup, TrueClock temporarily uses its standard per-user data directory and displays a warning. It does not create a directory at a missing mount point. The selected custom path is retained and will be used again automatically on the next launch after the drive is available. The active storage directory stays fixed for the current session so task and alarm services cannot unexpectedly split their writes. TrueClock keeps local snapshots of the latest task and alarm records while external storage is online. If the drive is unavailable at the next launch, the app uses those snapshots. Changes made offline are merged into the remounted folder on a later launch; destination files are backed up before merging, and offline records take precedence when IDs match.


---

## 🔧 Troubleshooting

### Blank Window on Linux

If the application opens with a blank window, check that the Qt platform plugin is configured correctly.

Try launching with:

```bash
QT_QPA_PLATFORM=xcb python main.py
```

Also ensure that the required Qt platform dependencies are installed.

### Missing Time Zones on Windows

If time zone information is unavailable, install or update the IANA time zone database package:

```bash
pip install --upgrade tzdata
```

### Corrupted Application Settings

If configuration files become corrupted, close TrueClock and remove the affected `settings.json` file from the application data directory.

TrueClock will regenerate default settings the next time it starts.

Keep a backup of important configuration files before deleting them.

### Dependencies Not Installed

If the application fails to start because a Python module is missing, reinstall the project dependencies:

```bash
pip install -r requirements.txt
```

---

## 🛠️ Technology Stack

TrueClock is built using the following technologies:

| Technology | Purpose |
| --- | --- |
| Python 3.10+ | Core programming language |
| PySide6 | Cross-platform graphical user interface |
| Qt | Desktop application framework |
| QPainter | Custom graphical rendering |
| JSON | Local configuration and data persistence |
| zoneinfo | IANA time zone handling |
| PyInstaller | Application packaging and executable builds |
| GitHub Actions | Automated build workflows |

---

## 📄 License

TrueClock is licensed under the **MIT License**.

You are free to use, modify, distribute, and include this software in other projects according to the terms of the license.

See the [LICENSE](LICENSE) file for complete license information.

---

## 🤝 Contributing

Contributions to TrueClock are welcome!

If you discover a bug, have a feature request, or want to improve the application, you are encouraged to participate.

You can contribute by:

- Reporting bugs through GitHub Issues.
- Suggesting new features.
- Improving documentation.
- Submitting code improvements.
- Opening Pull Requests.

Before submitting major changes, consider opening an issue to discuss the proposed improvement.

**GitHub Repository:**

https://github.com/farhan-DevCraft/TrueClock

---

## ⭐ Support the Project

If you find TrueClock useful, consider giving the repository a star on GitHub.

Your support helps improve the project, increase its visibility, and encourage further development.

---

**TrueClock – Your All-in-One Free Desktop Clock for Windows, Linux, and macOS.**

## Tasks

TrueClock includes a task dashboard with persistent JSON storage. Tasks support
completion, categories, priorities, optional due dates, search, status filtering,
editing, deletion, and clearing completed items. Task data is stored separately
from preferences and alarms in `tasks.json` under the application's user data
folder.
