# tool_4_drop_columns_qt.py
# Developed by ODAT project
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

import os
from pathlib import Path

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
    QAbstractItemView,
    QFrame,
    QSizePolicy,
)

from ui_theme import PALETTE  # re-use your existing palette


class DropColumnsTool(QWidget):
    """
    Qt/PySide6 version of the 'Drop Columns' tool.

    Workflow:
      1. Select a CSV file.
      2. Preview all column names in a multi-select list.
      3. Choose columns to drop and save a new CSV.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.selected_file: Path | None = None
        self.columns: list[str] = []

        self._build_ui()
        self._apply_styles()

    # ------------------------------ UI --------------------------------- #

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(24, 24, 24, 24)
        root_layout.setSpacing(18)

        # --- Header card ---
        header_card = QFrame(self)
        header_card.setObjectName("HeaderCard")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(18, 14, 18, 16)
        header_layout.setSpacing(6)

        title_label = QLabel("Drop columns", header_card)
        title_label.setObjectName("TitleLabel")

        subtitle_label = QLabel(
            "Remove unnecessary columns from a CSV after previewing the header names.",
            header_card,
        )
        subtitle_label.setWordWrap(True)
        subtitle_label.setObjectName("SubtitleLabel")

        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)
        root_layout.addWidget(header_card)

        # --- File selection card ---
        file_card = QFrame(self)
        file_card.setObjectName("Card")
        file_layout = QVBoxLayout(file_card)
        file_layout.setContentsMargins(18, 14, 18, 14)
        file_layout.setSpacing(10)

        file_row = QHBoxLayout()
        file_row.setSpacing(12)

        self.select_file_btn = QPushButton("Select CSV file", file_card)
        self.select_file_btn.clicked.connect(self.select_file)

        self.file_label = QLabel("No file selected.", file_card)
        self.file_label.setObjectName("SecondaryLabel")
        self.file_label.setTextInteractionFlags(Qt.TextSelectableByMouse)

        file_row.addWidget(self.select_file_btn, 0)
        file_row.addWidget(self.file_label, 1)

        file_layout.addLayout(file_row)

        helper_label = QLabel(
            "The workspace automatically detects column headers so you can target "
            "exactly which ones to drop from the dataset.",
            file_card,
        )
        helper_label.setWordWrap(True)
        helper_label.setObjectName("CaptionLabel")
        file_layout.addWidget(helper_label)

        root_layout.addWidget(file_card)

        # --- Columns card ---
        columns_card = QFrame(self)
        columns_card.setObjectName("Card")
        columns_layout = QVBoxLayout(columns_card)
        columns_layout.setContentsMargins(18, 14, 18, 16)
        columns_layout.setSpacing(10)

        columns_title = QLabel("Step 2 · Columns to drop", columns_card)
        columns_title.setObjectName("AccentLabel")

        self.columns_list = QListWidget(columns_card)
        self.columns_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self.columns_list.setObjectName("ColumnsList")
        self.columns_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        hint_label = QLabel(
            "Select one or more columns to remove from the CSV. "
            "Hold Ctrl (Cmd on macOS) to select multiple columns.",
            columns_card,
        )
        hint_label.setWordWrap(True)
        hint_label.setObjectName("CaptionLabel")

        columns_layout.addWidget(columns_title)
        columns_layout.addWidget(self.columns_list)
        columns_layout.addWidget(hint_label)

        root_layout.addWidget(columns_card, 1)

        # --- Actions + status ---
        actions_row = QHBoxLayout()
        actions_row.setContentsMargins(4, 4, 4, 0)
        actions_row.setSpacing(12)

        self.drop_btn = QPushButton("Drop selected columns and save")
        self.drop_btn.clicked.connect(self.drop_selected_columns)
        self.drop_btn.setEnabled(False)

        self.about_btn = QPushButton("About")
        self.about_btn.clicked.connect(self.show_about)

        self.status_label = QLabel("Ready.", self)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setTextInteractionFlags(Qt.TextSelectableByMouse)

        actions_row.addWidget(self.drop_btn, 0)
        actions_row.addWidget(self.about_btn, 0)
        actions_row.addStretch(1)
        actions_row.addWidget(self.status_label, 0, Qt.AlignRight)

        root_layout.addLayout(actions_row)

    def _apply_styles(self) -> None:
        """
        Apply a simple, futuristic style that matches the ODAT palette.
        Assumes the main window already has a dark theme.
        """
        surface = PALETTE.get("surface", "#1F232C")
        surface_high = PALETTE.get("surface_highlight", "#232837")
        sidebar_bg = PALETTE.get("sidebar_bg", "#171A21")
        accent = PALETTE.get("accent", "#4C7EF0")
        accent_light = PALETTE.get("accent_light", "#7FA1FF")
        text_primary = PALETTE.get("text_primary", "#F5F7FF")
        text_secondary = PALETTE.get("text_secondary", "#B9C1D9")
        divider = PALETTE.get("divider", "#2D3242")
        shadow = PALETTE.get("shadow", "#0C0D11")

        self.setStyleSheet(
            f"""
            QWidget {{
                background-color: {surface};
                color: {text_primary};
                font-family: "Segoe UI", "Noto Sans", sans-serif;
                font-size: 11pt;
            }}

            QFrame#HeaderCard {{
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {accent},
                    stop:1 {surface_high}
                );
                border-radius: 12px;
                border: 1px solid {divider};
            }}

            QFrame#Card {{
                background-color: {surface_high};
                border-radius: 10px;
                border: 1px solid {divider};
            }}

            QLabel#TitleLabel {{
                font-size: 17pt;
                font-weight: 600;
            }}

            QLabel#SubtitleLabel {{
                font-size: 11pt;
                color: {text_secondary};
            }}

            QLabel#SecondaryLabel {{
                font-size: 10pt;
                color: {text_secondary};
            }}

            QLabel#CaptionLabel {{
                font-size: 9pt;
                color: {text_secondary};
            }}

            QLabel#AccentLabel {{
                font-size: 11pt;
                font-weight: 600;
                color: {accent_light};
            }}

            QLabel#StatusLabel {{
                font-size: 9pt;
                color: {text_secondary};
            }}

            QListWidget#ColumnsList {{
                background-color: {sidebar_bg};
                border-radius: 6px;
                border: 1px solid {shadow};
                padding: 4px;
            }}

            QListWidget#ColumnsList::item {{
                padding: 4px 6px;
            }}

            QListWidget#ColumnsList::item:selected {{
                background-color: {accent};
                color: {text_primary};
            }}

            QPushButton {{
                background-color: {accent};
                border-radius: 6px;
                padding: 6px 14px;
                border: none;
                color: {text_primary};
                font-weight: 600;
            }}

            QPushButton:hover {{
                background-color: {accent_light};
            }}

            QPushButton:disabled {{
                background-color: {divider};
                color: {text_secondary};
            }}
        """
        )

    # --------------------------- Logic --------------------------------- #

    def set_status(self, text: str) -> None:
        self.status_label.setText(text)

    def select_file(self) -> None:
        """
        Ask the user to select a CSV file and load its header row.
        """
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Select a CSV File",
            "",
            "CSV Files (*.csv);;All Files (*)",
        )

        if not path_str:
            self.set_status("No file selected.")
            return

        selected = Path(path_str)

        try:
            # Only read header for speed; we'll reload full data when dropping.
            df = pd.read_csv(selected, nrows=0)
            self.columns = list(df.columns)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error",
                f"An error occurred while loading the file:\n{exc}",
            )
            self.set_status("Error loading CSV.")
            self.selected_file = None
            self.columns = []
            self.columns_list.clear()
            self.drop_btn.setEnabled(False)
            return

        self.selected_file = selected

        self.columns_list.clear()
        for col in self.columns:
            item = QListWidgetItem(col, self.columns_list)
            # Make them look a bit more modern (no checkboxes, but we could add)
            item.setFlags(item.flags() | Qt.ItemIsSelectable | Qt.ItemIsEnabled)

        pretty_name = selected.name
        self.file_label.setText(f"Loaded: {pretty_name} ({len(self.columns)} columns)")
        self.set_status("Columns loaded. Select which ones to drop.")
        self.drop_btn.setEnabled(bool(self.columns))

    def drop_selected_columns(self) -> None:
        """
        Drop the selected columns and save to a new CSV.
        """
        if not self.selected_file:
            QMessageBox.warning(
                self,
                "No file",
                "No file selected. Please choose a CSV first.",
            )
            self.set_status("Please select a CSV file.")
            return

        selected_items = self.columns_list.selectedItems()
        if not selected_items:
            QMessageBox.information(
                self,
                "No columns selected",
                "Please select at least one column to drop.",
            )
            self.set_status("No columns selected.")
            return

        columns_to_drop = [item.text() for item in selected_items]

        try:
            df = pd.read_csv(self.selected_file)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error",
                f"Unable to read the CSV for processing:\n{exc}",
            )
            self.set_status("Error reading CSV.")
            return

        # Sanity: ensure all chosen columns exist
        missing = [c for c in columns_to_drop if c not in df.columns]
        if missing:
            QMessageBox.warning(
                self,
                "Missing columns",
                "The following selected columns were not found in the file:\n"
                + ", ".join(missing),
            )
            self.set_status("Selected columns not found in CSV.")
            return

        cleaned_df = df.drop(columns=columns_to_drop)

        default_name = self.selected_file.stem + "_dropped.csv"
        save_path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Save New CSV File",
            str(self.selected_file.parent / default_name),
            "CSV Files (*.csv)",
        )

        if not save_path_str:
            self.set_status("Save cancelled.")
            return

        try:
            cleaned_df.to_csv(save_path_str, index=False)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error",
                f"An error occurred while saving the file:\n{exc}",
            )
            self.set_status("Error saving cleaned CSV.")
            return

        QMessageBox.information(
            self,
            "Success",
            f"New CSV saved to:\n{save_path_str}\n\n"
            f"Dropped columns:\n- " + "\n- ".join(columns_to_drop),
        )
        self.set_status(
            f"Success: dropped {len(columns_to_drop)} columns and saved new CSV."
        )

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            "About · Drop Columns",
            "Drop Columns from CSV\n\n"
            "Developed by ODAT project.\n"
            "Select a CSV, preview its columns, and remove any you don't need.",
        )


# Backwards-compatibility aliases (if your registry still uses these names)
DropColumnsApp = DropColumnsTool
App = DropColumnsTool
