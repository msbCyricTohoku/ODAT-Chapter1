# Developed by ODAT project
# please see https://odat.info
# please see https://github.com/ODAT-Project

from __future__ import annotations

import os
import re
import traceback
from pathlib import Path
from typing import Optional, Callable

import pandas as pd

from PySide6.QtCore import Qt, QObject, Signal, Slot, QThread
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QLineEdit,
    QFrame,
    QSizePolicy,
    QPlainTextEdit,
    QApplication,
)

from ui_theme import PALETTE, pulse


# ------------------------- core cleaning helpers ------------------------- #


def extract_numeric(value):
    """Extract a single numeric value from a potentially messy string."""
    if isinstance(value, str):
        # handle potential % signs or extra characters
        value = value.replace("%", "").strip()
        match = re.search(r"[-+]?\d*\.?\d+", value)
        return float(match.group()) if match else pd.NA
    elif isinstance(value, (int, float)):
        return float(value)
    return pd.NA


def clean_mixed_columns(
    df: pd.DataFrame, logger_func: Callable[[str], None] = print
) -> pd.DataFrame:
    """
    For object-dtype columns, try to extract numeric content.
    Columns for which no numeric values can be extracted are left as-is.
    """
    for column in df.columns:
        if df[column].dtype == "object" and not df[column].isna().all():
            try:
                cleaned_series = df[column].apply(extract_numeric)
                if cleaned_series.notna().any():
                    df[column] = cleaned_series
                    logger_func(
                        f"Column '{column}': extracted numeric values where possible."
                    )
                else:
                    logger_func(
                        f"Column '{column}' contained no extractable numeric data "
                        f"and was left unchanged."
                    )
            except Exception as e:
                logger_func(
                    f"Error processing column '{column}' for numeric extraction: {e}"
                )
    return df


def remove_fully_non_numeric_columns(
    df: pd.DataFrame, logger_func: Callable[[str], None] = print
) -> pd.DataFrame:
    """
    Remove columns that are fully non-numeric (or become all NA after numeric coercion).
    Returns a DataFrame containing only columns that have at least one numeric value.
    """
    numeric_cols_mask = []
    for col in df.columns:
        try:
            converted = pd.to_numeric(df[col], errors="coerce")
            is_numeric_like = converted.notna().any()
            numeric_cols_mask.append(is_numeric_like)
            if not is_numeric_like:
                logger_func(
                    f"Column '{col}' is fully non-numeric (or all NA) and will be dropped."
                )
        except Exception as e:
            logger_func(f"Could not assess numeric nature of column '{col}': {e}")
            numeric_cols_mask.append(False)

    if not any(numeric_cols_mask):
        logger_func(
            "Warning: No numeric columns found or all columns became NA. "
            "The DataFrame might be empty or contain only non-convertible text."
        )
        return df

    return df.loc[:, numeric_cols_mask]


def clean_headers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardise column names:
      • remove parentheses content
      • drop non-alphanumeric characters
      • replace spaces with underscores
      • collapse multiple underscores
      • strip leading/trailing underscores
      • strip non-ASCII
    """
    new_columns = df.columns.astype(str)
    new_columns = (
        new_columns.str.replace(
            r"[（）]", "()", regex=True
        )  # replace Chinese-style parentheses
        .str.replace(r"\(.*?\)", "", regex=True)  # remove content inside parentheses
        .str.replace(r"[^a-zA-Z0-9_\s-]", "", regex=True)  # keep spaces temporarily
        .str.replace(" ", "_")  # spaces → underscores
        .str.replace(r"_+", "_", regex=True)  # collapse multiple underscores
        .str.strip("_")  # trim underscores at edges
        .str.encode("ascii", errors="ignore")
        .str.decode("ascii")
    )

    final_columns = []
    counts = {}

    for col in new_columns:
        # handle empty or duplicated names
        if not col:
            base = "col"
            counts.setdefault(base, 0)
            counts[base] += 1
            final_columns.append(f"{base}_{counts[base]}")
        elif col in counts:
            counts[col] += 1
            final_columns.append(f"{col}_{counts[col]}")
        else:
            counts[col] = 0
            final_columns.append(col)

    df.columns = final_columns
    return df


def report_missing_values(
    df: pd.DataFrame, output_file: str, logger_func: Callable[[str], None] = print
) -> None:
    """Generate a simple missing-value report for a DataFrame."""
    try:
        total_datapoints = df.size
        total_missing = df.isna().sum().sum()
        missing_percentage_dataset = (
            (total_missing / total_datapoints) * 100 if total_datapoints > 0 else 0.0
        )

        missing_percentage_columns = (
            df.isna().mean() * 100 if not df.empty else pd.Series(dtype=float)
        )

        report_lines = [
            f"Missing Values Report for: {os.path.basename(output_file).replace('_report.txt', '.csv')}",
            f"Timestamp: {pd.Timestamp.now()}",
            "---",
            f"Total data points: {total_datapoints}",
            f"Total missing values: {total_missing}",
            f"Overall missing data percentage: {missing_percentage_dataset:.2f}%",
            "",
            "Missing values percentage per column:",
        ]

        if not missing_percentage_columns.empty:
            for col, pct in missing_percentage_columns.items():
                report_lines.append(f"  - {col}: {pct:.2f}%")
        else:
            report_lines.append("  (DataFrame is empty.)")

        with open(output_file, "w", encoding="utf-8") as f:
            f.write("\n".join(report_lines))

        logger_func(f"Missing value report saved to: {output_file}")
    except Exception as e:
        logger_func(f"Error generating missing values report: {e}")


def mean_imputation(
    df: pd.DataFrame, logger_func: Callable[[str], None] = print
) -> pd.DataFrame:
    """
    Perform mean imputation on numeric columns and round to 3 decimal places.
    Non-numeric object columns have NaNs replaced with pd.NA.
    """
    numeric_cols_df = df.select_dtypes(include=["number"])
    non_numeric_cols = df.select_dtypes(exclude=["number"]).columns

    if not numeric_cols_df.empty:
        for col in numeric_cols_df.columns:
            if df[col].isna().any():
                mean_val = df[col].mean()
                if pd.notna(mean_val):
                    df[col] = df[col].fillna(mean_val).round(3)
                    logger_func(
                        f"Imputed missing values in column '{col}' with mean {mean_val:.3f}."
                    )
                else:
                    logger_func(
                        f"Could not calculate mean for column '{col}' "
                        f"(all values NA after cleaning?). Leaving as NA."
                    )
            else:
                # still normalise numeric columns
                df[col] = df[col].round(3)

    for col in non_numeric_cols:
        if df[col].dtype == "object":
            df[col] = df[col].fillna(pd.NA)

    return df


def process_single_csv_file(
    file_path: str,
    report_folder: str,
    cleaned_folder: str,
    logger_func: Callable[[str], None],
) -> None:
    """End-to-end processing for a single CSV file."""
    base_filename = os.path.basename(file_path)
    filename_no_ext = os.path.splitext(base_filename)[0]

    logger_func(f"--- Starting processing for: {base_filename} ---")
    try:
        # load CSV with a simple encoding fallback
        try:
            df = pd.read_csv(file_path, low_memory=False)
        except Exception as e:
            logger_func(
                f"Error reading CSV {base_filename}: {e}. Trying latin-1 fallback."
            )
            try:
                df = pd.read_csv(file_path, encoding="latin1", low_memory=False)
            except Exception as e_enc:
                logger_func(
                    f"Failed to read {base_filename} with fallback encoding: {e_enc}"
                )
                return

        if df.empty:
            logger_func(
                f"File {base_filename} is empty or could not be read properly. Skipping."
            )
            return

        logger_func(f"Initial shape of {base_filename}: {df.shape}")

        # clean headers
        df = clean_headers(df)
        logger_func(f"Headers cleaned for {base_filename}.")

        # mixed-type numeric columns
        df = clean_mixed_columns(df.copy(), logger_func)
        logger_func(f"Mixed-type columns processed for {base_filename}.")

        # drop fully non-numeric columns
        original_cols = df.columns.tolist()
        df = remove_fully_non_numeric_columns(df.copy(), logger_func)
        removed_cols = set(original_cols) - set(df.columns.tolist())
        if removed_cols:
            logger_func(
                f"Removed fully non-numeric columns from {base_filename}: "
                + ", ".join(sorted(removed_cols))
            )

        if df.empty or df.shape[1] == 0:
            logger_func(
                f"DataFrame for {base_filename} became empty after removing non-numeric columns. "
                f"No further processing."
            )
            empty_cleaned_file = os.path.join(
                cleaned_folder, f"{filename_no_ext}_clean_empty.csv"
            )
            pd.DataFrame().to_csv(empty_cleaned_file, index=False)
            logger_func(f"Saved an empty placeholder: {empty_cleaned_file}")
            return

        # report missing values before imputation
        report_file = os.path.join(report_folder, f"{filename_no_ext}_report.txt")
        report_missing_values(df, report_file, logger_func)

        # mean imputation
        df = mean_imputation(df.copy(), logger_func)
        logger_func(f"Mean imputation completed for {base_filename}.")

        # save cleaned
        cleaned_file = os.path.join(cleaned_folder, f"{filename_no_ext}_clean.csv")
        df.to_csv(cleaned_file, index=False, na_rep="NA")
        logger_func(f"Cleaned file saved: {cleaned_file}")
        logger_func(f"Final shape of {base_filename}: {df.shape}")

    except Exception as e:
        logger_func(f"!!! Critical error processing file {base_filename}: {e}")
        logger_func(traceback.format_exc())
    finally:
        logger_func(f"--- Finished processing for: {base_filename} ---\n")


def main_processing_logic(
    input_folder: str,
    report_folder: str,
    cleaned_folder: str,
    logger_func: Callable[[str], None],
) -> None:
    """Process all CSV files under input_folder (recursively)."""
    logger_func("Starting CSV processing...")
    os.makedirs(report_folder, exist_ok=True)
    os.makedirs(cleaned_folder, exist_ok=True)

    found_csv_files = False
    for root, _, files in os.walk(input_folder):
        for file in files:
            if file.lower().endswith(".csv"):
                found_csv_files = True
                file_path = os.path.join(root, file)
                process_single_csv_file(
                    file_path, report_folder, cleaned_folder, logger_func
                )

    if not found_csv_files:
        logger_func("No CSV files found in the input folder.")

    logger_func("All CSV processing finished.")


# ----------------------------- Qt worker ------------------------------ #


class _CleanWorker(QObject):
    log = Signal(str)
    finished = Signal()

    def __init__(
        self, input_folder: str, report_folder: str, cleaned_folder: str
    ) -> None:
        super().__init__()
        self.input_folder = input_folder
        self.report_folder = report_folder
        self.cleaned_folder = cleaned_folder

    @Slot()
    def run(self) -> None:
        def _logger(msg: str) -> None:
            self.log.emit(str(msg))

        try:
            main_processing_logic(
                self.input_folder, self.report_folder, self.cleaned_folder, _logger
            )
        finally:
            self.finished.emit()


# ------------------------------ Qt widget ----------------------------- #


class CSVCleanerApp(QWidget):
    """
    Qt / PySide6 GUI for the Clean DB++ tool.

    • Select an input folder containing CSV files.
    • Select / confirm output folders for reports and cleaned CSVs.
    • Run batch cleaning in a background thread with a live log stream.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("CSVCleanerApp")

        self._thread: Optional[QThread] = None
        self._worker: Optional[_CleanWorker] = None

        self._build_ui()
        self._apply_styles()

    # --- UI construction ------------------------------------------------- #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 28)
        root.setSpacing(18)

        # Header card
        header_card = QFrame(self)
        header_card.setObjectName("HeaderCard")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(18, 16, 18, 16)
        header_layout.setSpacing(6)

        title = QLabel("Clean DB++", header_card)
        title.setObjectName("TitleLabel")
        header_layout.addWidget(title)

        subtitle = QLabel(
            "Batch clean CSV directories: standardise headers, extract numeric values, "
            "drop fully non-numeric columns, impute missing values, and generate reports.",
            header_card,
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        header_layout.addWidget(subtitle)

        root.addWidget(header_card)

        # Folders card
        folders_card = QFrame(self)
        folders_card.setObjectName("Card")
        folders_layout = QVBoxLayout(folders_card)
        folders_layout.setContentsMargins(18, 16, 18, 16)
        folders_layout.setSpacing(12)

        section_label = QLabel("1 · Configure folders", folders_card)
        section_label.setObjectName("SectionLabel")
        folders_layout.addWidget(section_label)

        # Input folder
        self.input_edit = QLineEdit(folders_card)
        self.input_edit.setPlaceholderText("input_csv")
        self.input_edit.setText("input_csv")

        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        lbl_in = QLabel("Input CSV folder:", folders_card)
        lbl_in.setObjectName("BodyLabel")
        input_row.addWidget(lbl_in, 0)
        input_row.addWidget(self.input_edit, 1)
        btn_in = QPushButton("Browse…", folders_card)
        btn_in.setObjectName("SecondaryButton")
        btn_in.clicked.connect(
            lambda: self._browse_dir(self.input_edit, "Select input CSV folder")
        )
        input_row.addWidget(btn_in, 0)
        folders_layout.addLayout(input_row)

        # Report folder
        self.report_edit = QLineEdit(folders_card)
        self.report_edit.setPlaceholderText("reports")
        self.report_edit.setText("reports")

        report_row = QHBoxLayout()
        report_row.setSpacing(8)
        lbl_rep = QLabel("Missing-value reports folder:", folders_card)
        lbl_rep.setObjectName("BodyLabel")
        report_row.addWidget(lbl_rep, 0)
        report_row.addWidget(self.report_edit, 1)
        btn_rep = QPushButton("Browse…", folders_card)
        btn_rep.setObjectName("SecondaryButton")
        btn_rep.clicked.connect(
            lambda: self._browse_dir(self.report_edit, "Select reports output folder")
        )
        report_row.addWidget(btn_rep, 0)
        folders_layout.addLayout(report_row)

        # Cleaned folder
        self.cleaned_edit = QLineEdit(folders_card)
        self.cleaned_edit.setPlaceholderText("cleaned_csv")
        self.cleaned_edit.setText("cleaned_csv")

        cleaned_row = QHBoxLayout()
        cleaned_row.setSpacing(8)
        lbl_clean = QLabel("Cleaned CSV output folder:", folders_card)
        lbl_clean.setObjectName("BodyLabel")
        cleaned_row.addWidget(lbl_clean, 0)
        cleaned_row.addWidget(self.cleaned_edit, 1)
        btn_clean = QPushButton("Browse…", folders_card)
        btn_clean.setObjectName("SecondaryButton")
        btn_clean.clicked.connect(
            lambda: self._browse_dir(
                self.cleaned_edit, "Select cleaned CSV output folder"
            )
        )
        cleaned_row.addWidget(btn_clean, 0)
        folders_layout.addLayout(cleaned_row)

        hint = QLabel(
            "All CSV files under the input folder (including sub-directories) will be processed.",
            folders_card,
        )
        hint.setObjectName("HintLabel")
        hint.setWordWrap(True)
        folders_layout.addWidget(hint)

        root.addWidget(folders_card)

        # Actions + status card
        action_card = QFrame(self)
        action_card.setObjectName("Card")
        action_layout = QVBoxLayout(action_card)
        action_layout.setContentsMargins(18, 16, 18, 16)
        action_layout.setSpacing(10)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)
        action_layout.addLayout(actions_row)

        self.process_button = QPushButton("Start processing", action_card)
        self.process_button.setObjectName("PrimaryButton")
        self.process_button.clicked.connect(self._start_processing)
        actions_row.addWidget(self.process_button, 0)

        clear_button = QPushButton("Clear log", action_card)
        clear_button.setObjectName("SecondaryButton")
        clear_button.clicked.connect(self._clear_log)
        actions_row.addWidget(clear_button, 0)

        about_button = QPushButton("About", action_card)
        about_button.setObjectName("SecondaryButton")
        about_button.clicked.connect(self._show_about)
        actions_row.addWidget(about_button, 0)

        actions_row.addStretch(1)

        self.status_label = QLabel("Waiting for input folder…", action_card)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        action_layout.addWidget(self.status_label)

        root.addWidget(action_card)

        # Log card
        log_card = QFrame(self)
        log_card.setObjectName("Card")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(18, 14, 18, 18)
        log_layout.setSpacing(8)

        log_title = QLabel("Processing log", log_card)
        log_title.setObjectName("SectionLabel")
        log_layout.addWidget(log_title)

        self.log_edit = QPlainTextEdit(log_card)
        self.log_edit.setObjectName("LogEdit")
        self.log_edit.setReadOnly(True)
        self.log_edit.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.log_edit.setMinimumHeight(220)
        log_layout.addWidget(self.log_edit)

        root.addWidget(log_card)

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
            QLineEdit {{
                background-color: {surface_high};
                border-radius: 6px;
                border: 1px solid {divider};
                padding: 4px 8px;
                color: {text};
                selection-background-color: {accent_dark};
                selection-color: {text};
            }}
            QLineEdit:focus {{
                border: 1px solid {accent_light};
            }}
            QPushButton#PrimaryButton {{
                background-color: {accent};
                color: {text};
                border-radius: 8px;
                padding: 6px 18px;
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
            QPlainTextEdit#LogEdit {{
                background-color: {surface_alt};
                border-radius: 8px;
                border: 1px solid {divider};
                color: {text};
                font-family: Consolas, "Fira Code", monospace;
                font-size: 10px;
            }}
        """
        )

    # --- small helpers --------------------------------------------------- #

    def _browse_dir(self, line_edit: QLineEdit, title: str) -> None:
        start_dir = line_edit.text().strip() or os.getcwd()
        path = QFileDialog.getExistingDirectory(self, title, start_dir)
        if path:
            line_edit.setText(path)

    def _append_log(self, text: str) -> None:
        if not text:
            return
        cursor = self.log_edit.textCursor()
        cursor.movePosition(cursor.End)
        if self.log_edit.toPlainText():
            cursor.insertText("\n" + str(text))
        else:
            cursor.insertText(str(text))
        self.log_edit.setTextCursor(cursor)
        self.log_edit.ensureCursorVisible()

    def _clear_log(self) -> None:
        self.log_edit.clear()
        self.status_label.setText("Log cleared. Ready.")

    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            "About · Clean DB++",
            "Clean DB++ (Qt version)\n\n"
            "• Standardises column headers across CSVs.\n"
            "• Extracts numeric content from mixed string columns.\n"
            "• Drops fully non-numeric columns.\n"
            "• Performs mean imputation on numeric columns and rounds to 3 d.p.\n"
            "• Writes a missing-value report for every processed CSV.",
        )

    # --- threading / processing ------------------------------------------ #

    def _start_processing(self) -> None:
        input_folder = self.input_edit.text().strip() or "input_csv"
        report_folder = self.report_edit.text().strip() or "reports"
        cleaned_folder = self.cleaned_edit.text().strip() or "cleaned_csv"

        if not os.path.isdir(input_folder):
            QMessageBox.warning(
                self,
                "Input folder not found",
                f"The specified input folder does not exist:\n{input_folder}",
            )
            self.status_label.setText("Input folder does not exist.")
            return

        # ensure output dirs can be created
        try:
            os.makedirs(report_folder, exist_ok=True)
            os.makedirs(cleaned_folder, exist_ok=True)
        except Exception as e:
            QMessageBox.critical(
                self,
                "Folder error",
                f"Could not create report/cleaned folders:\n{e}",
            )
            self.status_label.setText("Error creating output folders.")
            return

        if self._thread is not None and self._thread.isRunning():
            QMessageBox.information(
                self,
                "Processing already running",
                "A cleaning run is already in progress.",
            )
            return

        self._clear_log()
        self._append_log(f"Input folder: {input_folder}")
        self._append_log(f"Report folder: {report_folder}")
        self._append_log(f"Cleaned folder: {cleaned_folder}")
        self._append_log("------------------------------------")
        self.status_label.setText("Processing CSV files…")
        pulse(
            self.status_label,
            color_from=PALETTE.get("text_secondary", "#B9C1D9"),
            color_to=PALETTE.get("accent_light", "#7FA1FF"),
        )

        self.process_button.setEnabled(False)

        # set up worker + thread
        self._thread = QThread(self)
        self._worker = _CleanWorker(input_folder, report_folder, cleaned_folder)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.log.connect(self._append_log)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)

        self._thread.start()

    def _on_worker_finished(self) -> None:
        self.process_button.setEnabled(True)
        self.status_label.setText("Processing complete. Ready for new task.")
        pulse(
            self.status_label,
            color_from=PALETTE.get("text_secondary", "#B9C1D9"),
            color_to=PALETTE.get("success", "#6DD5A5"),
        )


# Standalone test harness
if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)
    w = CSVCleanerApp()
    w.resize(920, 640)
    w.show()
    sys.exit(app.exec())
