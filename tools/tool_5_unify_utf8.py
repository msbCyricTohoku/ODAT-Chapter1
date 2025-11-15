# Developed by ODAT project
# Qt / PySide6 port of "CSV Encoding Converter"
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

import os
from typing import Dict, Any, List

import chardet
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
    QLineEdit,
)

from PySide6.QtWidgets import QApplication

from ui_theme import (
    PALETTE,
    TYPOGRAPHY,
)  # TYPOGRAPHY kept for compatibility, even if unused


class CSVEncodingConverter(QWidget):
    """
    Convert CSV files to UTF-8 with automatic encoding detection.

    Workflow:
      1. User selects a CSV file.
      2. Tool uses chardet over a configurable sample size (bytes).
      3. It builds a prioritized list of encodings to try:
         - chardet guess (if not UTF-7)
         - UTF-7 (early if ASCII / low confidence)
         - common fallbacks: utf-8, latin1, iso-8859-1, windows-1252, cp1252
      4. It tries to read with each encoding until one works.
      5. The file is saved as UTF-8 to a new path.
    """

    DEFAULT_SAMPLE_SIZE = 200_000

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    # --------------------------- UI construction --------------------------- #

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 28)
        layout.setSpacing(18)

        # Header
        header = QLabel("Convert CSV encoding to UTF-8", self)
        header.setObjectName("ToolTitle")
        layout.addWidget(header)

        desc = QLabel(
            "Automatically detect tricky encodings and save a clean UTF-8 "
            "version without altering your data.",
            self,
        )
        desc.setObjectName("ToolDescription")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Step 1: select file
        step1 = QLabel("1 · Select a CSV file", self)
        step1.setObjectName("ToolSubtitle")
        layout.addWidget(step1)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        layout.addLayout(row1)

        self.select_button = QPushButton("Select CSV file", self)
        self.select_button.setObjectName("PrimaryButton")
        self.select_button.clicked.connect(self.select_file)
        row1.addWidget(self.select_button, 0)

        self.file_label = QLabel("No file selected.", self)
        self.file_label.setObjectName("ToolStatusLabel")
        self.file_label.setWordWrap(True)
        row1.addWidget(self.file_label, 1)

        # Step 2: sample size
        step2 = QLabel("2 · Configure detection sample size (bytes)", self)
        step2.setObjectName("ToolSubtitle")
        layout.addWidget(step2)

        row2 = QHBoxLayout()
        row2.setSpacing(8)
        layout.addLayout(row2)

        sample_label = QLabel("Detection sample size (bytes):", self)
        row2.addWidget(sample_label, 0)

        self.sample_size_edit = QLineEdit(self)
        self.sample_size_edit.setText(str(self.DEFAULT_SAMPLE_SIZE))
        self.sample_size_edit.setFixedWidth(120)
        row2.addWidget(self.sample_size_edit, 0)

        hint = QLabel(
            "Larger values improve detection but may be slightly slower. "
            "If invalid, the default of 200,000 bytes will be used.",
            self,
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(
            f"color: {PALETTE.get('text_secondary', '#B9C1D9')}; font-size: 10px;"
        )
        layout.addWidget(hint)

        # Status section
        status_header = QLabel("Status", self)
        status_header.setObjectName("ToolSubtitle")
        layout.addWidget(status_header)

        self.status_label = QLabel("No file selected yet. Choose a CSV to start.", self)
        self.status_label.setObjectName("ToolStatusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # Bottom row: About
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(8)
        layout.addLayout(bottom_row)

        about_button = QPushButton("About", self)
        about_button.setObjectName("SecondaryButton")
        about_button.clicked.connect(self.show_about)
        bottom_row.addWidget(about_button, 0)

        bottom_row.addStretch(1)

    # ------------------------------ Behaviour ------------------------------ #

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            "About",
            "CSV Encoding Converter (Qt version)\n\n"
            "This tool helps convert CSV files from various encodings to UTF-8.\n"
            "It uses 'chardet' for initial encoding detection and then attempts "
            "a series of common encodings, prioritizing UTF-7 when ASCII/low "
            "confidence patterns suggest it might be appropriate.\n\n"
            "Developed by ODAT project.",
        )

    def get_sample_size(self) -> int:
        text = self.sample_size_edit.text().strip()
        try:
            size = int(text)
            if size <= 0:
                QMessageBox.warning(
                    self,
                    "Invalid sample size",
                    "Sample size must be a positive integer. Using default (200000).",
                )
                return self.DEFAULT_SAMPLE_SIZE
            return size
        except ValueError:
            QMessageBox.warning(
                self,
                "Invalid sample size",
                "Sample size must be a valid integer. Using default (200000).",
            )
            return self.DEFAULT_SAMPLE_SIZE

    def detect_encoding_info(self, file_path: str, n_bytes: int) -> Dict[str, Any]:
        """
        Return a dict with keys: 'encoding', 'confidence', 'error' (optional).
        """
        try:
            with open(file_path, "rb") as f:
                raw_data = f.read(n_bytes)
            if not raw_data:
                return {
                    "encoding": None,
                    "confidence": 0.0,
                    "error": "File is empty or sample size too small.",
                }

            result = chardet.detect(raw_data) or {}
            # ensure keys exist
            if "encoding" not in result:
                result["encoding"] = None
            if "confidence" not in result:
                result["confidence"] = 0.0
            return result
        except FileNotFoundError:
            return {
                "encoding": None,
                "confidence": 0.0,
                "error": "File not found during detection.",
            }
        except Exception as e:
            return {
                "encoding": None,
                "confidence": 0.0,
                "error": f"Error during detection: {e}",
            }

    def select_file(self) -> None:
        initial_dir = os.getcwd()
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose CSV file",
            initial_dir,
            "CSV files (*.csv);;All files (*)",
        )
        if not file_path:
            self.status_label.setText("No file selected.")
            return

        self.file_label.setText(os.path.basename(file_path))

        current_sample_size = self.get_sample_size()

        try:
            self.status_label.setText(
                f"Detecting encoding (sample: {current_sample_size} bytes)..."
            )
            QApplication.processEvents()

            detected_info = self.detect_encoding_info(file_path, current_sample_size)
            chardet_encoding = detected_info.get("encoding")
            chardet_confidence = float(detected_info.get("confidence") or 0.0)
            detection_error = detected_info.get("error")

            if detection_error:
                QMessageBox.critical(
                    self,
                    "Encoding detection error",
                    detection_error,
                )
                self.status_label.setText(f"Detection error: {detection_error}")
                return

            base_status_text = (
                f"Chardet: {chardet_encoding} (conf: {chardet_confidence:.2f}). "
            )
            self.status_label.setText(base_status_text + "Preparing to read...")
            QApplication.processEvents()

            df = None
            used_encoding: str | None = None

            # Build list of encodings to try
            potential_encodings: List[str | None] = []
            if chardet_encoding and chardet_encoding.lower() != "utf-7":
                potential_encodings.append(chardet_encoding)

            # Ensure UTF-7 is considered appropriately
            if "utf-7" not in [
                enc.lower() for enc in potential_encodings if isinstance(enc, str)
            ]:
                is_ascii_guess = (
                    chardet_encoding and "ascii" in chardet_encoding.lower()
                )
                is_low_confidence = chardet_confidence < 0.85

                if is_ascii_guess or is_low_confidence or chardet_encoding is None:
                    potential_encodings.insert(0, "utf-7")
                else:
                    potential_encodings.append("utf-7")

            common_fallbacks = [
                "utf-8",
                "latin1",
                "iso-8859-1",
                "windows-1252",
                "cp1252",
            ]
            for enc in common_fallbacks:
                if not any(
                    existing_enc
                    and isinstance(existing_enc, str)
                    and existing_enc.lower() == enc.lower()
                    for existing_enc in potential_encodings
                ):
                    potential_encodings.append(enc)

            # Deduplicate while preserving order
            final_encodings_to_try: List[str] = []
            seen_lower = set()
            for enc in potential_encodings:
                if not enc:
                    continue
                low = enc.lower()
                if low not in seen_lower:
                    seen_lower.add(low)
                    final_encodings_to_try.append(enc)

            self.status_label.setText(
                base_status_text + "Will try: " + ", ".join(final_encodings_to_try)
            )
            QApplication.processEvents()

            # Try reading with each encoding
            for enc_attempt in final_encodings_to_try:
                if not enc_attempt:
                    continue
                try:
                    self.status_label.setText(
                        base_status_text + f"Trying: {enc_attempt}..."
                    )
                    QApplication.processEvents()

                    df_attempt = pd.read_csv(
                        file_path,
                        encoding=enc_attempt,
                        on_bad_lines="warn",
                    )
                    df = df_attempt
                    used_encoding = enc_attempt
                    self.status_label.setText(
                        f"Successfully read with: {used_encoding}."
                    )
                    QApplication.processEvents()
                    break
                except (UnicodeDecodeError, LookupError) as e_read:
                    print(f"Failed to read with {enc_attempt}: {e_read}")
                    self.status_label.setText(
                        base_status_text + f"Failed with {enc_attempt}."
                    )
                    QApplication.processEvents()
                except pd.errors.ParserError as e_parse:
                    print(f"Pandas parsing error with {enc_attempt}: {e_parse}")
                    self.status_label.setText(
                        base_status_text + f"Parsing error with {enc_attempt}."
                    )
                    QApplication.processEvents()
                except Exception as e_other:
                    print(f"Other error reading with {enc_attempt}: {e_other}")
                    self.status_label.setText(
                        base_status_text + f"Error with {enc_attempt}."
                    )
                    QApplication.processEvents()

            if df is None:
                enc_list = ", ".join(final_encodings_to_try)
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Could not read CSV using any of: {enc_list}.\n"
                    f"Check console for details.",
                )
                self.status_label.setText(
                    "Failed to read CSV. Check console for details."
                )
                return

            # Save as UTF-8
            initial_name = os.path.basename(file_path)
            default_name = os.path.splitext(initial_name)[0] + "_utf8.csv"
            initial_dir_save = os.path.dirname(file_path)

            save_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save as UTF-8 CSV",
                os.path.join(initial_dir_save, default_name),
                "CSV files (*.csv);;All files (*)",
            )
            if not save_path:
                self.status_label.setText("Save cancelled.")
                return

            df.to_csv(save_path, encoding="utf-8", index=False)

            QMessageBox.information(
                self,
                "Success",
                f"File saved as UTF-8 to:\n{save_path}\n"
                f"Successfully read using encoding: {used_encoding}",
            )
            self.status_label.setText("Conversion successful. Ready for next file.")

        except FileNotFoundError:
            QMessageBox.critical(
                self,
                "Error",
                "The selected file was not found.",
            )
            self.status_label.setText("Error: File not found.")
        except Exception as e:
            import traceback

            traceback.print_exc()
            QMessageBox.critical(
                self,
                "Error",
                f"An unexpected error occurred:\n{e}",
            )
            self.status_label.setText(f"Conversion failed: {e}")


# Optional standalone test
if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    w = CSVEncodingConverter()
    w.resize(720, 420)
    w.show()
    sys.exit(app.exec())
