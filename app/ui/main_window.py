"""Main window: three states — idle, importing, done.

idle      → shows source/destination paths and an Import button.
importing → shows a progress bar and current filename; Import is disabled.
done      → hides progress, shows the import summary table; offers
            Import Again or Close.
"""
from __future__ import annotations

import logging

from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QProgressBar,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget, QMainWindow,
    QMessageBox,
)

from ..config import Settings
from ..constants import APP_NAME, APP_VERSION
from ..importer import ImportRunner, ImportSummary
from .settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings, logger: logging.Logger):
        super().__init__()
        self._settings = settings
        self._logger   = logger

        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.setFixedWidth(480)

        self._build_ui()
        self._build_worker()
        self._show_idle()

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        root = QWidget()
        self._root_layout = QVBoxLayout(root)
        self._root_layout.setSpacing(12)
        self._root_layout.setContentsMargins(20, 20, 20, 20)
        self.setCentralWidget(root)

        # ---- header
        title = QLabel(APP_NAME)
        title.setFont(_bold_font(15))
        self._root_layout.addWidget(title)
        self._root_layout.addWidget(_h_line())

        # ---- path info
        path_form = QVBoxLayout()
        self._source_label = QLabel()
        self._dest_label   = QLabel()
        for lbl in (self._source_label, self._dest_label):
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: #555;")
            path_form.addWidget(lbl)
        self._root_layout.addLayout(path_form)
        self._root_layout.addWidget(_h_line())

        # ---- progress panel (visible only while importing)
        self._progress_panel = QWidget()
        prog_layout = QVBoxLayout(self._progress_panel)
        prog_layout.setContentsMargins(0, 0, 0, 0)
        prog_layout.setSpacing(6)

        self._progress_label = QLabel("Starting\u2026")
        self._progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._progress_bar   = QProgressBar()
        self._progress_bar.setTextVisible(True)
        self._file_label     = QLabel()
        self._file_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._file_label.setStyleSheet("color: #777; font-size: 11px;")
        self._file_label.setWordWrap(True)
        prog_layout.addWidget(self._progress_label)
        prog_layout.addWidget(self._progress_bar)
        prog_layout.addWidget(self._file_label)
        self._root_layout.addWidget(self._progress_panel)

        # ---- summary panel (visible only after import)
        self._summary_panel = QWidget()
        sum_layout = QVBoxLayout(self._summary_panel)
        sum_layout.setContentsMargins(0, 0, 0, 0)
        sum_layout.setSpacing(4)
        sum_lbl = QLabel("Import Summary")
        sum_lbl.setFont(_bold_font(12))
        sum_layout.addWidget(sum_lbl)

        self._sum_photos   = _summary_row(sum_layout, "\U0001f5bc  Photos imported")
        self._sum_videos   = _summary_row(sum_layout, "\U0001f3a5  Videos imported")
        self._sum_folders  = _summary_row(sum_layout, "\U0001f4c2  Folders created")
        self._sum_skipped  = _summary_row(sum_layout, "\u23e9  Files skipped")
        self._sum_errors   = _summary_row(sum_layout, "\u26a0\ufe0f  Errors")
        self._root_layout.addWidget(self._summary_panel)

        # ---- buttons
        self._root_layout.addStretch(1)
        self._root_layout.addWidget(_h_line())
        btn_row = QHBoxLayout()

        self._settings_btn = QPushButton("Settings")
        self._settings_btn.clicked.connect(self._open_settings)
        btn_row.addWidget(self._settings_btn)

        btn_row.addStretch(1)

        self._import_btn = QPushButton("Import")
        self._import_btn.setFixedWidth(110)
        self._import_btn.setFont(_bold_font(11))
        self._import_btn.clicked.connect(self._on_import)
        btn_row.addWidget(self._import_btn)

        self._close_btn = QPushButton("Close")
        self._close_btn.clicked.connect(self.close)
        btn_row.addWidget(self._close_btn)

        self._root_layout.addLayout(btn_row)

    # ---------------------------------------------------------------- worker

    def _build_worker(self) -> None:
        self._thread  = QThread()
        self._runner  = ImportRunner(self._settings, self._logger)
        self._runner.moveToThread(self._thread)

        self._runner.progress.connect(self._on_progress)
        self._runner.finished.connect(self._on_finished)
        self._runner.start_error.connect(self._on_start_error)

        self._thread.start()

    # ---------------------------------------------------------------- states

    def _show_idle(self) -> None:
        self._update_path_labels()
        self._progress_panel.setVisible(False)
        self._summary_panel.setVisible(False)
        self._import_btn.setEnabled(True)
        self._import_btn.setText("Import")
        self.adjustSize()

    def _show_importing(self) -> None:
        self._progress_bar.setValue(0)
        self._progress_bar.setMaximum(0)   # indeterminate until first progress signal
        self._progress_label.setText("Scanning\u2026")
        self._file_label.setText("")
        self._progress_panel.setVisible(True)
        self._summary_panel.setVisible(False)
        self._import_btn.setEnabled(False)
        self._import_btn.setText("Importing\u2026")
        self.adjustSize()

    def _show_summary(self, summary: ImportSummary) -> None:
        self._sum_photos.setText(str(summary.photos))
        self._sum_videos.setText(str(summary.videos))
        self._sum_folders.setText(str(summary.folders_created))
        self._sum_skipped.setText(str(summary.skipped))
        self._sum_errors.setText(str(summary.errors))

        self._progress_panel.setVisible(False)
        self._summary_panel.setVisible(True)
        self._import_btn.setEnabled(True)
        self._import_btn.setText("Import Again")

        if summary.error_details:
            detail = "\n".join(summary.error_details[:10])
            if len(summary.error_details) > 10:
                detail += f"\n\u2026 and {len(summary.error_details) - 10} more."
            QMessageBox.warning(self, "Import errors", detail)

        self.adjustSize()

    # ----------------------------------------------------------------- slots

    def _on_import(self) -> None:
        self._show_importing()
        self._runner.request_run()

    def _on_progress(self, done: int, total: int, filename: str) -> None:
        if self._progress_bar.maximum() == 0:
            self._progress_bar.setMaximum(total)
        self._progress_bar.setValue(done)
        self._progress_label.setText(f"Importing file {done} of {total}")
        self._file_label.setText(filename)

    def _on_finished(self, summary: ImportSummary) -> None:
        self._show_summary(summary)

    def _on_start_error(self, message: str) -> None:
        QMessageBox.critical(self, "Cannot start import", message)
        self._show_idle()

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self._settings, self)
        if dlg.exec():
            self._settings.save()
            self._show_idle()

    def _update_path_labels(self) -> None:
        self._source_label.setText(
            f"\U0001f4f2  Source:       {self._settings.source_folder}"
        )
        self._dest_label.setText(
            f"\U0001f4be  Destination:  {self._settings.destination_folder}"
        )

    # -------------------------------------------------------------- lifecycle

    def closeEvent(self, event) -> None:
        self._thread.quit()
        self._thread.wait(3000)
        event.accept()


# ------------------------------------------------------------------ helpers

def _bold_font(size: int) -> QFont:
    f = QFont()
    f.setPointSize(size)
    f.setBold(True)
    return f


def _h_line() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setFrameShadow(QFrame.Shadow.Sunken)
    return line


def _summary_row(parent_layout: QVBoxLayout, label: str) -> QLabel:
    """Adds a label:value row to parent_layout; returns the value QLabel."""
    row = QHBoxLayout()
    lbl = QLabel(label)
    lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    val = QLabel("—")
    val.setFont(_bold_font(11))
    val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    row.addWidget(lbl)
    row.addWidget(val)
    parent_layout.addLayout(row)
    return val
