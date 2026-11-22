"""Light Modern Analytics design system for BPIC17 Analyzer.

Provides palette constants, a full QSS stylesheet string, and a helper
to apply the stylesheet to a QApplication instance.
"""
from __future__ import annotations

from PySide6.QtWidgets import QApplication

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
PALETTE: dict[str, str] = {
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "primary_press": "#1E40AF",
    "sidebar": "#172554",
    "sidebar_hover": "#1E3A8A",
    "sidebar_active": "#2563EB",
    "sidebar_active_border": "#60A5FA",
    "bg": "#F5F7FB",
    "surface": "#FFFFFF",
    "text": "#172033",
    "text_secondary": "#64748B",
    "text_muted": "#94A3B8",
    "border": "#E2E8F0",
    "success": "#16A34A",
    "warning": "#D97706",
    "error": "#DC2626",
    "disabled_bg": "#F1F5F9",
    "disabled_text": "#94A3B8",
    "selection": "#DBEAFE",
    "selection_text": "#1E3A8A",
    "alt_row": "#F8FAFC",
    "header_bg": "#F1F5F9",
    "tab_active": "#2563EB",
    "tab_active_text": "#FFFFFF",
    "tab_inactive": "#F1F5F9",
    "tab_inactive_text": "#64748B",
    "progress_chunk": "#2563EB",
    "progress_bg": "#E2E8F0",
    "scrollbar_handle": "#CBD5E1",
    "scrollbar_handle_hover": "#94A3B8",
    "scrollbar_bg": "#F1F5F9",
    "groupbox_title": "#172033",
}

P = PALETTE


def get_stylesheet() -> str:
    """Return the full QSS stylesheet string for the application."""
    return f"""
/* ============================================================
   BASE
   ============================================================ */
QMainWindow, QWidget {{
    background-color: {P["bg"]};
    color: {P["text"]};
    font-family: "Segoe UI", -apple-system, "Arial", sans-serif;
    font-size: 10pt;
}}

QMainWindow::separator {{
    background: {P["border"]};
    width: 1px;
    height: 1px;
}}

/* ============================================================
   CENTRAL WIDGET / CONTENT AREA
   ============================================================ */
QWidget#contentArea {{
    background-color: {P["bg"]};
}}

/* ============================================================
   SIDEBAR (navigationList)
   ============================================================ */
QListWidget#navigationList {{
    background-color: {P["sidebar"]};
    border: none;
    color: #CBD5E1;
    font-size: 10pt;
    font-weight: 500;
    padding: 6px 0px;
    outline: none;
}}

QListWidget#navigationList::item {{
    padding: 10px 18px 10px 18px;
    border-left: 4px solid transparent;
    color: #CBD5E1;
    margin: 1px 0px;
}}

QListWidget#navigationList::item:hover {{
    background-color: {P["sidebar_hover"]};
    color: #FFFFFF;
    border-left: 4px solid #3B82F6;
}}

QListWidget#navigationList::item:selected,
QListWidget#navigationList::item:selected:!active {{
    background-color: {P["sidebar_active"]};
    color: #FFFFFF;
    border-left: 4px solid {P["sidebar_active_border"]};
    font-weight: 600;
}}

QListWidget#navigationList::item:selected:hover {{
    background-color: {P["primary_hover"]};
}}

/* ============================================================
   STATUS BAR
   ============================================================ */
QStatusBar {{
    background-color: {P["surface"]};
    border-top: 1px solid {P["border"]};
    color: {P["text_secondary"]};
    font-size: 9pt;
    padding: 2px 10px;
}}

QStatusBar QLabel {{
    padding: 2px 8px;
    color: {P["text_secondary"]};
    background: transparent;
}}

/* ============================================================
   MENU BAR
   ============================================================ */
QMenuBar {{
    background-color: {P["surface"]};
    border-bottom: 1px solid {P["border"]};
    color: {P["text"]};
    padding: 2px 6px;
}}

QMenuBar::item {{
    padding: 4px 10px;
    border-radius: 4px;
}}

QMenuBar::item:selected {{
    background-color: {P["selection"]};
    color: {P["primary"]};
}}

QMenu {{
    background-color: {P["surface"]};
    border: 1px solid {P["border"]};
    border-radius: 8px;
    padding: 4px;
    color: {P["text"]};
}}

QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {P["selection"]};
    color: {P["primary"]};
}}

QMenu::separator {{
    height: 1px;
    background: {P["border"]};
    margin: 4px 8px;
}}

/* ============================================================
   SCROLL AREAS
   ============================================================ */
QScrollArea {{
    border: none;
    background-color: {P["bg"]};
}}

QScrollArea > QWidget > QWidget {{
    background-color: {P["bg"]};
}}

/* ============================================================
   GROUP BOX
   ============================================================ */
QGroupBox {{
    background-color: {P["surface"]};
    border: 1px solid {P["border"]};
    border-radius: 8px;
    margin-top: 12px;
    padding: 12px 14px 12px 14px;
    font-weight: 600;
    color: {P["text"]};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: 0px;
    padding: 0 6px;
    color: {P["primary"]};
    font-size: 9.5pt;
    font-weight: 600;
    background-color: {P["surface"]};
}}

/* ============================================================
   LABELS
   ============================================================ */
QLabel {{
    color: {P["text"]};
    background: transparent;
}}

/* ============================================================
   BUTTONS
   ============================================================ */
QPushButton {{
    background-color: {P["primary"]};
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 7px 18px;
    font-size: 9.5pt;
    font-weight: 600;
    min-height: 20px;
}}

QPushButton:hover {{
    background-color: {P["primary_hover"]};
}}

QPushButton:pressed {{
    background-color: {P["primary_press"]};
}}

QPushButton:disabled {{
    background-color: {P["disabled_bg"]};
    color: {P["disabled_text"]};
    border: 1px solid {P["border"]};
}}

/* ============================================================
   PROGRESS BAR
   ============================================================ */
QProgressBar {{
    background-color: {P["progress_bg"]};
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
    color: transparent;
}}

QProgressBar::chunk {{
    background-color: {P["progress_chunk"]};
    border-radius: 3px;
}}

/* ============================================================
   LINE EDIT / SEARCH
   ============================================================ */
QLineEdit {{
    background-color: {P["surface"]};
    border: 1px solid {P["border"]};
    border-radius: 6px;
    padding: 6px 12px;
    color: {P["text"]};
    font-size: 9.5pt;
    selection-background-color: {P["selection"]};
    selection-color: {P["selection_text"]};
}}

QLineEdit:focus {{
    border: 1.5px solid {P["primary"]};
}}

QLineEdit:disabled {{
    background-color: {P["disabled_bg"]};
    color: {P["disabled_text"]};
}}

/* ============================================================
   COMBO BOX
   ============================================================ */
QComboBox {{
    background-color: {P["surface"]};
    border: 1px solid {P["border"]};
    border-radius: 6px;
    padding: 6px 12px;
    color: {P["text"]};
    font-size: 9.5pt;
    min-width: 160px;
}}

QComboBox:hover {{
    border: 1.5px solid {P["primary"]};
}}

QComboBox:disabled {{
    background-color: {P["disabled_bg"]};
    color: {P["disabled_text"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox QAbstractItemView {{
    background-color: {P["surface"]};
    border: 1px solid {P["border"]};
    border-radius: 6px;
    selection-background-color: {P["selection"]};
    selection-color: {P["selection_text"]};
    padding: 4px;
}}

/* ============================================================
   CHECK BOX
   ============================================================ */
QCheckBox {{
    spacing: 8px;
    color: {P["text"]};
    font-size: 9.5pt;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1.5px solid {P["border"]};
    border-radius: 4px;
    background-color: {P["surface"]};
}}

QCheckBox::indicator:checked {{
    background-color: {P["primary"]};
    border-color: {P["primary"]};
}}

QCheckBox::indicator:hover {{
    border-color: {P["primary"]};
}}

/* ============================================================
   TAB WIDGET / TAB BAR
   ============================================================ */
QTabWidget::pane {{
    border: 1px solid {P["border"]};
    border-radius: 0px 8px 8px 8px;
    background-color: {P["surface"]};
    top: -1px;
}}

QTabBar {{
    background: transparent;
}}

QTabBar::tab {{
    background-color: {P["tab_inactive"]};
    color: {P["tab_inactive_text"]};
    padding: 7px 18px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-size: 9.5pt;
    font-weight: 500;
    border: 1px solid {P["border"]};
    border-bottom: none;
}}

QTabBar::tab:hover {{
    background-color: {P["selection"]};
    color: {P["primary"]};
}}

QTabBar::tab:selected {{
    background-color: {P["tab_active"]};
    color: {P["tab_active_text"]};
    font-weight: 600;
    border-color: {P["tab_active"]};
}}

/* ============================================================
   TABLE VIEW
   ============================================================ */
QTableView {{
    background-color: {P["surface"]};
    alternate-background-color: {P["alt_row"]};
    gridline-color: {P["border"]};
    border: 1px solid {P["border"]};
    border-radius: 6px;
    color: {P["text"]};
    selection-background-color: {P["selection"]};
    selection-color: {P["selection_text"]};
    font-size: 9.5pt;
}}

QTableView::item {{
    padding: 5px 8px;
    border: none;
}}

QTableView::item:selected {{
    background-color: {P["selection"]};
    color: {P["selection_text"]};
}}

QHeaderView::section {{
    background-color: {P["header_bg"]};
    color: {P["text_secondary"]};
    padding: 6px 8px;
    border: none;
    border-right: 1px solid {P["border"]};
    border-bottom: 1px solid {P["border"]};
    font-weight: 600;
    font-size: 9pt;
}}

QHeaderView::section:first {{
    border-top-left-radius: 6px;
}}

QHeaderView::section:last {{
    border-right: none;
    border-top-right-radius: 6px;
}}

/* ============================================================
   PLAIN TEXT EDIT
   ============================================================ */
QPlainTextEdit {{
    background-color: {P["alt_row"]};
    border: 1px solid {P["border"]};
    border-radius: 6px;
    padding: 6px 8px;
    color: {P["text"]};
    font-size: 9pt;
    selection-background-color: {P["selection"]};
}}

/* ============================================================
   SPLITTER
   ============================================================ */
QSplitter::handle {{
    background-color: {P["border"]};
}}

QSplitter::handle:horizontal {{
    width: 2px;
}}

QSplitter::handle:vertical {{
    height: 2px;
}}

/* ============================================================
   SCROLL BAR
   ============================================================ */
QScrollBar:vertical {{
    background: {P["scrollbar_bg"]};
    width: 8px;
    border-radius: 4px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {P["scrollbar_handle"]};
    border-radius: 4px;
    min-height: 24px;
}}

QScrollBar::handle:vertical:hover {{
    background: {P["scrollbar_handle_hover"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: {P["scrollbar_bg"]};
    height: 8px;
    border-radius: 4px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background: {P["scrollbar_handle"]};
    border-radius: 4px;
    min-width: 24px;
}}

QScrollBar::handle:horizontal:hover {{
    background: {P["scrollbar_handle_hover"]};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ============================================================
   FORM LAYOUT LABELS
   ============================================================ */
QFormLayout QLabel {{
    color: {P["text_secondary"]};
    font-size: 9.5pt;
}}
"""


def apply_to_app(app: QApplication) -> None:
    """Apply the Light Modern Analytics stylesheet to the given QApplication."""
    app.setStyleSheet(get_stylesheet())
