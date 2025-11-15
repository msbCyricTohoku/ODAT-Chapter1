# Developed by ODAT project
# Qt / PySide6 port of "Remove duplicate rows"
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

from pathlib import Path
from typing import List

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
)

from ui_theme import PALETTE, pulse  # Qt version of pulse


class RemoveDuplicatesApp(QWidget):
    """
    Remove duplicate rows from a CSV file.

    Behaviour:
      1. User selects a CSV.
      2. Tool loads the header row and populates a list of columns.
      3. User may select one or more columns in the list:
         - If columns are selected: drop duplicates using them as subset.
         - If none selected: drop duplicates across all columns.
      4. User saves the cleaned CSV to a new file.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.selected_file: Path | None = None
        self.available_columns: List[str] = []
        self._build_ui()

    # --------------------------- UI construction --------------------------- #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 28)
        root.setSpacing(18)

        # Header
        title = QLabel("Remove duplicate rows", self)
        title.setObjectName("ToolTitle")
        root.addWidget(title)

        subtitle = QLabel(
            "Drop duplicate rows from a CSV. Optionally choose one or more "
            "columns to define duplicates, or leave the list empty to compare "
            "entire rows.",
            self,
        )
        subtitle.setObjectName("ToolDescription")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        # --- Step 1: Select CSV ---

        step1_label = QLabel("Step 1 · Choose your CSV", self)
        step1_label.setObjectName("ToolSubtitle")
        root.addWidget(step1_label)

        file_row = QHBoxLayout()
        file_row.setSpacing(10)
        root.addLayout(file_row)

        select_btn = QPushButton("Select CSV file", self)
        select_btn.setObjectName("PrimaryButton")
        select_btn.clicked.connect(self._on_select_file)
        file_row.addWidget(select_btn)

        self.file_status_label = QLabel("No file selected.", self)
        self.file_status_label.setWordWrap(True)
        file_row.addWidget(self.file_status_label, 1)

        # --- Step 2: Choose columns (optional) ---

        step2_label = QLabel(
            "Step 2 · Select columns that define duplicates (optional)", self
        )
        step2_label.setObjectName("ToolSubtitle")
        root.addWidget(step2_label)

        hint = QLabel(
            "If you select columns, duplicates are checked using those columns only.\n"
            "If you select nothing, duplicates are checked across all columns.",
            self,
        )
        hint.setStyleSheet(f"color: {PALETTE['text_secondary']}; font-size: 10px;")
        hint.setWordWrap(True)
        root.addWidget(hint)

        self.columns_list = QListWidget(self)
        self.columns_list.setSelectionMode(QListWidget.MultiSelection)
        root.addWidget(self.columns_list, 1)

        # --- Step 3: Run dedupe ---

        step3_row = QHBoxLayout()
        step3_row.setSpacing(10)
        root.addLayout(step3_row)

        dedupe_btn = QPushButton("Remove duplicates && save", self)
        dedupe_btn.setObjectName("PrimaryButton")
        dedupe_btn.clicked.connect(self._on_remove_duplicates)
        step3_row.addWidget(dedupe_btn)

        about_btn = QPushButton("About", self)
        about_btn.setObjectName("SecondaryButton")
        about_btn.clicked.connect(self._show_about)
        step3_row.addWidget(about_btn)

        step3_row.addStretch(1)

        # Status label
        self.outcome_label = QLabel("Awaiting file selection.", self)
        self.outcome_label.setObjectName("ToolStatusLabel")
        self.outcome_label.setWordWrap(True)
        root.addWidget(self.outcome_label)

    # ------------------------------ Behaviour ------------------------------ #

    def _on_select_file(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Select a CSV file",
            "",
            "CSV files (*.csv);;All files (*)",
        )
        if not path_str:
            return

        path = Path(path_str)
        self.selected_file = path

        try:
            # Read only header row to get columns
            df_head = pd.read_csv(path, nrows=0)
            self.available_columns = list(df_head.columns)
        except Exception as exc:  # pragma: no cover – safety net
            QMessageBox.critical(
                self,
                "Error",
                f"Unable to read the CSV header:\n{path.name}\n\n{exc}",
            )
            self.file_status_label.setText("Failed to read columns from CSV.")
            self.available_columns = []
            self.columns_list.clear()
            return

        self.file_status_label.setText(f"Selected: {path.name}")
        self._populate_columns_list()
        self.outcome_label.setText(
            "File loaded. Select columns that should define duplicates, "
            "or leave the list empty to compare full rows."
        )

    def _populate_columns_list(self) -> None:
        self.columns_list.clear()
        for col in self.available_columns:
            item = QListWidgetItem(col)
            self.columns_list.addItem(item)

    def _on_remove_duplicates(self) -> None:
        if not self.selected_file:
            QMessageBox.warning(
                self,
                "No file selected",
                "Please select a CSV file before removing duplicates.",
            )
            self.outcome_label.setText(
                "Select a CSV to begin the duplicate removal workflow."
            )
            return

        # Determine subset of columns based on user selection
        selected_items = self.columns_list.selectedItems()
        subset_cols = [item.text() for item in selected_items]

        try:
            df = pd.read_csv(self.selected_file)
        except Exception as exc:  # pragma: no cover
            QMessageBox.critical(
                self,
                "Error",
                f"Unable to read the CSV:\n{self.selected_file.name}\n\n{exc}",
            )
            self.outcome_label.setText("Could not open the CSV for processing.")
            return

        before_rows = len(df)
        if subset_cols:
            deduped = df.drop_duplicates(subset=subset_cols, keep="first")
        else:
            deduped = df.drop_duplicates(keep="first")

        after_rows = len(deduped)
        removed = before_rows - after_rows

        # Ask for save path
        default_name = f"{self.selected_file.stem}_dedup.csv"
        default_dir = str(self.selected_file.parent)
        save_path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Save cleaned CSV",
            str(Path(default_dir) / default_name),
            "CSV files (*.csv);;All files (*)",
        )
        if not save_path_str:
            self.outcome_label.setText("Save cancelled; no file written.")
            return

        try:
            deduped.to_csv(save_path_str, index=False)
        except Exception as exc:  # pragma: no cover
            QMessageBox.critical(
                self,
                "Error",
                f"Could not write the cleaned CSV to disk:\n{exc}",
            )
            self.outcome_label.setText("Could not write the cleaned CSV to disk.")
            return

        if subset_cols:
            summary = ", ".join(subset_cols)
            detail = (
                f"Removed {removed} duplicate row(s) out of {before_rows}, "
                f"based on columns: {summary}."
            )
        else:
            detail = (
                f"Removed {removed} duplicate row(s) out of {before_rows}, "
                "based on all columns."
            )

        QMessageBox.information(
            self,
            "Success",
            f"Cleaned CSV saved to:\n{save_path_str}\n\n{detail}",
        )
        self.outcome_label.setText(f"Success! {detail}")

        # Small visual pulse using ui_theme.pulse
        pulse(
            self.outcome_label,
            color_from=PALETTE["text_secondary"],
            color_to=PALETTE["success"],
        )

    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            "About",
            "Remove Duplicates (Qt version)\n\n"
            "Select a CSV file, optionally choose columns that define duplicates, "
            "and save a cleaned dataset with duplicate rows removed.",
        )
