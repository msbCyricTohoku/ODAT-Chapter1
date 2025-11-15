from __future__ import annotations

# Developed by ODAT project
# please see https://odat.info
# please see https://github.com/ODAT-Project

from typing import Optional, List

import numpy as np
import pandas as pd

# enable experimental features FIRST (as in original tool)
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import KNNImputer, IterativeImputer
from sklearn.ensemble import HistGradientBoostingRegressor

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QComboBox,
    QLineEdit,
    QFrame,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QApplication,
)

from ui_theme import PALETTE, pulse


class CSVImputationApp(QWidget):
    """
    Qt / PySide6 CSV imputation tool.

    Features (per-column):
      • Mean / median / mode
      • Constant value fill
      • Forward / backward fill
      • Linear interpolation (numeric)
      • Random sample from observed values
      • KNNImputer (numeric block)
      • IterativeImputer (MICE) with default estimator
      • IterativeImputer (HistGradientBoostingRegressor)
    """

    MAX_PREVIEW_ROWS = 200  # limit preview for performance
    MAX_PREVIEW_COLS = 50

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("CSVImputationApp")

        self.df: Optional[pd.DataFrame] = None
        self.original_df: Optional[pd.DataFrame] = None
        self.file_path: Optional[str] = None

        # common missing-value tokens
        self.missing_values_recognized: List[str] = [
            "NA",
            "NaN",
            "nan",
            "N/A",
            "n/a",
            "?",
            "null",
            "NULL",
            "None",
            "",
            " ",
        ]

        self._build_ui()
        self._apply_styles()

    # --------------------------- UI construction --------------------------- #

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 28)
        root.setSpacing(18)

        # --- Header card --- #
        header_card = QFrame(self)
        header_card.setObjectName("HeaderCard")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(18, 16, 18, 16)
        header_layout.setSpacing(6)

        title = QLabel("CSV Imputation", header_card)
        title.setObjectName("TitleLabel")
        header_layout.addWidget(title)

        subtitle = QLabel(
            "Interactively impute missing values in a single CSV column using "
            "classical statistics, sampling, or scikit-learn based methods.",
            header_card,
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        header_layout.addWidget(subtitle)

        root.addWidget(header_card)

        # --- Controls card --- #
        controls_card = QFrame(self)
        controls_card.setObjectName("Card")
        controls_layout = QVBoxLayout(controls_card)
        controls_layout.setContentsMargins(18, 14, 18, 16)
        controls_layout.setSpacing(10)

        # Row 1: file controls
        file_row = QHBoxLayout()
        file_row.setSpacing(8)
        controls_layout.addLayout(file_row)

        self.load_button = QPushButton("Load CSV…", controls_card)
        self.load_button.setObjectName("PrimaryButton")
        self.load_button.clicked.connect(self._on_load_csv)
        file_row.addWidget(self.load_button, 0)

        self.save_button = QPushButton("Save CSV as…", controls_card)
        self.save_button.setObjectName("SecondaryButton")
        self.save_button.clicked.connect(self._on_save_csv)
        self.save_button.setEnabled(False)
        file_row.addWidget(self.save_button, 0)

        file_row.addStretch(1)

        self.file_label = QLabel("No file loaded.", controls_card)
        self.file_label.setObjectName("BodyLabel")
        self.file_label.setWordWrap(True)
        file_row.addWidget(self.file_label, 1)

        # Row 2: column + method
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        controls_layout.addLayout(row2)

        col_label = QLabel("Column:", controls_card)
        col_label.setObjectName("BodyLabel")
        row2.addWidget(col_label, 0)

        self.column_combo = QComboBox(controls_card)
        self.column_combo.setObjectName("Combo")
        self.column_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row2.addWidget(self.column_combo, 1)

        method_label = QLabel("Method:", controls_card)
        method_label.setObjectName("BodyLabel")
        row2.addWidget(method_label, 0)

        self.method_combo = QComboBox(controls_card)
        self.method_combo.setObjectName("Combo")
        self.method_combo.addItems(
            [
                "Mean",
                "Median",
                "Mode",
                "Constant Value",
                "Forward Fill (ffill)",
                "Backward Fill (bfill)",
                "Linear Interpolation",
                "Random Sample",
                "KNN Imputer",
                "Iterative Imputer (MICE)",
                "Iterative Imputer (HistGradientBoostingRegressor)",
            ]
        )
        self.method_combo.currentIndexChanged.connect(self._on_method_changed)
        row2.addWidget(self.method_combo, 1)

        # Row 3: constant value (hidden by default)
        const_row = QHBoxLayout()
        const_row.setSpacing(8)
        controls_layout.addLayout(const_row)

        self.constant_label = QLabel("Constant value:", controls_card)
        self.constant_label.setObjectName("BodyLabel")
        const_row.addWidget(self.constant_label, 0)

        self.constant_edit = QLineEdit(controls_card)
        self.constant_edit.setPlaceholderText("e.g. 0 or NA")
        const_row.addWidget(self.constant_edit, 1)

        # start hidden
        self.constant_label.setVisible(False)
        self.constant_edit.setVisible(False)

        # Row 4: action buttons
        row4 = QHBoxLayout()
        row4.setSpacing(8)
        controls_layout.addLayout(row4)

        self.apply_button = QPushButton("Apply imputation", controls_card)
        self.apply_button.setObjectName("PrimaryButton")
        self.apply_button.clicked.connect(self._on_apply_imputation)
        self.apply_button.setEnabled(False)
        row4.addWidget(self.apply_button, 0)

        self.reset_button = QPushButton("Reset to original", controls_card)
        self.reset_button.setObjectName("SecondaryButton")
        self.reset_button.clicked.connect(self._on_reset)
        self.reset_button.setEnabled(False)
        row4.addWidget(self.reset_button, 0)

        about_button = QPushButton("About", controls_card)
        about_button.setObjectName("SecondaryButton")
        about_button.clicked.connect(self._on_about)
        row4.addWidget(about_button, 0)

        row4.addStretch(1)

        root.addWidget(controls_card)

        # --- Data preview card --- #
        preview_card = QFrame(self)
        preview_card.setObjectName("Card")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(18, 14, 18, 18)
        preview_layout.setSpacing(8)

        preview_title = QLabel("Data preview", preview_card)
        preview_title.setObjectName("SectionLabel")
        preview_layout.addWidget(preview_title)

        self.table = QTableWidget(preview_card)
        self.table.setObjectName("DataTable")
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.table.setAlternatingRowColors(True)
        preview_layout.addWidget(self.table)

        root.addWidget(preview_card, 1)

        # --- Status card --- #
        status_card = QFrame(self)
        status_card.setObjectName("Card")
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(18, 10, 18, 10)
        status_layout.setSpacing(8)

        self.status_label = QLabel("Load a CSV file to begin.", status_card)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        status_layout.addWidget(self.status_label, 1)

        root.addWidget(status_card)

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
            QLabel#StatusLabel {{
                color: {text_muted};
                font-size: 10px;
            }}
            QComboBox#Combo {{
                background-color: {surface_high};
                border-radius: 6px;
                border: 1px solid {divider};
                padding: 4px 8px;
                color: {text};
            }}
            QComboBox#Combo::drop-down {{
                border: none;
            }}
            QComboBox#Combo QAbstractItemView {{
                background-color: {surface_alt};
                color: {text};
                selection-background-color: {accent_dark};
                selection-color: {text};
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
            QTableWidget#DataTable {{
                background-color: {surface_alt};
                border-radius: 8px;
                border: 1px solid {divider};
                color: {text};
                gridline-color: {divider};
                font-size: 10px;
            }}
            QHeaderView::section {{
                background-color: {surface_high};
                color: {text};
                padding: 3px;
                border: 0px solid {divider};
                border-right: 1px solid {divider};
            }}
            """
        )

    # ---------------------------- basic helpers --------------------------- #

    def _set_status(
        self, text: str, *, success: bool = False, error: bool = False
    ) -> None:
        self.status_label.setText(text)
        base_color = PALETTE.get("text_secondary", "#B9C1D9")
        if error:
            target = PALETTE.get("error", "#FF6B81")
        elif success:
            target = PALETTE.get("success", "#6DD5A5")
        else:
            target = PALETTE.get("accent_light", "#7FA1FF")
        pulse(self.status_label, color_from=base_color, color_to=target)

    def _on_method_changed(self) -> None:
        method = self.method_combo.currentText()
        show_const = method == "Constant Value"
        self.constant_label.setVisible(show_const)
        self.constant_edit.setVisible(show_const)

    # ------------------------- data loading/saving ------------------------ #

    def _on_load_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select CSV file",
            "",
            "CSV files (*.csv);;All files (*)",
        )
        if not path:
            return

        try:
            df = pd.read_csv(
                path,
                na_values=self.missing_values_recognized,
                keep_default_na=True,
                low_memory=False,
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error loading CSV",
                f"Could not load CSV file:\n{type(e).__name__}: {e}",
            )
            self._set_status("Failed to load CSV file.", error=True)
            return

        if df.empty:
            QMessageBox.warning(
                self,
                "Empty CSV",
                "The selected CSV file appears to be empty.",
            )
            self._set_status("Loaded CSV is empty.", error=True)
            return

        self.df = df
        self.original_df = df.copy()
        self.file_path = path

        self.file_label.setText(
            f"Loaded: {path.split('/')[-1]}  ({df.shape[0]} rows × {df.shape[1]} cols)"
        )
        self._refresh_columns()
        self._refresh_table()
        self.apply_button.setEnabled(True)
        self.reset_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self._set_status("CSV loaded. Select a column and method to impute.")

    def _on_save_csv(self) -> None:
        if self.df is None:
            QMessageBox.warning(
                self,
                "No data",
                "No data available to save. Please load and optionally impute a CSV file.",
            )
            return

        default_name = "imputed_data.csv"
        if self.file_path:
            from pathlib import Path

            default_name = Path(self.file_path).stem + "_imputed.csv"

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save imputed CSV as",
            default_name,
            "CSV files (*.csv);;All files (*)",
        )
        if not save_path:
            return

        try:
            self.df.to_csv(save_path, index=False, na_rep="NaN")
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error saving CSV",
                f"Failed to save CSV file:\n{type(e).__name__}: {e}",
            )
            self._set_status("Failed to save imputed data.", error=True)
            return

        QMessageBox.information(
            self,
            "Save successful",
            f"Imputed data saved to:\n{save_path}",
        )
        self._set_status("Imputed data successfully saved.", success=True)

    def _on_reset(self) -> None:
        if self.original_df is None:
            return
        self.df = self.original_df.copy()
        self._refresh_table()
        self._set_status("Data reset to original CSV contents.")

    # ------------------------ table + columns helpers --------------------- #

    def _refresh_columns(self) -> None:
        self.column_combo.clear()
        if self.df is not None:
            self.column_combo.addItems(list(self.df.columns))

    def _refresh_table(
        self,
        *,
        imputed_col: Optional[str] = None,
        imputed_indices: Optional[List[int]] = None,
    ) -> None:
        self.table.clear()
        if self.df is None:
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            return

        df = self.df
        rows = min(len(df), self.MAX_PREVIEW_ROWS)
        cols = min(len(df.columns), self.MAX_PREVIEW_COLS)

        self.table.setRowCount(rows)
        self.table.setColumnCount(cols)
        self.table.setHorizontalHeaderLabels(list(df.columns[:cols]))

        imputed_indices_set = set(imputed_indices or [])
        highlight_col_idx = None
        if imputed_col is not None and imputed_col in df.columns:
            highlight_col_idx = list(df.columns).index(imputed_col)
            if highlight_col_idx >= cols:
                highlight_col_idx = None

        for r in range(rows):
            for c in range(cols):
                val = df.iat[r, c]
                text = "" if pd.isna(val) else str(val)
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() ^ Qt.ItemIsEditable)
                # highlight imputed cells
                if (
                    highlight_col_idx is not None
                    and c == highlight_col_idx
                    and r in imputed_indices_set
                ):
                    item.setBackground(Qt.darkCyan)
                self.table.setItem(r, c, item)

        self.table.resizeColumnsToContents()

    # ----------------------------- imputation ----------------------------- #

    def _on_apply_imputation(self) -> None:
        if self.df is None:
            QMessageBox.warning(self, "No data", "Please load a CSV file first.")
            return

        col_name = self.column_combo.currentText().strip()
        method = self.method_combo.currentText().strip()

        if not col_name:
            QMessageBox.warning(
                self, "Missing column", "Please select a column to impute."
            )
            return
        if not method:
            QMessageBox.warning(
                self, "Missing method", "Please select an imputation method."
            )
            return

        if col_name not in self.df.columns:
            QMessageBox.critical(
                self,
                "Column not found",
                f"Column '{col_name}' no longer exists in the DataFrame.",
            )
            return

        try:
            series = self.df[col_name].copy()
            original_missing_indices = series[series.isna()].index.tolist()
            if not original_missing_indices:
                QMessageBox.information(
                    self,
                    "No missing values",
                    f"Column '{col_name}' has no missing values to impute.",
                )
                self._set_status(f"No missing values in column '{col_name}'.")
                return

            is_numeric = pd.api.types.is_numeric_dtype(series)

            # --- basic methods --- #
            if method == "Mean":
                if not is_numeric:
                    raise ValueError(
                        "Mean imputation is only applicable to numeric columns."
                    )
                fill_value = series.mean()
                if pd.isna(fill_value):
                    raise ValueError(
                        f"Cannot compute mean for column '{col_name}' (all values missing?)."
                    )
                series = series.fillna(fill_value)

            elif method == "Median":
                if not is_numeric:
                    raise ValueError(
                        "Median imputation is only applicable to numeric columns."
                    )
                fill_value = series.median()
                if pd.isna(fill_value):
                    raise ValueError(
                        f"Cannot compute median for column '{col_name}' (all values missing?)."
                    )
                series = series.fillna(fill_value)

            elif method == "Mode":
                modes = series.mode(dropna=True)
                if modes.empty:
                    raise ValueError(
                        f"Cannot compute mode for column '{col_name}' (no valid values)."
                    )
                fill_value = modes.iloc[0]
                series = series.fillna(fill_value)

            elif method == "Constant Value":
                const_text = self.constant_edit.text()
                if const_text == "" and is_numeric:
                    raise ValueError("Please enter a constant numeric value.")
                if is_numeric:
                    try:
                        const_value = float(const_text)
                    except Exception:
                        raise ValueError(
                            f"Constant '{const_text}' cannot be converted to a numeric value."
                        )
                else:
                    const_value = const_text
                series = series.fillna(const_value)

            elif method == "Forward Fill (ffill)":
                series = series.ffill()

            elif method == "Backward Fill (bfill)":
                series = series.bfill()

            elif method == "Linear Interpolation":
                if not is_numeric:
                    raise ValueError(
                        "Linear interpolation is only applicable to numeric columns."
                    )
                series = series.astype(float).interpolate(
                    method="linear", limit_direction="both"
                )

            elif method == "Random Sample":
                valid = series.dropna().values
                if valid.size == 0:
                    raise ValueError(
                        f"No observed values to sample from in column '{col_name}'."
                    )
                rng = np.random.default_rng()
                for idx in original_missing_indices:
                    series.at[idx] = rng.choice(valid)

            # --- advanced methods: KNN / Iterative --- #
            elif method in {
                "KNN Imputer",
                "Iterative Imputer (MICE)",
                "Iterative Imputer (HistGradientBoostingRegressor)",
            }:
                # we work on numeric block
                df_numeric = self.df.select_dtypes(include=["number"]).copy()
                if col_name not in df_numeric.columns:
                    # attempt numeric coerce for this column
                    coerced = pd.to_numeric(self.df[col_name], errors="coerce")
                    if coerced.notna().any():
                        df_numeric[col_name] = coerced
                    else:
                        raise ValueError(
                            f"Column '{col_name}' is not numeric and could not be coerced. "
                            f"These imputation methods operate on numeric blocks."
                        )

                if df_numeric.shape[1] < 1:
                    raise ValueError(
                        "No usable numeric columns found for KNN / Iterative imputation."
                    )

                # Build imputer
                if method == "KNN Imputer":
                    imputer = KNNImputer(n_neighbors=5, weights="uniform")
                else:
                    estimator = None
                    if method == "Iterative Imputer (HistGradientBoostingRegressor)":
                        estimator = HistGradientBoostingRegressor(random_state=0)
                    imputer = IterativeImputer(
                        estimator=estimator,
                        max_iter=10,
                        random_state=0,
                        sample_posterior=False,
                        verbose=0,
                    )

                imputed_array = imputer.fit_transform(df_numeric)
                df_imputed = pd.DataFrame(
                    imputed_array, columns=df_numeric.columns, index=df_numeric.index
                )

                series = df_imputed[col_name]

            else:
                raise ValueError(f"Unknown imputation method: {method}")

            # assign back
            self.df[col_name] = series

            # update preview
            self._refresh_table(
                imputed_col=col_name, imputed_indices=original_missing_indices
            )
            self._set_status(
                f"Successfully imputed column '{col_name}' using {method}.",
                success=True,
            )
            QMessageBox.information(
                self,
                "Imputation successful",
                f"Column '{col_name}' was imputed using:\n{method}",
            )

        except ValueError as ve:
            QMessageBox.warning(
                self,
                "Imputation error",
                str(ve),
            )
            self._set_status(f"Imputation error: {ve}", error=True)
        except Exception as e:
            # debug print for terminal use
            print(
                f"[CSVImputationApp] Unexpected error during imputation: {type(e).__name__}: {e}"
            )
            QMessageBox.critical(
                self,
                "Unexpected error",
                f"An unexpected error occurred during imputation:\n{type(e).__name__}: {e}",
            )
            self._set_status("Unexpected error during imputation.", error=True)

    # ----------------------------- misc ----------------------------------- #

    def _on_about(self) -> None:
        QMessageBox.information(
            self,
            "About · CSV Imputation",
            "CSV Imputation (Qt version)\n\n"
            "• Load a CSV file and select a column.\n"
            "• Choose a classical or ML-based imputation method.\n"
            "• Preview imputed cells highlighted in the table.\n"
            "• Save the imputed dataset to a new CSV file.",
        )


# Standalone test harness
if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)
    w = CSVImputationApp()
    w.resize(980, 640)
    w.show()
    sys.exit(app.exec())
