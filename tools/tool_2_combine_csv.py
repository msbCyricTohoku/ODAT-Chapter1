# Developed by ODAT project
# Qt / PySide6 port of "Combine CSV files"
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

import os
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

from ui_theme import (
    PALETTE,
    TYPOGRAPHY,
)  # TYPOGRAPHY kept for compatibility, even if unused


class CSVCombinerApp(QWidget):
    """
    Combine multiple CSV files into a single CSV.

    Behaviour:
    - User selects one or more CSVs.
    - Selected files are shown in a list.
    - On "Combine & Save", we concatenate them row-wise
      using pandas.concat(ignore_index=True, sort=False).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.selected_files: List[str] = []
        self._build_ui()

    # --------------------------- UI construction --------------------------- #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 28)
        root.setSpacing(18)

        header = QLabel("Combine CSV files", self)
        header.setObjectName("ToolTitle")
        root.addWidget(header)

        description = QLabel(
            "Stack multiple CSV files into one combined dataset.\n"
            "Columns are aligned by name; missing columns become empty cells.",
            self,
        )
        description.setObjectName("ToolDescription")
        description.setWordWrap(True)
        root.addWidget(description)

        # Buttons row
        top_row = QHBoxLayout()
        top_row.setSpacing(10)
        root.addLayout(top_row)

        add_btn = QPushButton("Add CSV files", self)
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._on_add_files)
        top_row.addWidget(add_btn)

        clear_btn = QPushButton("Clear list", self)
        clear_btn.setObjectName("SecondaryButton")
        clear_btn.clicked.connect(self._on_clear_list)
        top_row.addWidget(clear_btn)

        combine_btn = QPushButton("Combine && Save", self)
        combine_btn.setObjectName("PrimaryButton")
        combine_btn.clicked.connect(self._on_combine_save)
        top_row.addWidget(combine_btn)

        top_row.addStretch(1)

        # File list
        list_label = QLabel("Selected files:", self)
        list_label.setObjectName("ToolSubtitle")
        root.addWidget(list_label)

        self.file_list = QListWidget(self)
        self.file_list.setSelectionMode(QListWidget.ExtendedSelection)
        root.addWidget(self.file_list, 1)

        # Status label
        self.status_label = QLabel("No files selected.", self)
        self.status_label.setObjectName("ToolStatusLabel")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

    # ------------------------------ Behaviour ------------------------------ #

    def _on_add_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select CSV file(s)",
            "",
            "CSV files (*.csv);;All files (*)",
        )
        if not paths:
            return

        added = 0
        for p in paths:
            if p not in self.selected_files:
                self.selected_files.append(p)
                item = QListWidgetItem(os.path.basename(p))
                item.setToolTip(p)
                self.file_list.addItem(item)
                added += 1

        if added:
            self.status_label.setText(
                f"Added {added} file(s). Total: {len(self.selected_files)}."
            )
        else:
            self.status_label.setText("No new files added (duplicates were ignored).")

    def _on_clear_list(self) -> None:
        self.selected_files.clear()
        self.file_list.clear()
        self.status_label.setText("File list cleared.")

    def _on_combine_save(self) -> None:
        if not self.selected_files:
            QMessageBox.warning(
                self,
                "No files",
                "Please add at least one CSV file to combine.",
            )
            return

        # Ask save path first
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Combined CSV",
            "combined.csv",
            "CSV files (*.csv);;All files (*)",
        )
        if not save_path:
            self.status_label.setText("Save cancelled.")
            return

        try:
            combined_df: pd.DataFrame | None = None

            for idx, path in enumerate(self.selected_files, start=1):
                df = pd.read_csv(path)

                if combined_df is None:
                    combined_df = df
                else:
                    # Row-wise concatenation, union of columns
                    combined_df = pd.concat(
                        [combined_df, df],
                        ignore_index=True,
                        sort=False,
                    )

            if combined_df is None:
                QMessageBox.warning(
                    self,
                    "No data",
                    "No data could be loaded from the selected files.",
                )
                return

            combined_df.to_csv(save_path, index=False)

            QMessageBox.information(
                self,
                "Success",
                f"Combined CSV saved to:\n{save_path}",
            )
            self.status_label.setText(
                f"Combined {len(self.selected_files)} file(s) into {os.path.basename(save_path)}."
            )

        except Exception as exc:  # pragma: no cover – safety net
            QMessageBox.critical(
                self,
                "Error",
                f"An error occurred while combining files:\n{exc}",
            )
            self.status_label.setText("Error while combining CSV files.")
