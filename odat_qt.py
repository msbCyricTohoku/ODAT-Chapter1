"""
ODAT – Open-source Disease Analyzer Toolkit (Qt, PySide6)
"""

from __future__ import annotations

import os
import sys
from importlib import import_module
from typing import Dict, List, Tuple

from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import (
    QPainter,
    QLinearGradient,
    QRadialGradient,
    QColor,
    QFont,
    QPixmap,
    QIcon,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QStatusBar,
    QListWidget,
    QListWidgetItem,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QSpacerItem,
    QSizePolicy,
    QButtonGroup,
    QLineEdit,
    QMessageBox,
)

from ui_theme import (
    PALETTE,
    apply_theme,
    mix,
    brighten,
    pulse,
    toggle_theme_mode,
    get_current_theme_mode,
)

TOOL_REGISTRY: List[Dict[str, str]] = [
    {
        "label": "Clean Long Format",
        "module": "tools.tool_1_clean_long_format",
        "class": "App",
        "tooltip": "Clean long-format CSVs",
    },
    {
        "label": "Combine CSV",
        "module": "tools.tool_2_combine_csv",
        "class": "CSVCombinerApp",
        "tooltip": "Merge multiple CSV files",
    },
    {
        "label": "Remove Duplicates",
        "module": "tools.tool_3_remove_duplicates",
        "class": "RemoveDuplicatesApp",
        "tooltip": "Drop duplicate rows",
    },
    {
        "label": "Drop Columns",
        "module": "tools.tool_4_drop_columns",
        "class": "DropColumnsApp",
        "tooltip": "Remove unwanted columns",
    },
    {
        "label": "Unify UTF-8",
        "module": "tools.tool_5_unify_utf8",
        "class": "CSVEncodingConverter",
        "tooltip": "Fix encodings to UTF-8",
    },
    {
        "label": "ICD9 Builder",
        "module": "tools.tool_6_icd9_builder",
        "class": "ICD9App",
        "tooltip": "ICD9 mapping/support",
    },
    {
        "label": "Match Keys",
        "module": "tools.tool_7_match_keys",
        "class": "CSVMatcherApp",
        "tooltip": "Join / match CSV keys",
    },
    {
        "label": "Clean DB++",
        "module": "tools.tool_8_clean_db_plus_plus",
        "class": "CSVCleanerApp",
        "tooltip": "Advanced cleaning",
    },
    {
        "label": "Clean All Zeros",
        "module": "tools.tool_9_clean_all_zeros",
        "class": "App",
        "tooltip": "Remove empty/zero rows",
    },
    {
        "label": "CSV Imputation",
        "module": "tools.tool_10_csv_imputation",
        "class": "CSVImputationApp",
        "tooltip": "Simple missing-data imputation",
    },
]


# ---------------------------- Custom header bar --------------------------- #


class HeaderBar(QFrame):
    """Top gradient bar with app title, status text, and quick actions."""

    themeToggleRequested = Signal()
    aboutRequested = Signal()
    quitRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("HeaderBar")
        self.setMinimumHeight(110)
        self.setMaximumHeight(140)
        self.theme_button: QPushButton | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(0)

        left = QVBoxLayout()
        left.setSpacing(4)

        self.title_label = QLabel("ODAT – Open-source Disease Analyzer Toolkit", self)
        self.title_label.setObjectName("AppTitle")

        self.subtitle_label = QLabel(
            "Polished workflows for every stage of your CSV cleanup pipeline.",
            self,
        )
        self.subtitle_label.setObjectName("AppSubtitle")
        self.subtitle_label.setWordWrap(True)

        left.addWidget(self.title_label)
        left.addWidget(self.subtitle_label)
        left.addStretch(1)

        right = QVBoxLayout()
        right.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.status_label = QLabel("Workspace ready", self)
        self.status_label.setObjectName("HeaderStatus")

        # Small pill-style actions: theme toggle / about / quit
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        self.theme_button = QPushButton("Dark mode", self)
        self.theme_button.setObjectName("HeaderActionButton")
        self.theme_button.setCheckable(True)
        self.theme_button.setChecked(True)
        self.theme_button.setCursor(Qt.PointingHandCursor)
        self.theme_button.clicked.connect(self._on_theme_button_clicked)
        btn_row.addWidget(self.theme_button)

        about_btn = QPushButton("About", self)
        about_btn.setObjectName("HeaderActionButton")
        about_btn.setCursor(Qt.PointingHandCursor)
        about_btn.clicked.connect(self.aboutRequested)
        btn_row.addWidget(about_btn)

        quit_btn = QPushButton("Quit", self)
        quit_btn.setObjectName("HeaderActionButton")
        quit_btn.setCursor(Qt.PointingHandCursor)
        quit_btn.clicked.connect(self.quitRequested)
        btn_row.addWidget(quit_btn)

        right.addWidget(self.status_label)
        right.addLayout(btn_row)
        right.addStretch(1)

        layout.addLayout(left, 1)
        layout.addLayout(right, 0)

    def _on_theme_button_clicked(self) -> None:
        self.themeToggleRequested.emit()

    def update_theme_indicator(self, mode: str) -> None:
        """Update the theme button label / tooltip based on active mode."""
        mode = (mode or "dark").lower()
        if not self.theme_button:
            return
        if mode == "dark":
            self.theme_button.setText("Dark mode")
            self.theme_button.setChecked(True)
            self.theme_button.setToolTip("Switch to light theme")
        else:
            self.theme_button.setText("Light mode")
            self.theme_button.setChecked(False)
            self.theme_button.setToolTip("Switch to dark theme")

    # Pretty gradient + blobs
    def paintEvent(self, event) -> None:  # type: ignore[override]
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # Base horizontal gradient
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(
            0.0, QColor(mix(PALETTE["accent_dark"], PALETTE["app_bg"], 0.35))
        )
        grad.setColorAt(0.4, QColor(mix(PALETTE["accent"], PALETTE["app_bg"], 0.65)))
        grad.setColorAt(1.0, QColor(PALETTE["app_bg"]))

        painter.fillRect(self.rect(), grad)

        # Neon orb on right
        orb = QRadialGradient(w - int(w * 0.15), int(h * 0.1), int(w * 0.5))
        orb.setColorAt(0.0, QColor(PALETTE["accent_light"]))
        orb.setColorAt(0.35, QColor(mix(PALETTE["accent_light"], "#000000", 0.4)))
        orb.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(self.rect(), orb)

        # Slight glow on left
        orb2 = QRadialGradient(int(w * 0.15), int(h * 0.8), int(w * 0.7))
        orb2.setColorAt(0.0, QColor(120, 255, 214, 120))
        orb2.setColorAt(0.4, QColor(120, 255, 214, 40))
        orb2.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(self.rect(), orb2)


# ----------------------------- Main window -------------------------------- #


class ODATMainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("ODAT – Open-source Disease Analyzer Toolkit")
        self.resize(1280, 800)
        self.setMinimumSize(980, 640)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(base_dir, "iresources/mage.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # State
        self.current_tool_widget: QWidget | None = None
        self._tool_cache: Dict[Tuple[str, str], type] = {}
        self.sidebar_buttons: Dict[str, QPushButton] = {}
        self.sidebar_tooltips: Dict[str, str] = {}
        self.active_module: str | None = None
        self.history: List[str] = []

        # Widgets that need later access
        self.sidebar_search_edit: QLineEdit | None = None
        self.sidebar_search_status: QLabel | None = None
        self.tool_meta_label: QLabel | None = None
        self.tool_placeholder: QWidget | None = None

        # Build UI
        self._build_central_layout()
        self._build_status_bar()
        self._wire_header_actions()
        self._update_tool_meta_theme()

        # Default status
        self.set_status("Ready")

    # ---- Layout ---- #

    def _build_central_layout(self) -> None:
        central = QWidget(self)
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)

        # Header
        self.header = HeaderBar(central)
        central_layout.addWidget(self.header, 0)

        # Middle area: sidebar + content
        body_shell = QFrame(central)
        body_shell.setObjectName("ContentShell")
        body_layout = QHBoxLayout(body_shell)
        body_layout.setContentsMargins(18, 12, 18, 18)
        body_layout.setSpacing(16)

        self._build_sidebar(body_shell, body_layout)
        self._build_content(body_shell, body_layout)

        central_layout.addWidget(body_shell, 1)

        self.setCentralWidget(central)

    def _build_sidebar(self, parent: QWidget, layout: QHBoxLayout) -> None:
        sidebar = QFrame(parent)
        sidebar.setObjectName("Sidebar")
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(18, 16, 18, 16)
        sb_layout.setSpacing(10)

        # Logo / title row
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        image_path = os.path.join(base_dir, "resources/image.png")
        if os.path.exists(image_path):
            pix = QPixmap(image_path)
            if not pix.isNull():
                pix = pix.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                logo = QLabel(sidebar)
                logo.setPixmap(pix)
                logo.setFixedSize(40, 40)
                top_row.addWidget(logo)

        title_col = QVBoxLayout()
        title_label = QLabel("ODAT", sidebar)
        title_label.setStyleSheet("font-size: 17px; font-weight: 700;")
        subtitle_label = QLabel("One stop for clean, analysis-ready data", sidebar)
        subtitle_label.setObjectName("SidebarMiniLabel")
        subtitle_label.setWordWrap(True)
        title_col.addWidget(title_label)
        title_col.addWidget(subtitle_label)
        top_row.addLayout(title_col)

        sb_layout.addLayout(top_row)
        sb_layout.addSpacing(6)

        # Sidebar search
        search_edit = QLineEdit(sidebar)
        search_edit.setObjectName("SidebarSearch")
        search_edit.setPlaceholderText("Search tools…")
        search_edit.textChanged.connect(self._filter_tools)
        sb_layout.addWidget(search_edit)
        self.sidebar_search_edit = search_edit

        search_status = QLabel("", sidebar)
        search_status.setObjectName("SidebarSearchStatus")
        sb_layout.addWidget(search_status)
        self.sidebar_search_status = search_status

        # Scrollable tool buttons
        scroll = QScrollArea(sidebar)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(4)

        self.sidebar_group = QButtonGroup(self)
        self.sidebar_group.setExclusive(True)

        for tool in TOOL_REGISTRY:
            module = tool["module"]
            class_name = tool["class"]
            label = tool["label"]
            tooltip = tool["tooltip"]

            btn = QPushButton(label, container)
            btn.setObjectName("SidebarButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(tooltip)
            btn.setMinimumHeight(30)

            # Avoid late-binding issues
            btn.clicked.connect(
                lambda _checked, m=module, c=class_name: self.show_tool(m, c)
            )

            vbox.addWidget(btn)
            self.sidebar_group.addButton(btn)
            self.sidebar_buttons[module] = btn
            self.sidebar_tooltips[module] = tooltip

        vbox.addStretch(1)
        container.setLayout(vbox)
        scroll.setWidget(container)
        sb_layout.addWidget(scroll, 1)

        # Info / history card
        info_card = QFrame(sidebar)
        info_card.setObjectName("InfoCard")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(12, 10, 12, 10)
        info_layout.setSpacing(6)

        self.history_button = QPushButton("History", info_card)
        self.history_button.setObjectName("HistoryButton")
        self.history_button.setCursor(Qt.PointingHandCursor)
        self.history_button.clicked.connect(self.show_history)
        info_layout.addWidget(self.history_button, 0, Qt.AlignLeft)

        self.tool_title_label = QLabel("No tool selected", info_card)
        self.tool_title_label.setObjectName("ToolTitle")
        self.tool_description_label = QLabel(
            "Select a tool from the left to preview its purpose.", info_card
        )
        self.tool_description_label.setObjectName("ToolDescription")
        self.tool_description_label.setWordWrap(True)

        self.tool_meta_label = QLabel("", info_card)
        self.tool_meta_label.setObjectName("ToolMeta")
        self.tool_meta_label.setWordWrap(True)

        info_layout.addWidget(self.tool_title_label)
        info_layout.addWidget(self.tool_description_label)
        info_layout.addWidget(self.tool_meta_label)

        sb_layout.addWidget(info_card, 0)

        layout.addWidget(sidebar, 0)

    def _build_content(self, parent: QWidget, layout: QHBoxLayout) -> None:
        content_card = QFrame(parent)
        content_card.setObjectName("ContentCard")
        card_layout = QVBoxLayout(content_card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)

        tool_body = QFrame(content_card)
        tool_body.setObjectName("ToolBody")
        tool_layout = QVBoxLayout(tool_body)
        tool_layout.setContentsMargins(16, 14, 16, 16)
        tool_layout.setSpacing(10)

        # Placeholder
        placeholder = QWidget(tool_body)
        ph_layout = QVBoxLayout(placeholder)
        ph_layout.setAlignment(Qt.AlignCenter)
        placeholder_emoji = QLabel("✨", placeholder)
        placeholder_emoji.setObjectName("PlaceholderEmoji")
        placeholder_emoji.setAlignment(Qt.AlignHCenter)
        ph_layout.addWidget(placeholder_emoji)

        ph_title = QLabel("Select a tool from the left to get started.", placeholder)
        ph_title.setAlignment(Qt.AlignHCenter)
        ph_title.setStyleSheet("font-size: 13px; font-weight: 600;")
        ph_sub = QLabel(
            "Each workflow opens here with contextual guidance and live status updates.",
            placeholder,
        )
        ph_sub.setAlignment(Qt.AlignHCenter)
        ph_sub.setWordWrap(True)
        ph_sub.setStyleSheet(f"color: {PALETTE['text_secondary']};")

        ph_layout.addWidget(ph_title)
        ph_layout.addWidget(ph_sub)

        tool_layout.addWidget(placeholder, 1)
        card_layout.addWidget(tool_body, 1)

        self.tool_shell = tool_body
        self.tool_shell_layout = tool_layout
        self.tool_placeholder = placeholder

        layout.addWidget(content_card, 1)

    def _build_status_bar(self) -> None:
        sb = QStatusBar(self)
        sb.setSizeGripEnabled(False)

        self.status_led = QLabel("●", self)
        self.status_led.setObjectName("StatusLed")
        self.status_text = QLabel("Ready", self)
        self.status_meta = QLabel("Crafted for ODAT analysts", self)

        sb.addWidget(self.status_led)
        sb.addWidget(self.status_text, 1)
        sb.addPermanentWidget(self.status_meta, 0)

        self.setStatusBar(sb)

    def _wire_header_actions(self) -> None:
        # Connect header quick actions to main-window slots
        self.header.themeToggleRequested.connect(self._toggle_theme)
        self.header.aboutRequested.connect(self.show_about_dialog)
        self.header.quitRequested.connect(self.close)
        # Ensure header button reflects current theme at startup
        self.header.update_theme_indicator(get_current_theme_mode())

    def _update_tool_meta_theme(self) -> None:
        mode = get_current_theme_mode().capitalize()
        if self.tool_meta_label is not None:
            self.tool_meta_label.setText(f"{len(TOOL_REGISTRY)} tools • {mode} theme")

    # ---- Tool loading ---- #

    def show_tool(self, module_path: str, class_name: str) -> None:
        # Clear previous widget
        if self.current_tool_widget is not None:
            self.current_tool_widget.setParent(None)
            self.current_tool_widget.deleteLater()
            self.current_tool_widget = None

        # Remove placeholder
        if self.tool_placeholder is not None:
            self.tool_placeholder.setParent(None)
            self.tool_placeholder.deleteLater()
            self.tool_placeholder = None

        try:
            tool_class = self._get_tool_class(module_path, class_name)
        except Exception as exc:  # noqa: BLE001
            self._display_error(f"Error loading tool module:\n{exc}")
            self.set_status("Error loading tool module (see main area)")
            return

        try:
            widget = tool_class(self.tool_shell)  # type: ignore[call-arg]
            if not isinstance(widget, QWidget):
                raise TypeError(f"{tool_class.__name__} is not a QWidget subclass")
            self.tool_shell_layout.addWidget(widget, 1)
            self.current_tool_widget = widget
            self.set_status(f"Loaded tool: {tool_class.__name__}")
        except Exception as exc:  # noqa: BLE001
            self._display_error(f"Error initialising tool:\n{exc}")
            self.current_tool_widget = None
            self.set_status("Error loading tool (see main area)")
            return

        self._update_sidebar_state(module_path)

    def _get_tool_class(self, module_path: str, class_name: str):
        key = (module_path, class_name)
        if key in self._tool_cache:
            return self._tool_cache[key]

        module = import_module(module_path)
        tool_class = getattr(module, class_name)
        if not isinstance(tool_class, type):
            raise TypeError(f"{module_path}.{class_name} is not a class")

        self._tool_cache[key] = tool_class
        return tool_class

    def _display_error(self, message: str) -> None:
        # Clear area
        for i in reversed(range(self.tool_shell_layout.count())):
            item = self.tool_shell_layout.itemAt(i)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        error_widget = QWidget(self.tool_shell)
        vbox = QVBoxLayout(error_widget)
        vbox.setAlignment(Qt.AlignCenter)

        icon_label = QLabel("⚠️", error_widget)
        icon_label.setAlignment(Qt.AlignHCenter)
        icon_label.setStyleSheet("font-size: 36px;")
        vbox.addWidget(icon_label)

        title = QLabel("Something went wrong", error_widget)
        title.setAlignment(Qt.AlignHCenter)
        title.setStyleSheet("font-size: 14px; font-weight: 600;")
        vbox.addWidget(title)

        text = QLabel(message, error_widget)
        text.setAlignment(Qt.AlignHCenter)
        text.setWordWrap(True)
        text.setStyleSheet(f"color: {PALETTE['text_secondary']};")
        vbox.addWidget(text)

        self.tool_shell_layout.addWidget(error_widget, 1)

    # ---- Status / metadata ---- #

    def set_status(self, text: str) -> None:
        if not self.history or self.history[-1] != text:
            self.history.append(text)
            if len(self.history) > 300:
                self.history.pop(0)

        self.status_text.setText(text)
        self.statusBar().showMessage(text)

        lowered = text.lower()
        if "error" in lowered:
            colour = PALETTE["error"]
        elif any(k in lowered for k in ("loaded", "saved", "ready", "success")):
            colour = PALETTE["success"]
        else:
            colour = PALETTE["accent_light"]

        self.status_led.setStyleSheet(f"color: {colour};")
        # subtle pulse on status text
        pulse(self.status_text, color_from=PALETTE["text_secondary"], color_to=colour)

    def _update_sidebar_state(self, module: str) -> None:
        self.active_module = module

        for mod, button in self.sidebar_buttons.items():
            button.setChecked(mod == module)

        tool_meta = next((t for t in TOOL_REGISTRY if t["module"] == module), None)
        if tool_meta:
            self.tool_title_label.setText(tool_meta["label"])
            self.tool_description_label.setText(tool_meta["tooltip"])
            self.header.status_label.setText(f"{tool_meta['label']} loaded")
        else:
            self.tool_title_label.setText("No tool selected")
            self.tool_description_label.setText(
                "Select a tool from the left to preview its purpose."
            )
            self.header.status_label.setText("Workspace ready")

    # ---- History dialog ---- #

    def show_history(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Action history")
        dlg.resize(520, 420)

        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)

        list_widget = QListWidget(dlg)
        for item in self.history:
            QListWidgetItem(item, list_widget)
        layout.addWidget(list_widget, 1)

        buttons = QDialogButtonBox(dlg)
        clear_btn = buttons.addButton("Clear history", QDialogButtonBox.ActionRole)
        close_btn = buttons.addButton("Close", QDialogButtonBox.RejectRole)

        def clear_history() -> None:
            self.history.clear()
            list_widget.clear()

        clear_btn.clicked.connect(clear_history)
        close_btn.clicked.connect(dlg.reject)
        layout.addWidget(buttons, 0)

        dlg.exec()

    # ---- Header actions ---- #

    def _toggle_theme(self) -> None:
        mode = toggle_theme_mode()
        self.header.update_theme_indicator(mode)
        self._update_tool_meta_theme()
        self.header.status_label.setText(f"{mode.capitalize()} theme active")
        self.set_status(f"{mode.capitalize()} theme applied")
        self.header.update()

    def show_about_dialog(self) -> None:
        text = (
            "<b>ODAT – Open-source Disease Analyzer Toolkit</b><br>"
            "Qt workspace shell for your CSV / ICD / cleaning pipeline.<br><br>"
            "<b>Features</b><br>"
            "• Pluggable tool registry (PySide6 QWidget tools)<br>"
            "• Dark / light theme toggle<br>"
            "• Action history and status pulses<br>"
            "• Scrollable sidebar with search<br><br>"
            "Built by ODAT project."
        )
        QMessageBox.about(self, "About ODAT", text)

    # ---- Sidebar search ---- #

    def _filter_tools(self, text: str) -> None:
        text = text.strip().lower()
        visible_count = 0
        for tool in TOOL_REGISTRY:
            module = tool["module"]
            btn = self.sidebar_buttons.get(module)
            if not btn:
                continue
            match = not text or (
                text in tool["label"].lower() or text in tool["tooltip"].lower()
            )
            btn.setVisible(match)
            if match:
                visible_count += 1

        if self.sidebar_search_status is not None:
            if text:
                self.sidebar_search_status.setText(
                    f"{visible_count} tool(s) match “{text}”"
                )
            else:
                self.sidebar_search_status.setText("")

        # If active tool becomes hidden, unselect
        if self.active_module:
            current_btn = self.sidebar_buttons.get(self.active_module)
            if current_btn is not None and not current_btn.isVisible():
                current_btn.setChecked(False)


# ------------------------------- Entry point ------------------------------ #


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("ODAT – Open-source Disease Analyzer Toolkit")

    apply_theme(app)

    window = ODATMainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
