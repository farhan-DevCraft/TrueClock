# Changelog

## 1.2.0-dev - Task lifecycle fixes

- Fixed regular task confirmation cleanup using persisted absolute timestamps.
- Made daily task confirmation expiry separate from daily reactivation.
- Daily tasks now leave Confirmed after the configured grace period, remain dormant, and reactivate at the next configured reset boundary even if the app missed intermediate timer ticks.
- Added explicit Active, Confirmed, and Waiting for daily reset groups to the All tasks view.
- Improved recovery of older daily task records with missing reset metadata.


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
