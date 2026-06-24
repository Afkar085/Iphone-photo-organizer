"""Settings dialog: source folder and destination folder only."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from ..config import Settings


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self.setWindowTitle("Settings")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        form   = QFormLayout()

        self._source_edit = QLineEdit(settings.source_folder)
        form.addRow("Source Folder:", _browse_row(self, self._source_edit))

        hint = QLabel(
            "LocalSend → Settings → Save to folder → point it here."
        )
        hint.setStyleSheet("color: grey; font-size: 11px;")
        form.addRow("", hint)

        self._dest_edit = QLineEdit(settings.destination_folder)
        form.addRow("Destination Folder:", _browse_row(self, self._dest_edit))

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_save(self) -> None:
        self._settings.source_folder      = self._source_edit.text().strip()
        self._settings.destination_folder = self._dest_edit.text().strip()
        self.accept()


def _browse_row(parent: QDialog, line_edit: QLineEdit) -> QWidget:
    container = QWidget()
    row = QHBoxLayout(container)
    row.setContentsMargins(0, 0, 0, 0)
    btn = QPushButton("Browse\u2026")
    btn.clicked.connect(lambda: _browse_into(parent, line_edit))
    row.addWidget(line_edit)
    row.addWidget(btn)
    return container


def _browse_into(parent: QDialog, line_edit: QLineEdit) -> None:
    folder = QFileDialog.getExistingDirectory(parent, "Select Folder", line_edit.text())
    if folder:
        line_edit.setText(folder)
