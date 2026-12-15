"""Modern task dashboard with editable cards and theme-aware styling."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, QTime, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QCheckBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QTimeEdit,
    QTabWidget,
    QWidget,
)

from app.models import Task
from app.service.task_service import TaskService
from app.theme import ThemeManager
from app.ui.widgets import Card

class TaskDueDateEdit(QDateEdit):
    """Date editor whose optional-date sentinel does not open in year 2000."""

    def showPopup(self) -> None:  # noqa: N802 - Qt API name
        super().showPopup()
        # When no due date is set, the editor stores its minimum date as a
        # sentinel. Keep that value, but show the current month in the popup.
        if self.date() == self.minimumDate():
            today = QDate.currentDate()
            self.calendarWidget().setCurrentPage(today.year(), today.month())



class TaskEditorDialog(QDialog):
    """Small editor for creating or updating one task."""

    def __init__(self, theme: ThemeManager, task: Task | None = None, parent: QWidget | None = None, default_reset_time: str = "06:00") -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit task" if task else "New task")
        self.setMinimumWidth(420)
        self._theme = theme

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 18)
        root.setSpacing(14)

        heading = QLabel("Edit task" if task else "Create a task")
        heading.setObjectName("h2")
        root.addWidget(heading)

        self.title_input = QLineEdit(task.title if task else "")
        self.title_input.setPlaceholderText("What needs to get done?")
        self.title_input.setClearButtonEnabled(True)
        root.addWidget(self.title_input)

        fields = QHBoxLayout()
        fields.setSpacing(10)

        self.category_input = QComboBox()
        self.category_input.addItems(["Personal", "Study", "Work", "Health", "Other"])
        self.priority_input = QComboBox()
        self.priority_input.addItems(["Low", "Medium", "High"])
        self.due_input = TaskDueDateEdit()
        self.due_input.setCalendarPopup(True)
        self.due_input.setDisplayFormat("dd MMM yyyy")
        self.due_input.setSpecialValueText("No due date")
        self.due_input.setMinimumDate(date(2000, 1, 1))
        self.due_input.setDate(self.due_input.minimumDate())

        if task:
            self.category_input.setCurrentText(task.category)
            self.priority_input.setCurrentText(task.priority)
            if task.due_date:
                parsed = date.fromisoformat(task.due_date)
                from PySide6.QtCore import QDate
                self.due_input.setDate(QDate(parsed.year, parsed.month, parsed.day))

        fields.addWidget(self._field("Category", self.category_input), 1)
        fields.addWidget(self._field("Priority", self.priority_input), 1)
        root.addLayout(fields)
        root.addWidget(self._field("Due date (optional)", self.due_input))

        self.daily_input = QCheckBox("Repeat this task every day")
        self.daily_input.setChecked(bool(task.is_daily) if task else False)
        root.addWidget(self.daily_input)
        self.reset_time_input = QTimeEdit()
        self.reset_time_input.setDisplayFormat("HH:mm")
        reset_text = task.reset_time if task else default_reset_time
        try:
            hour, minute = (int(part) for part in reset_text.split(":"))
            self.reset_time_input.setTime(QTime(hour, minute))
        except (ValueError, TypeError):
            self.reset_time_input.setTime(QTime(6, 0))
        self.reset_time_input.setEnabled(self.daily_input.isChecked())
        self.daily_input.toggled.connect(self.reset_time_input.setEnabled)
        root.addWidget(self._field("Daily reset time", self.reset_time_input))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)
        save_button = buttons.button(QDialogButtonBox.StandardButton.Save)
        save_button.setObjectName("primary")
        root.addWidget(buttons)
        self.title_input.setFocus()

    @staticmethod
    def _field(label: str, control: QWidget) -> QWidget:
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        caption = QLabel(label)
        caption.setObjectName("muted")
        layout.addWidget(caption)
        layout.addWidget(control)
        return wrapper

    def _accept_if_valid(self) -> None:
        if not self.title_input.text().strip():
            self.title_input.setFocus()
            self.title_input.setToolTip("Please enter a task title.")
            return
        self.accept()

    def values(self) -> tuple[str, str, str, str, bool, str]:
        due = "" if self.due_input.date() == self.due_input.minimumDate() else self.due_input.date().toString("yyyy-MM-dd")
        return (
            self.title_input.text().strip(),
            self.category_input.currentText(),
            self.priority_input.currentText(),
            due,
            self.daily_input.isChecked(),
            self.reset_time_input.time().toString("HH:mm"),
        )


class TaskCard(QFrame):
    """A single task row. The card only emits intent; the service owns data."""

    toggled = Signal(str, bool)
    edit_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, task: Task, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.task = task
        self._theme = theme
        self.setObjectName("taskCard")
        self.setMinimumHeight(78)
        self.setProperty("completed", task.completed)

        row = QHBoxLayout(self)
        row.setContentsMargins(18, 16, 16, 16)
        row.setSpacing(14)

        self.check_button = QPushButton("✓" if task.completed else "")
        self.check_button.setObjectName("taskCheck")
        self.check_button.setCheckable(True)
        self.check_button.setChecked(task.completed)
        self.check_button.setFixedSize(24, 24)
        self.check_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.check_button.setToolTip("Mark as completed" if not task.completed else "Mark as active")
        self.check_button.clicked.connect(self._on_check)
        row.addWidget(self.check_button, 0, Qt.AlignmentFlag.AlignVCenter)

        text_column = QVBoxLayout()
        text_column.setSpacing(4)
        self.title_label = QLabel(task.title)

        self.title_label.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        self.title_label.setStyleSheet("""
            font-size: 18px;
            font-weight: 600;
        """)
        self.title_label.setObjectName("taskTitleDone" if task.completed else "taskTitle")
        self.title_label.setWordWrap(True)
        text_column.addWidget(self.title_label)

        meta = QHBoxLayout()
        meta.setSpacing(8)
        category = QLabel(task.category)
        category.setObjectName("taskMeta")
        meta.addWidget(category)
        if task.is_daily:
            daily_badge = QLabel(f"Daily · reset {task.reset_time}")
            daily_badge.setObjectName("taskMeta")
            meta.addWidget(daily_badge)
        if task.due_date:
            due = QLabel(f"Due {date.fromisoformat(task.due_date).strftime('%d %b')}")
            due.setObjectName("taskMeta")
            meta.addWidget(due)
        meta.addStretch(1)
        text_column.addLayout(meta)
        row.addLayout(text_column, 1)

        priority = QLabel(task.priority)
        priority.setObjectName(f"priority{task.priority}")
        priority.setAlignment(Qt.AlignmentFlag.AlignCenter)
        priority.setMinimumWidth(68)
        row.addWidget(priority, 0, Qt.AlignmentFlag.AlignVCenter)

        self.edit_button = QPushButton("Edit")
        self.edit_button.setObjectName("taskAction")
        self.edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_button.clicked.connect(lambda: self.edit_requested.emit(task.identifier))
        row.addWidget(self.edit_button)

        self.delete_button = QPushButton("×")
        self.delete_button.setObjectName("taskDelete")
        self.delete_button.setFixedSize(30, 30)
        self.delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_button.setToolTip("Delete task")
        self.delete_button.clicked.connect(lambda: self.delete_requested.emit(task.identifier))
        row.addWidget(self.delete_button)

    def _on_check(self, checked: bool) -> None:
        self.check_button.setText("✓" if checked else "")
        self.check_button.setToolTip("Mark as active" if checked else "Mark as completed")
        self.toggled.emit(self.task.identifier, checked)


class TasksView(QWidget):
    """Dashboard view for task creation, progress, filtering and maintenance."""

    def __init__(self, service: TaskService, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._service = service
        self._theme = theme
        self._filter = "All"
        self._build_ui()
        self._service.changed.connect(self.refresh)
        self._theme.theme_changed.connect(self._refresh_theme)
        self.refresh()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(9)

        # Keep the page heading clear, but reserve most of the window for the
        # actual task workspace rather than a stack of dashboard cards.
        header = QHBoxLayout()
        title_column = QVBoxLayout()
        title_column.setSpacing(2)
        title = QLabel("My Tasks")
        title.setObjectName("h1")
        subtitle = QLabel("Stay focused. Get things done.")
        subtitle.setObjectName("muted")
        title_column.addWidget(title)
        title_column.addWidget(subtitle)
        header.addLayout(title_column)
        header.addStretch(1)
        self.today_label = QLabel(date.today().strftime("%a, %d %b"))
        self.today_label.setObjectName("taskToday")
        header.addWidget(self.today_label, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        # One slim overview replaces the two tall statistic cards and the
        # separate progress panel. All information remains visible.
        overview = QFrame()
        overview.setObjectName("taskOverview")
        overview.setMinimumHeight(58)
        overview_layout = QHBoxLayout(overview)
        overview_layout.setContentsMargins(15, 8, 15, 8)
        overview_layout.setSpacing(13)

        total_column = QVBoxLayout()
        total_column.setSpacing(0)
        self.total_value = QLabel("00")
        self.total_value.setObjectName("taskOverviewValue")
        total_caption = QLabel("Total tasks")
        total_caption.setObjectName("muted")
        total_column.addWidget(self.total_value)
        total_column.addWidget(total_caption)
        overview_layout.addLayout(total_column)

        separator_one = QFrame()
        separator_one.setObjectName("taskOverviewDivider")
        separator_one.setFrameShape(QFrame.Shape.VLine)
        overview_layout.addWidget(separator_one)

        done_column = QVBoxLayout()
        done_column.setSpacing(0)
        self.done_value = QLabel("00")
        self.done_value.setObjectName("taskOverviewValue")
        done_caption = QLabel("Completed")
        done_caption.setObjectName("muted")
        done_column.addWidget(self.done_value)
        done_column.addWidget(done_caption)
        overview_layout.addLayout(done_column)

        separator_two = QFrame()
        separator_two.setObjectName("taskOverviewDivider")
        separator_two.setFrameShape(QFrame.Shape.VLine)
        overview_layout.addWidget(separator_two)

        progress_column = QVBoxLayout()
        progress_column.setSpacing(5)
        progress_header = QHBoxLayout()
        progress_title = QLabel("Today's progress")
        progress_title.setObjectName("h3")
        self.progress_percent = QLabel("0%")
        self.progress_percent.setObjectName("accent")
        progress_header.addWidget(progress_title)
        progress_header.addStretch(1)
        progress_header.addWidget(self.progress_percent)
        progress_column.addLayout(progress_header)
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("taskProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)
        progress_column.addWidget(self.progress_bar)
        overview_layout.addLayout(progress_column, 1)
        root.addWidget(overview)

        # Search and remaining count share one compact toolbar.
        controls = QHBoxLayout()
        controls.setSpacing(12)
        section_title = QLabel("Your tasks")
        section_title.setObjectName("h3")
        self.remaining_label = QLabel("0 remaining")
        self.remaining_label.setObjectName("muted")
        controls.addWidget(section_title)
        controls.addWidget(self.remaining_label)
        controls.addStretch(1)
        find_label = QLabel("Find")
        find_label.setObjectName("muted")
        controls.addWidget(find_label)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search tasks...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumWidth(210)
        self.search_input.setMaximumWidth(460)
        self.search_input.textChanged.connect(self.refresh)
        controls.addWidget(self.search_input, 1)
        root.addLayout(controls)

        # The task list is deliberately the dominant element of this page.
        self.task_tabs = QTabWidget()
        self.task_tabs.setObjectName("taskTabs")
        self.task_tabs.setMinimumHeight(350)
        self.task_tabs.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        self._tab_layouts = {}
        self._tab_scrolls = {}
        for key, label in (
            ("active", "Active"),
            ("confirmed", "Confirmed"),
            ("waiting", "Daily waiting"),
            ("all", "All tasks"),
        ):
            page = QWidget()
            page.setObjectName("taskTabPage")
            page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(5, 6, 5, 5)
            page_layout.setSpacing(8)
            scroll = QScrollArea()
            scroll.setObjectName("taskScroll")
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            content = QWidget()
            content.setObjectName("taskScrollContent")
            content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            task_layout = QVBoxLayout(content)
            task_layout.setContentsMargins(3, 3, 7, 3)
            task_layout.setSpacing(10)
            task_layout.addStretch(1)
            scroll.setWidget(content)
            page_layout.addWidget(scroll)
            self.task_tabs.addTab(page, label)
            self._tab_layouts[key] = task_layout
            self._tab_scrolls[key] = scroll
        root.addWidget(self.task_tabs, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        self.clear_completed_button = QPushButton("Clear confirmed")
        self.clear_completed_button.setObjectName("ghost")
        self.clear_completed_button.clicked.connect(self._clear_completed)
        footer.addWidget(self.clear_completed_button)
        footer.addStretch(1)
        self.add_button = QPushButton("＋  Add new task")
        self.add_button.setObjectName("primary")
        self.add_button.setMinimumHeight(42)
        self.add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_button.clicked.connect(self._add_task)
        footer.addWidget(self.add_button)
        root.addLayout(footer)

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count() > 1:
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _add_task_card(self, layout: QVBoxLayout, task: Task) -> None:
        card = TaskCard(task, self._theme)
        card.toggled.connect(self._service.toggle)
        card.edit_requested.connect(self._edit_task)
        card.delete_requested.connect(self._delete_task)
        layout.insertWidget(layout.count() - 1, card)

    def refresh(self) -> None:
        tasks = self._service.all()
        total = len(tasks)
        active_count = sum(not task.completed for task in tasks)
        confirmed_count = sum(task.completed and bool(task.completed_at) for task in tasks)
        waiting_count = sum(task.completed and not task.completed_at and task.is_daily for task in tasks)
        completed = confirmed_count + waiting_count
        percent = round(completed / total * 100) if total else 0

        self.total_value.setText(f"{total:02d}")
        self.done_value.setText(f"{completed:02d}")
        self.remaining_label.setText(f"{active_count} remaining")
        self.progress_percent.setText(f"{percent}%")
        self.progress_bar.setValue(percent)
        self.clear_completed_button.setEnabled(confirmed_count > 0)

        query = self.search_input.text().strip().casefold()
        groups = {
            "active": [task for task in tasks if not task.completed],
            "confirmed": [task for task in tasks if task.completed and bool(task.completed_at)],
            "waiting": [task for task in tasks if task.completed and not task.completed_at and task.is_daily],
            "all": tasks,
        }
        labels = {
            "active": "No active tasks.",
            "confirmed": "No confirmed tasks yet. Completed tasks will appear here temporarily.",
            "waiting": "No daily tasks waiting for their reset.",
            "all": "No tasks yet. Add one to get started.",
        }
        for key, layout in self._tab_layouts.items():
            self._clear_layout(layout)
            visible = [
                task for task in groups[key]
                if not query or query in task.title.casefold() or query in task.category.casefold()
            ]
            visible.sort(key=lambda task: (
                task.completed,
                {"High": 0, "Medium": 1, "Low": 2}.get(task.priority, 1),
                task.due_date or "9999-12-31",
            ))
            if not visible:
                empty = QLabel(labels[key])
                empty.setObjectName("taskEmptyState")
                empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
                empty.setWordWrap(True)
                empty.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Expanding,
                )
                empty.setMinimumHeight(0)
                layout.insertWidget(0, empty, 1)
                continue
            for task in visible:
                self._add_task_card(layout, task)

    def _add_task(self) -> None:
        dialog = TaskEditorDialog(self._theme, parent=self, default_reset_time=str(self._service._settings.get("daily_task_reset_time", "06:00")) if self._service._settings else "06:00")
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._service.add(*dialog.values())

    def _edit_task(self, identifier: str) -> None:
        task = next((item for item in self._service.all() if item.identifier == identifier), None)
        if task is None:
            return
        dialog = TaskEditorDialog(self._theme, task, self, str(self._service._settings.get("daily_task_reset_time", "06:00")) if self._service._settings else "06:00")
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._service.update(identifier, *dialog.values())

    def _delete_task(self, identifier: str) -> None:
        answer = QMessageBox.question(self, "Delete task", "Delete this task permanently?")
        if answer == QMessageBox.StandardButton.Yes:
            self._service.remove(identifier)

    def _clear_completed(self) -> None:
        answer = QMessageBox.question(self, "Clear confirmed", "Remove all tasks currently in the Confirmed tab? Daily tasks waiting for reset will be kept.")
        if answer == QMessageBox.StandardButton.Yes:
            self._service.clear_completed()

    def _refresh_theme(self) -> None:
        self.refresh()
