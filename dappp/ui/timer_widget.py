"""Timer card: category, optional description, running clock and Start / Pause / Stop."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_clock
from dappp.ui import icons, theme
from dappp.ui.components import Card, Icon, button
from dappp.ui.style import notifier

M = theme.MARGIN


class TimerWidget(Card):
    def __init__(self, controller: AppController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self._categories_signature: list | None = None
        self._was_running = False

        # --- category row
        self.category_combo = QComboBox()
        self.category_combo.setToolTip("Category of the work")
        self.category_combo.setIconSize(QSize(12, 12))
        self.category_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        category_row = QWidget()
        category_layout = QHBoxLayout(category_row)
        category_layout.setContentsMargins(M, 0, M - 4, 0)
        category_layout.addWidget(self.category_combo)

        # --- description row
        self.description_edit = QLineEdit()
        self.description_edit.setProperty("inline", True)
        self.description_edit.setPlaceholderText("What are you working on?")
        self.description_edit.setClearButtonEnabled(True)
        description_row = QWidget()
        description_layout = QHBoxLayout(description_row)
        description_layout.setContentsMargins(M, 0, M - 4, 0)
        description_layout.addWidget(self.description_edit)

        # --- clock and buttons
        self.clock_label = theme.text_label("0:00", "display")
        self.clock_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.clock_label.setFont(theme.font("body", tabular=True))
        self.state_label = theme.text_label("Not running", "subhead", "secondary")
        self.recording_dot = Icon("dot", "red", 8, 0)
        state_row = QHBoxLayout()
        state_row.setSpacing(6)
        state_row.addStretch()
        state_row.addWidget(self.recording_dot, 0, Qt.AlignmentFlag.AlignVCenter)
        state_row.addWidget(self.state_label)
        state_row.addStretch()

        self.start_button = button("Start", "filled")
        self.start_button.setDefault(True)
        self.pause_button = button("Pause", "gray")
        self.stop_button = button("Stop", "destructive")
        for widget in (self.start_button, self.pause_button, self.stop_button):
            widget.setIconSize(QSize(16, 16))

        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        buttons.addWidget(self.start_button)
        buttons.addWidget(self.pause_button)
        buttons.addWidget(self.stop_button)

        clock_box = QVBoxLayout()
        clock_box.setContentsMargins(M, 20, M, M)
        clock_box.setSpacing(0)
        clock_box.addWidget(self.clock_label)
        clock_box.addLayout(state_row)
        clock_box.addSpacing(20)
        clock_box.addLayout(buttons)
        clock_holder = QWidget()
        clock_holder.setLayout(clock_box)

        self.add(category_row)
        self.add(description_row)
        self.add(clock_holder, None)

        self.start_button.clicked.connect(self._on_start)
        self.pause_button.clicked.connect(self._run(controller.toggle_pause))
        self.stop_button.clicked.connect(self._run(controller.stop_session))
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        self.description_edit.textChanged.connect(self._on_description_typed)
        self.description_edit.editingFinished.connect(self._on_description_finished)
        self.description_edit.returnPressed.connect(self._on_return)

        controller.tick.connect(self._update_clock)
        controller.session_changed.connect(self.refresh)
        controller.data_changed.connect(self.reload_categories)
        notifier.changed.connect(self._update_icons)

        self.reload_categories()
        self.refresh()

    # ------------------------------------------------------------ refresh

    def reload_categories(self) -> None:
        """Fill the combo box with active categories, keeping the selection."""
        categories = self.controller.categories()
        signature = [(c.id, c.name, c.color, c.is_productive) for c in categories]
        if signature == self._categories_signature:
            return  # nothing changed, do not disturb an open drop-down
        self._categories_signature = signature

        running = self.controller.sessions.current()
        wanted_id = running.category_id if running else self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        for category in categories:
            label = category.name if category.is_productive else f"{category.name} (unproductive)"
            self.category_combo.addItem(theme.color_icon(category.color), label, category.id)
        index = self.category_combo.findData(wanted_id)
        self.category_combo.setCurrentIndex(max(0, index))
        self.category_combo.blockSignals(False)
        self.controller.selected_category_id = self.category_combo.currentData()

    def refresh(self) -> None:
        """Show the buttons that make sense in the current timer state."""
        session = self.controller.sessions.current()
        running = session is not None
        paused = bool(session and session.is_paused)

        self.start_button.setVisible(not running)
        self.pause_button.setVisible(running)
        self.stop_button.setVisible(running)
        # kept for callers that check enabled state
        self.start_button.setEnabled(not running)
        self.pause_button.setEnabled(running)
        self.stop_button.setEnabled(running)
        self.pause_button.setText("Resume" if paused else "Pause")

        self.recording_dot.setVisible(running and not paused)
        if running:
            self.state_label.setText("Paused" if paused else "Recording")
            self.state_label.setProperty("tone", "secondary")
            if not self.description_edit.hasFocus():
                self.description_edit.setText(session.description)
            index = self.category_combo.findData(session.category_id)
            if index >= 0 and index != self.category_combo.currentIndex():
                self.category_combo.blockSignals(True)
                self.category_combo.setCurrentIndex(index)
                self.category_combo.blockSignals(False)
        else:
            self.state_label.setText("Ready when you are")
            self.state_label.setProperty("tone", "secondary")
            if self._was_running:
                self.description_edit.clear()  # ready for the next session
        self.state_label.style().unpolish(self.state_label)
        self.state_label.style().polish(self.state_label)
        self._was_running = running
        self._update_icons()
        self._update_clock()

    def _update_icons(self) -> None:
        c = theme.colors()
        paused = self.controller.is_paused() if self.controller.is_running() else False
        self.start_button.setIcon(icons.icon("play", c.on_accent, 16))
        self.pause_button.setIcon(icons.icon("play" if paused else "pause", c.accent, 16))
        self.stop_button.setIcon(icons.icon("stop", c.red, 16))

    def _update_clock(self) -> None:
        self.clock_label.setText(format_clock(self.controller.sessions.elapsed_seconds()))

    # ------------------------------------------------------------ actions

    def _run(self, action):
        """Wrap an action so rule errors are shown in a message box."""

        def handler():
            try:
                action()
            except SessionError as error:
                QMessageBox.warning(self, "DAPPP", str(error))

        return handler

    def _on_start(self) -> None:
        self.controller.selected_category_id = self.category_combo.currentData()
        self.controller.pending_description = self.description_edit.text()
        self._run(self.controller.start_session)()

    def _on_return(self) -> None:
        if not self.controller.is_running():
            self._on_start()

    def _on_category_changed(self) -> None:
        self.controller.selected_category_id = self.category_combo.currentData()
        if self.controller.is_running():
            self.controller.update_running_session(
                self.category_combo.currentData(), self.description_edit.text()
            )

    def _on_description_typed(self, text: str) -> None:
        self.controller.pending_description = text

    def _on_description_finished(self) -> None:
        session = self.controller.sessions.current()
        if session and session.description != self.description_edit.text().strip():
            self.controller.update_running_session(
                self.category_combo.currentData(), self.description_edit.text()
            )
