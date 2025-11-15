# Developed by ODAT project
# Qt / PySide6 port of "Match Keys" tool
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QFrame,
    QSizePolicy,
    QApplication,
)

from ui_theme import PALETTE, pulse  # pulse is optional, but nice for feedback


class CSVMatcherApp(QWidget):
    """
    Match keys between two CSV files located in the same directory.

    Workflow:
      1. User selects a directory containing CSV files.
      2. All *.csv files are listed in two file lists.
      3. User selects one CSV from each list and enters the column
         name in each file that contains keys.
      4. Tool loads both CSVs, extracts non-null key values,
         and reports the number of matching keys (set intersection).
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._directory: Optional[Path] = None
        self._csv_files: List[str] = []  # filenames only (no path)
        self._build_ui()
        self._apply_styles()

    # ----------------------------- UI setup ----------------------------- #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 28)
        root.setSpacing(18)

        # Header
        header_card = QFrame(self)
        header_card.setObjectName("HeaderCard")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(18, 16, 18, 16)
        header_layout.setSpacing(6)

        title = QLabel("Match keys between CSVs", header_card)
        title.setObjectName("TitleLabel")
        header_layout.addWidget(title)

        subtitle = QLabel(
            "Count shared identifiers between two CSV files by selecting a directory, "
            "choosing files, and matching column names.",
            header_card,
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        header_layout.addWidget(subtitle)

        root.addWidget(header_card)

        # Directory selection card
        dir_card = QFrame(self)
        dir_card.setObjectName("Card")
        dir_layout = QVBoxLayout(dir_card)
        dir_layout.setContentsMargins(18, 14, 18, 14)
        dir_layout.setSpacing(10)

        dir_label_title = QLabel("1 · Select directory containing CSV files", dir_card)
        dir_label_title.setObjectName("SectionLabel")
        dir_layout.addWidget(dir_label_title)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(10)
        dir_layout.addLayout(dir_row)

        self.dir_button = QPushButton("Select directory…", dir_card)
        self.dir_button.setObjectName("PrimaryButton")
        self.dir_button.clicked.connect(self._on_select_directory)
        dir_row.addWidget(self.dir_button, 0)

        self.dir_label = QLabel("No directory selected.", dir_card)
        self.dir_label.setObjectName("BodyLabel")
        self.dir_label.setWordWrap(True)
        dir_row.addWidget(self.dir_label, 1)

        hint = QLabel(
            "All files ending with .csv in the selected directory will be listed below.",
            dir_card,
        )
        hint.setObjectName("HintLabel")
        hint.setWordWrap(True)
        dir_layout.addWidget(hint)

        root.addWidget(dir_card)

        # File + column selection card
        files_card = QFrame(self)
        files_card.setObjectName("Card")
        files_layout = QVBoxLayout(files_card)
        files_layout.setContentsMargins(18, 16, 18, 16)
        files_layout.setSpacing(10)

        files_title = QLabel("2 · Choose CSV files and key columns", files_card)
        files_title.setObjectName("SectionLabel")
        files_layout.addWidget(files_title)

        # Two sections side by side
        two_cols = QHBoxLayout()
        two_cols.setSpacing(16)
        files_layout.addLayout(two_cols)

        # Left (File 1)
        left_frame = QFrame(files_card)
        left_frame.setObjectName("SubCard")
        left_layout = QVBoxLayout(left_frame)
        left_layout.setContentsMargins(12, 10, 12, 10)
        left_layout.setSpacing(6)

        left_title = QLabel("File A", left_frame)
        left_title.setObjectName("SubSectionLabel")
        left_layout.addWidget(left_title)

        self.list1 = QListWidget(left_frame)
        self.list1.setObjectName("FileList")
        self.list1.setSelectionMode(QListWidget.SingleSelection)
        self.list1.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        left_layout.addWidget(self.list1)

        col1_row = QHBoxLayout()
        col1_row.setSpacing(6)
        left_layout.addLayout(col1_row)

        col1_label = QLabel("Key column in File A:", left_frame)
        col1_label.setObjectName("BodyLabel")
        col1_row.addWidget(col1_label, 0)

        self.col1_edit = QLineEdit(left_frame)
        self.col1_edit.setPlaceholderText("e.g. Reference Key")
        col1_row.addWidget(self.col1_edit, 1)

        two_cols.addWidget(left_frame, 1)

        # Right (File 2)
        right_frame = QFrame(files_card)
        right_frame.setObjectName("SubCard")
        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(12, 10, 12, 10)
        right_layout.setSpacing(6)

        right_title = QLabel("File B", right_frame)
        right_title.setObjectName("SubSectionLabel")
        right_layout.addWidget(right_title)

        self.list2 = QListWidget(right_frame)
        self.list2.setObjectName("FileList")
        self.list2.setSelectionMode(QListWidget.SingleSelection)
        self.list2.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        right_layout.addWidget(self.list2)

        col2_row = QHBoxLayout()
        col2_row.setSpacing(6)
        right_layout.addLayout(col2_row)

        col2_label = QLabel("Key column in File B:", right_frame)
        col2_label.setObjectName("BodyLabel")
        col2_row.addWidget(col2_label, 0)

        self.col2_edit = QLineEdit(right_frame)
        self.col2_edit.setPlaceholderText("e.g. Reference Key")
        col2_row.addWidget(self.col2_edit, 1)

        two_cols.addWidget(right_frame, 1)

        root.addWidget(files_card, 1)

        # Action + result card
        action_card = QFrame(self)
        action_card.setObjectName("Card")
        action_layout = QVBoxLayout(action_card)
        action_layout.setContentsMargins(18, 16, 18, 16)
        action_layout.setSpacing(8)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)
        action_layout.addLayout(actions_row)

        self.run_button = QPushButton("Run match", action_card)
        self.run_button.setObjectName("PrimaryButton")
        self.run_button.clicked.connect(self._on_run_match)
        self.run_button.setEnabled(False)
        actions_row.addWidget(self.run_button, 0)

        about_button = QPushButton("About", action_card)
        about_button.setObjectName("SecondaryButton")
        about_button.clicked.connect(self._on_about)
        actions_row.addWidget(about_button, 0)

        actions_row.addStretch(1)

        self.result_label = QLabel("Number of matching keys: –", action_card)
        self.result_label.setObjectName("BodyLabel")
        action_layout.addWidget(self.result_label)

        self.status_label = QLabel("Waiting for directory selection…", action_card)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        action_layout.addWidget(self.status_label)

        root.addWidget(action_card)

        root.addStretch(1)

    def _apply_styles(self) -> None:
        accent = PALETTE.get("accent", "#4C7EF0")
        accent_dark = PALETTE.get("accent_dark", "#375FCC")
        accent_light = PALETTE.get("accent_light", "#7FA1FF")
        surface = PALETTE.get("surface", "#1F232C")
        surface_high = PALETTE.get("surface_highlight", "#232837")
        surface_alt = PALETTE.get("surface_alt", "#262C3D")
        text = PALETTE.get("text_primary", "#F5F7FF")
        text_muted = PALETTE.get("text_secondary", "#B9C1D9")
        divider = PALETTE.get("divider", "#2D3242")

        self.setStyleSheet(
            f"""
            QFrame#HeaderCard {{
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 {accent},
                    stop: 1 {surface_high}
                );
                border-radius: 14px;
            }}
            QFrame#Card {{
                background-color: {surface};
                border-radius: 12px;
                border: 1px solid {divider};
            }}
            QFrame#SubCard {{
                background-color: {surface_high};
                border-radius: 10px;
                border: 1px solid {divider};
            }}
            QLabel#TitleLabel {{
                color: {text};
                font-size: 18px;
                font-weight: 600;
            }}
            QLabel#SubtitleLabel {{
                color: {text_muted};
                font-size: 11px;
            }}
            QLabel#SectionLabel {{
                color: {text};
                font-size: 12px;
                font-weight: 600;
            }}
            QLabel#SubSectionLabel {{
                color: {accent_light};
                font-size: 11px;
                font-weight: 600;
            }}
            QLabel#BodyLabel {{
                color: {text};
                font-size: 11px;
            }}
            QLabel#HintLabel {{
                color: {text_muted};
                font-size: 10px;
            }}
            QLabel#StatusLabel {{
                color: {text_muted};
                font-size: 10px;
            }}
            QListWidget#FileList {{
                background-color: {surface_alt};
                border-radius: 6px;
                border: 1px solid {divider};
                padding: 4px;
            }}
            QListWidget#FileList::item {{
                padding: 4px 8px;
            }}
            QListWidget#FileList::item:selected {{
                background-color: {accent_dark};
                color: {text};
            }}
            QPushButton#PrimaryButton {{
                background-color: {accent};
                color: {text};
                border-radius: 8px;
                padding: 6px 16px;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#PrimaryButton:hover {{
                background-color: {accent_dark};
            }}
            QPushButton#PrimaryButton:disabled {{
                background-color: {divider};
                color: {text_muted};
            }}
            QPushButton#SecondaryButton {{
                background-color: {surface_alt};
                color: {text_muted};
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 10px;
                font-weight: 500;
            }}
            QPushButton#SecondaryButton:hover {{
                background-color: {surface_high};
                color: {text};
            }}
            QLineEdit {{
                background-color: {surface_high};
                border-radius: 6px;
                border: 1px solid {divider};
                padding: 4px 8px;
                color: {text};
            }}
            QLineEdit:focus {{
                border: 1px solid {accent_light};
            }}
        """
        )

    # ---------------------------- Behaviour ---------------------------- #

    def _set_status(self, text: str) -> None:
        self.status_label.setText(text)
        QApplication.processEvents()

    def _on_about(self) -> None:
        QMessageBox.information(
            self,
            "About · Match Keys",
            "Match Keys (Qt version)\n\n"
            "This tool counts how many unique key values are shared between two CSV files.\n"
            "Steps:\n"
            "  1. Select the directory containing your CSV files.\n"
            "  2. Choose one file for A and one for B.\n"
            "  3. Enter the column name that contains keys in each file.\n"
            "  4. Click 'Run match' to see how many keys overlap.",
        )

    def _on_select_directory(self) -> None:
        start_dir = str(self._directory) if self._directory else ""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "Select directory with CSV files",
            start_dir,
        )
        if not dir_path:
            self._set_status("Directory selection cancelled.")
            return

        self._directory = Path(dir_path)
        self.dir_label.setText(dir_path)

        # list all CSV files (case-insensitive)
        csv_files = [
            f.name
            for f in self._directory.iterdir()
            if f.is_file() and f.suffix.lower() == ".csv"
        ]
        self._csv_files = sorted(csv_files)

        self.list1.clear()
        self.list2.clear()

        for fname in self._csv_files:
            item1 = QListWidgetItem(fname)
            item2 = QListWidgetItem(fname)
            self.list1.addItem(item1)
            self.list2.addItem(item2)

        if not self._csv_files:
            self._set_status("No CSV files found in the selected directory.")
            self.run_button.setEnabled(False)
        else:
            self._set_status(
                f"Found {len(self._csv_files)} CSV file(s). Select File A and File B."
            )
            self.run_button.setEnabled(True)

    def _on_run_match(self) -> None:
        if not self._directory or not self._csv_files:
            QMessageBox.warning(
                self,
                "No directory",
                "Please select a directory with CSV files first.",
            )
            self._set_status("Please select a directory first.")
            return

        try:
            idx1 = self.list1.currentRow()
            idx2 = self.list2.currentRow()
        except Exception:
            idx1 = -1
            idx2 = -1

        if idx1 < 0 or idx2 < 0:
            QMessageBox.warning(
                self,
                "Selection error",
                "Please select one CSV file for File A and one for File B.",
            )
            self._set_status("Both File A and File B must be selected.")
            return

        file1_name = self._csv_files[idx1]
        file2_name = self._csv_files[idx2]

        col1 = self.col1_edit.text().strip()
        col2 = self.col2_edit.text().strip()

        if not col1 or not col2:
            QMessageBox.warning(
                self,
                "Input error",
                "Please enter key column names for both File A and File B.",
            )
            self._set_status("Please enter both key column names.")
            return

        file1_path = self._directory / file1_name
        file2_path = self._directory / file2_name

        # Load data
        try:
            df1 = pd.read_csv(file1_path, low_memory=False)
            df2 = pd.read_csv(file2_path, low_memory=False)
        except FileNotFoundError as e:
            QMessageBox.critical(
                self,
                "File error",
                f"{e}",
            )
            self._set_status("Error: one of the files could not be found.")
            return
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error loading files",
                f"An error occurred while loading the files:\n{e}",
            )
            self._set_status("Error while loading files.")
            return

        # Column existence checks
        if col1 not in df1.columns:
            QMessageBox.critical(
                self,
                "Column error",
                f"Column '{col1}' not found in '{file1_name}'.",
            )
            self._set_status("Column not found in File A.")
            return

        if col2 not in df2.columns:
            QMessageBox.critical(
                self,
                "Column error",
                f"Column '{col2}' not found in '{file2_name}'.",
            )
            self._set_status("Column not found in File B.")
            return

        # Compute matching keys
        self._set_status("Computing matching keys…")

        keys1 = set(df1[col1].dropna().astype(str))
        keys2 = set(df2[col2].dropna().astype(str))

        match_count = len(keys1.intersection(keys2))

        self.result_label.setText(f"Number of matching keys: {match_count}")
        self._set_status("Match complete.")

        # Small visual pulse for result label
        pulse(
            self.result_label,
            color_from=PALETTE.get("text_secondary", "#B9C1D9"),
            color_to=PALETTE.get("success", "#6DD5A5"),
        )


# Standalone test
if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)
    w = CSVMatcherApp()
    w.resize(900, 600)
    w.show()
    sys.exit(app.exec())
