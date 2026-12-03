"""Timer: category, optional description, running clock and Start / Pause / Stop."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from dappp.app.controller import AppController
from dappp.core.session_service import SessionError
from dappp.core.timeutils import format_clock
from dappp.ui import theme


class TimerWidget(QWidget):
    def __init__(self, controller: AppController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self._categories_signature: list | None = None
        self._was_running = False

        self.category_combo = QComboBox()
        self.category_combo.setToolTip("Category of the work")
        self.description_edit = QLineEdit()
        self.description_edit.setPlaceholderText("What are you working on? (optional)")
        self.description_edit.setClearButtonEnabled(True)

        self.clock_label = QLabel("0:00")
        self.clock_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.clock_label.setFont(theme.scaled_font(self.font(), 2.6, bold=True))
        self.state_label = theme.muted_label("Not running")
        self.state_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.start_button = QPushButton("Start")
        self.start_button.setDefault(True)
        self.pause_button = QPushButton("Pause")
        self.stop_button = QPushButton("Stop")

        buttons = QHBoxLayout()
        for button in (self.start_button, self.pause_button, self.stop_button):
            button.setMinimumHeight(30)
            buttons.addWidget(button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        top.addWidget(self.category_combo, 1)
        layout.addLayout(top)
        layout.addWidget(self.description_edit)
        layout.addWidget(self.clock_label)
        layout.addWidget(self.state_label)
        layout.addLayout(buttons)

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
        """Update buttons and texts for the current timer state."""
        session = self.controller.sessions.current()
        running = session is not None
        paused = bool(session and session.is_paused)

        self.start_button.setEnabled(not running)
        self.pause_button.setEnabled(running)
        self.stop_button.setEnabled(running)
        self.pause_button.setText("Resume" if paused else "Pause")

        if running:
            self.state_label.setText("Paused" if paused else "Running")
            if not self.description_edit.hasFocus():
                self.description_edit.setText(session.description)
            index = self.category_combo.findData(session.category_id)
            if index >= 0 and index != self.category_combo.currentIndex():
                self.category_combo.blockSignals(True)
                self.category_combo.setCurrentIndex(index)
                self.category_combo.blockSignals(False)
        else:
            self.state_label.setText("Not running")
            if self._was_running:
                self.description_edit.clear()  # ready for the next session
        self._was_running = running
        self._update_clock()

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
