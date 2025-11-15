# tools/tool_9_clean_all_zeros.py
# Developed by ODAT project – Qt/PySide6 port
# Please see https://odat.info and https://github.com/ODAT-Project

from __future__ import annotations

import os
import pandas as pd
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
)
from PySide6.QtCore import Qt


class App(QWidget):
    """
    Qt version of 'Clean columns with all zeros'.

    - User picks a CSV
    - We drop any column where ALL data rows are zero
    - Then we ask where to save the cleaned CSV
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    # --------------------------- UI construction --------------------------- #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 28)
        root.setSpacing(18)

        # Header
        title = QLabel("Clean columns with all zeros")
        title.setObjectName("ToolTitle")  # let your global QSS style this
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        root.addWidget(title)

        subtitle = QLabel(
            "Remove columns where every value is zero so you can focus on "
            "meaningful signals in your dataset."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("ToolSubtitle")
        root.addWidget(subtitle)

        # Buttons row
        button_row = QHBoxLayout()
        button_row.setSpacing(12)
        root.addLayout(button_row)

        select_btn = QPushButton("Select CSV file")
        select_btn.clicked.connect(self._on_select_file)
        select_btn.setObjectName("PrimaryButton")
        button_row.addWidget(select_btn)

        about_btn = QPushButton("About")
        about_btn.clicked.connect(self._show_about)
        about_btn.setObjectName("SecondaryButton")
        button_row.addWidget(about_btn)

        button_row.addStretch(1)

        # Status label at bottom
        self.status_label = QLabel("No file selected yet.")
        self.status_label.setObjectName("ToolStatusLabel")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        root.addStretch(1)

    # ------------------------------ Behaviour ------------------------------ #

    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            "About",
            "CSV Column Zero Filter (Qt version)\n\n"
            "This tool removes columns from a CSV file where all data rows are 0.\n"
            "Developed by the ODAT project.",
        )

    def _on_select_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a CSV file",
            "",
            "CSV files (*.csv);;All files (*)",
        )
        if not path:
            return

        self.status_label.setText(f"Selected: {os.path.basename(path)}")
        self._process_file(path)

    def _process_file(self, file_path: str) -> None:
        try:
            df = pd.read_csv(file_path)

            if df.empty:
                QMessageBox.warning(
                    self,
                    "Empty file",
                    "The selected CSV appears to be empty.",
                )
                return

            # Drop columns where *all* data rows (ignoring header) are zero
            # Assuming first row is data (no header row in df itself)
            numeric_part = df.iloc[1:] if len(df) > 1 else df
            mask_keep = ~numeric_part.eq(0).all(axis=0)
            filtered_df = df.loc[:, mask_keep]

            dropped = [col for col, keep in zip(df.columns, mask_keep) if not keep]
            dropped_text = ", ".join(dropped) if dropped else "None"

            save_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save filtered CSV file",
                os.path.splitext(file_path)[0] + "_no_all_zero_cols.csv",
                "CSV files (*.csv);;All files (*)",
            )
            if not save_path:
                QMessageBox.information(
                    self,
                    "Save cancelled",
                    "No file was saved.",
                )
                return

            filtered_df.to_csv(save_path, index=False)

            QMessageBox.information(
                self,
                "Success",
                f"Filtered CSV saved to:\n{save_path}\n\n"
                f"Dropped columns (all zeros):\n{dropped_text}",
            )
            self.status_label.setText(
                f"Saved cleaned file: {os.path.basename(save_path)}"
            )

        except Exception as exc:  # pragma: no cover - safety net
            QMessageBox.critical(
                self,
                "Error",
                f"An error occurred while processing the file:\n{exc}",
            )
            self.status_label.setText("Error while processing the CSV.")
