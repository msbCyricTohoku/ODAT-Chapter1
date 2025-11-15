# Developed by ODAT project
# Qt / PySide6 port of "Clean long format files"
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

import os
import pandas as pd
from bs4 import BeautifulSoup

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QProgressDialog,
)

from ui_theme import (
    PALETTE,
    TYPOGRAPHY,
)  # TYPOGRAPHY kept for compatibility, even if unused here


class App(QWidget):
    """
    Clean long-format HA HTML exports into Excel + CSV.

    Workflow:
    - User selects one or more "Excel" files (actually HTML table exports).
    - For each file, we:
        * Find the first <table> containing "Reference Key".
        * Extract rows into a DataFrame.
        * Save to processed_data/<name>_cleaned.xlsx
        * Drop the first row and save as processed_data/<name>_cleaned.csv
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    # --------------------------- UI construction --------------------------- #

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 28)
        layout.setSpacing(18)

        header = QLabel("Clean long format files", self)
        header.setObjectName("ToolTitle")
        layout.addWidget(header)

        description = QLabel(
            "Convert exported HTML tables into clean Excel and CSV files, including "
            "dropping the first row.",
            self,
        )
        description.setObjectName("ToolDescription")
        description.setWordWrap(True)
        layout.addWidget(description)

        # Action buttons row
        actions = QHBoxLayout()
        actions.setSpacing(12)
        layout.addLayout(actions)

        open_btn = QPushButton("Open Excel files", self)
        open_btn.setObjectName("PrimaryButton")
        open_btn.clicked.connect(self.select_files)
        actions.addWidget(open_btn)

        about_btn = QPushButton("About", self)
        about_btn.setObjectName("SecondaryButton")
        about_btn.clicked.connect(self.show_about)
        actions.addWidget(about_btn)

        actions.addStretch(1)

        # Status label
        self.status_label = QLabel("No files processed yet.", self)
        self.status_label.setObjectName("ToolStatusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        layout.addStretch(1)

    # ------------------------------ Behaviour ------------------------------ #

    def select_files(self) -> None:
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Excel file(s)",
            "",
            "Excel / HTML files (*.xls *.xlsx *.htm *.html);;All files (*)",
        )
        if not file_paths:
            return

        total = len(file_paths)
        self.status_label.setText(f"Selected {total} file(s); starting cleaning...")

        progress = QProgressDialog("Processing files...", "Cancel", 0, total, self)
        progress.setWindowTitle("Progress")
        progress.setWindowModality(Qt.WindowModal)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.setMinimumDuration(0)

        processed_count = 0

        # Local import to avoid circular issues
        from PySide6.QtWidgets import QApplication

        for index, path in enumerate(file_paths, start=1):
            progress.setLabelText(f"Processing file {index} of {total}")
            progress.setValue(index - 1)
            QApplication.processEvents()

            if progress.wasCanceled():
                break

            if self.clean_data(path):
                processed_count += 1

        progress.setValue(total)
        if progress.wasCanceled():
            self.status_label.setText(
                f"Processing cancelled. {processed_count} file(s) cleaned before cancel."
            )
        else:
            self.status_label.setText(
                f"Finished. {processed_count} of {total} file(s) cleaned."
            )
            QMessageBox.information(
                self,
                "Done",
                "Run complete and files cleaned!",
            )

    def clean_data(self, path: str) -> bool:
        """Return True on success, False on failure (and show a message)."""
        # Determine folder paths
        base, fname = os.path.split(path)
        processed_dir = os.path.join(base, "processed_data")
        os.makedirs(processed_dir, exist_ok=True)
        name, _ = os.path.splitext(fname)

        try:
            with open(path, "rb") as f:
                content = f.read()

            # Parse HTML (even if file is named .xls/.xlsx; HA exports often are HTML)
            soup = BeautifulSoup(content, "lxml")
            table = next(
                (t for t in soup.find_all("table") if "Reference Key" in t.get_text()),
                None,
            )

            if table is None:
                raise ValueError("File missing table with 'Reference Key'")

            rows = table.find_all("tr")
            data = [
                [cell.get_text(strip=True) for cell in row.find_all("td")]
                for row in rows
                if row.find_all("td")
            ]
            df = pd.DataFrame(data)

            # Save cleaned Excel in processed_data folder
            excel_out = os.path.join(processed_dir, f"{name}_cleaned.xlsx")
            df.to_excel(excel_out, index=False, engine="openpyxl")

            # Remove first row and save as CSV in same processed_data folder
            self.drop_first_row(excel_out)
            return True

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to process file:\n{fname}\n\n{exc}",
            )
            return False

    def drop_first_row(self, path: str) -> None:
        df = pd.read_excel(path, skiprows=1)
        df.to_excel(path, index=False, engine="openpyxl")
        file_dir, fname = os.path.split(path)
        name, _ = os.path.splitext(fname)
        csv_out = os.path.join(file_dir, f"{name}_cleaned.csv")
        df.to_csv(csv_out, index=False)

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            "About",
            "HA long format data cleaner (Qt version)\n\nDeveloped by the ODAT project.",
        )
