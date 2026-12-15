# Changelog

## [1.2.2] - 2026-12-15

### Fixed
- Force theme-aware backgrounds for the task tabs, pages, and scroll-area viewport to prevent bright native Windows surfaces in dark mode.
- Improve task dashboard tab styling and empty states across dark and light themes.
- Replace the harsh high-priority red badge with a softer amber treatment.
- Remove a redundant task-title widget allocation.


## [1.2.0] - Unreleased

### Added
- Daily tasks with per-task reset times (default 06:00).
- Configurable confirmation visibility: 5 seconds for daily tasks and 60 seconds for regular tasks by default.
- Configurable daily reset and task confirmation settings.
- User-selectable storage folder for task and alarm data, with migration and restart guidance.
- Automatic cross-platform build packaging and GitHub Release asset upload driven by the release tag or `APP_VERSION`.

### Fixed
- Clock date header and calendar Today highlight now refresh when the date actually changes, rather than depending on a tick at second zero.

### Changed
- Build workflow excludes unrelated Python modules and strips supported binaries before ZIP packaging.

## 1.2.0-dev – task lifecycle repair

- Added dedicated Active, Confirmed, Daily waiting, and All tasks tabs.
- Confirmed tasks now remain visible for their configured retention period.
- Regular tasks are removed after the configured confirmation period.
- Daily tasks leave Confirmed after their configured grace period and remain in Daily waiting until their configured reset boundary.
- Reconciles elapsed confirmation/reset periods after long pauses and application restarts.
- Increased lifecycle polling to 500 ms for responsive transitions.
