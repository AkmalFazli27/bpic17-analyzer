"""Design system for the Process Miner desktop application.

Everything visual lives here: brand constants, colour/typography/spacing
tokens and one global QSS stylesheet. Panels must not hard-code colours or
sizes; they only set ``objectName`` or the ``variant``/``role`` properties
consumed by the selectors below.
"""
from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

# ---------------------------------------------------------------------------
# Brand
# ---------------------------------------------------------------------------
APP_NAME = "Process Miner"
APP_TAGLINE = "Event log analyzer"
APP_DESCRIPTION = (
    "Aplikasi process mining umum untuk menganalisis event log XES: "
    "statistik proses, filter multi-mode, eksplorasi case & varian, "
    "process discovery, evaluasi kualitas model, dan ekspor data."
)

# ---------------------------------------------------------------------------
# Design tokens
# ---------------------------------------------------------------------------
COLORS: dict[str, str] = {
    # Brand / actions
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "primary_press": "#1E40AF",
    "primary_soft": "#DBEAFE",
    # Surfaces
    "background": "#F5F7FB",
    "surface": "#FFFFFF",
    "surface_alt": "#F8FAFC",
    "border": "#E2E8F0",
    "border_strong": "#CBD5E1",
    # Text (WCAG AA on white/background)
    "text": "#172033",
    "text_muted": "#475569",
    "text_subtle": "#526075",
    "text_on_primary": "#FFFFFF",
    # Semantic
    "success": "#15803D",
    "success_bg": "#DCFCE7",
    "warning": "#B45309",
    "warning_bg": "#FEF3C7",
    "danger": "#B91C1C",
    "danger_hover": "#991B1B",
    "danger_bg": "#FEE2E2",
    "info": "#1D4ED8",
    "info_bg": "#DBEAFE",
    # Sidebar
    "sidebar": "#172554",
    "sidebar_hover": "#1E3A8A",
    "sidebar_active": "#1D4ED8",
    "sidebar_accent": "#60A5FA",
    "sidebar_text": "#E2E8F0",
    "sidebar_text_muted": "#93C5FD",
    "sidebar_divider": "#1E3A8A",
    # Controls / tables
    "disabled_bg": "#F1F5F9",
    "disabled_text": "#94A3B8",
    "selection": "#DBEAFE",
    "selection_text": "#1E3A8A",
    "alt_row": "#F8FAFC",
    "header_bg": "#F1F5F9",
    "scrollbar_handle": "#CBD5E1",
    "scrollbar_handle_hover": "#94A3B8",
    "scrollbar_bg": "#F1F5F9",
    "focus": "#2563EB",
}

DARK_COLORS: dict[str, str] = {
    "primary": "#3B82F6",
    "primary_hover": "#60A5FA",
    "primary_press": "#2563EB",
    "primary_soft": "#1E3A8A",
    "background": "#0B1220",
    "surface": "#111827",
    "surface_alt": "#0F172A",
    "border": "#243044",
    "border_strong": "#334155",
    "text": "#E5E7EB",
    "text_muted": "#A8B3C4",
    "text_subtle": "#94A3B8",
    "text_on_primary": "#FFFFFF",
    "success": "#4ADE80",
    "success_bg": "#052E16",
    "warning": "#FBBF24",
    "warning_bg": "#451A03",
    "danger": "#F87171",
    "danger_hover": "#EF4444",
    "danger_bg": "#450A0A",
    "info": "#60A5FA",
    "info_bg": "#172554",
    "sidebar": "#0F172A",
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#1D4ED8",
    "sidebar_accent": "#60A5FA",
    "sidebar_text": "#CBD5E1",
    "sidebar_text_muted": "#94A3B8",
    "sidebar_divider": "#1E293B",
    "disabled_bg": "#1E293B",
    "disabled_text": "#64748B",
    "selection": "#1E3A8A",
    "selection_text": "#DBEAFE",
    "alt_row": "#0F172A",
    "header_bg": "#1E293B",
    "scrollbar_handle": "#334155",
    "scrollbar_handle_hover": "#475569",
    "scrollbar_bg": "transparent",
    "focus": "#60A5FA",
}

THEMES: dict[str, dict[str, str]] = {"light": COLORS, "dark": DARK_COLORS}
_active_theme = "light"


# Backwards-compatible aliases for older modules.
PALETTE: dict[str, str] = {
    **COLORS,
    "bg": COLORS["background"],
    "text_secondary": COLORS["text_subtle"],
    "text_muted": COLORS["text_subtle"],
    "error": COLORS["danger"],
    "progress_chunk": COLORS["primary"],
    "progress_bg": COLORS["border"],
    "tab_active": COLORS["primary"],
    "tab_active_text": COLORS["text_on_primary"],
    "tab_inactive": COLORS["header_bg"],
    "tab_inactive_text": COLORS["text_subtle"],
    "groupbox_title": COLORS["primary"],
}
P = PALETTE

SPACING: dict[str, int] = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24}

RADIUS: dict[str, int] = {"sm": 4, "md": 6, "lg": 10}

FONTS: dict[str, int] = {
    "page_title": 18,
    "section_title": 12,
    "subtitle": 10,
    "body": 10,
    "caption": 9,
}

FONT_FAMILY = '"Segoe UI", Arial, sans-serif'


def theme_tokens(theme: str | None = None) -> dict[str, str]:
    """Return the colour tokens for ``theme`` (or the active theme)."""
    name = theme or _active_theme
    return THEMES.get(name, COLORS)


def current_theme() -> str:
    return _active_theme


def is_dark(theme: str | None = None) -> bool:
    return (theme or _active_theme) == "dark"


def get_stylesheet(theme: str | None = None) -> str:
    """Return the single global QSS stylesheet built from the tokens."""
    c = theme_tokens(theme)
    return f"""
/* ============================================================
   BASE
   ============================================================ */
QMainWindow, QWidget {{
    background-color: {c["background"]};
    color: {c["text"]};
    font-family: {FONT_FAMILY};
    font-size: {FONTS["body"]}pt;
}}

QMainWindow::separator {{
    background: {c["border"]};
    width: 1px;
    height: 1px;
}}

QWidget#contentArea {{
    background-color: {c["background"]};
}}

QDialog {{
    background-color: {c["surface"]};
}}

/* ============================================================
   TYPOGRAPHY HELPERS
   ============================================================ */
QLabel {{
    color: {c["text"]};
    background: transparent;
}}

QLabel#pageTitle {{
    font-size: {FONTS["page_title"]}pt;
    font-weight: 700;
    color: {c["text"]};
}}

QLabel#pageSubtitle {{
    font-size: {FONTS["subtitle"]}pt;
    color: {c["text_subtle"]};
}}

QLabel#sectionTitle {{
    font-size: {FONTS["section_title"]}pt;
    font-weight: 700;
    color: {c["text"]};
}}

QLabel#sectionSubtitle {{
    font-size: {FONTS["caption"]}pt;
    color: {c["text_subtle"]};
}}

QLabel#mutedText {{
    color: {c["text_subtle"]};
    font-size: {FONTS["body"]}pt;
}}

QLabel#captionText {{
    color: {c["text_subtle"]};
    font-size: {FONTS["caption"]}pt;
}}

QLabel#valueText {{
    color: {c["text"]};
    font-weight: 600;
}}

QLabel[role="success"] {{ color: {c["success"]}; font-weight: 600; }}
QLabel[role="warning"] {{ color: {c["warning"]}; font-weight: 600; }}
QLabel[role="danger"]  {{ color: {c["danger"]}; font-weight: 600; }}
QLabel[role="info"]    {{ color: {c["info"]}; font-weight: 600; }}
QLabel[role="muted"]   {{ color: {c["text_subtle"]}; }}

QLabel#resultTitle {{
    font-size: 12pt;
    font-weight: 700;
    color: {c["text"]};
}}

QLabel#resultRule {{
    font-size: {FONTS["body"]}pt;
    color: {c["text_subtle"]};
    font-style: italic;
}}

QLabel#evidenceCount {{
    font-size: {FONTS["caption"]}pt;
    color: {c["text_subtle"]};
}}

QLabel#resultEmptyHint {{
    font-size: {FONTS["body"]}pt;
    color: {c["text_subtle"]};
    padding: 20px;
    background-color: {c["surface_alt"]};
    border: 1px dashed {c["border_strong"]};
    border-radius: {RADIUS["md"]}px;
}}

QLabel#caseCountLabel, QLabel#timelineCount {{
    color: {c["text_subtle"]};
    font-size: {FONTS["caption"]}pt;
    font-weight: 600;
    padding: 0 4px;
}}

QLabel#timelineCaseInfo {{
    color: {c["text"]};
    font-size: {FONTS["body"]}pt;
    font-weight: 600;
}}

/* ============================================================
   SIDEBAR
   ============================================================ */
QWidget#sidebar {{
    background-color: {c["sidebar"]};
}}

QWidget#sidebarHeader {{
    background-color: {c["sidebar"]};
}}

QLabel#sidebarAppName {{
    color: #FFFFFF;
    font-size: 13pt;
    font-weight: 700;
}}

QLabel#sidebarAppTagline {{
    color: {c["sidebar_text_muted"]};
    font-size: {FONTS["caption"]}pt;
    font-weight: 500;
}}

QLabel#sidebarGroupLabel {{
    color: {c["sidebar_text_muted"]};
    font-size: 8.5pt;
    font-weight: 700;
    letter-spacing: 1px;
}}

QWidget#sidebarDivider {{
    background: {c["sidebar_divider"]};
}}

QListWidget#navigationList {{
    background-color: {c["sidebar"]};
    border: none;
    color: {c["sidebar_text"]};
    font-size: {FONTS["body"]}pt;
    font-weight: 500;
    padding: 4px 0px;
    outline: none;
}}

QListWidget#navigationList::item {{
    padding: 9px 14px 9px 18px;
    border-left: 4px solid transparent;
    color: {c["sidebar_text"]};
    margin: 1px 0px;
}}

QListWidget#navigationList::item:hover {{
    background-color: {c["sidebar_hover"]};
    color: #FFFFFF;
    border-left: 4px solid {c["sidebar_accent"]};
}}

QListWidget#navigationList::item:selected,
QListWidget#navigationList::item:selected:!active {{
    background-color: {c["sidebar_active"]};
    color: #FFFFFF;
    border-left: 4px solid {c["sidebar_accent"]};
    font-weight: 700;
}}

QListWidget#navigationList::item:selected:hover {{
    background-color: {c["primary_hover"]};
}}

QListWidget#navigationList::item:disabled {{
    color: {c["sidebar_text_muted"]};
    background: transparent;
    border-left: 4px solid transparent;
}}

/* ============================================================
   MENU BAR
   ============================================================ */
QMenuBar {{
    background-color: {c["surface"]};
    border-bottom: 1px solid {c["border"]};
    color: {c["text"]};
    padding: 3px 8px;
    min-height: 28px;
}}

QMenuBar::item {{
    padding: 6px 12px;
    border-radius: 4px;
    background: transparent;
}}

QMenuBar::item:selected {{
    background-color: {c["selection"]};
    color: {c["primary"]};
}}

QMenu {{
    background-color: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: 8px;
    padding: 4px;
    color: {c["text"]};
}}

QMenu::item {{
    padding: 6px 28px 6px 12px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {c["selection"]};
    color: {c["selection_text"]};
}}

QMenu::item:disabled {{
    color: {c["disabled_text"]};
}}

QMenu::separator {{
    height: 1px;
    background: {c["border"]};
    margin: 4px 8px;
}}

/* ============================================================
   STATUS BAR
   ============================================================ */
QStatusBar {{
    background-color: {c["surface"]};
    border-top: 1px solid {c["border"]};
    color: {c["text_subtle"]};
    font-size: {FONTS["caption"]}pt;
    padding: 2px 10px;
    min-height: 26px;
}}

QStatusBar::item {{
    border: none;
}}

QStatusBar QLabel {{
    padding: 2px 8px;
    color: {c["text_subtle"]};
    background: transparent;
}}

QPushButton#filterBadge {{
    background-color: {c["surface_alt"]};
    color: {c["text_subtle"]};
    border: 1px solid {c["border"]};
    border-radius: 9px;
    padding: 1px 10px;
    font-size: {FONTS["caption"]}pt;
    font-weight: 600;
    min-height: 18px;
}}

QPushButton#filterBadge[active="true"] {{
    background-color: {c["info_bg"]};
    color: {c["info"]};
    border: 1px solid {c["primary"]};
}}

QPushButton#filterBadge:hover {{
    border: 1px solid {c["primary"]};
}}

/* ============================================================
   TOP BAR / FILTER DRAWER
   ============================================================ */
QWidget#topBar {{
    background-color: {c["surface"]};
    border-bottom: 1px solid {c["border"]};
}}

QWidget#datasetChip {{
    background-color: {c["surface_alt"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["lg"]}px;
}}

QWidget#datasetChip:hover {{
    border: 1px solid {c["primary"]};
}}

QLabel#datasetChipName {{
    color: {c["text"]};
    font-size: {FONTS["body"]}pt;
    font-weight: 700;
}}

QLabel#datasetChipCounts {{
    color: {c["text_subtle"]};
    font-size: {FONTS["caption"]}pt;
}}

QPushButton#topFilterButton {{
    background-color: {c["surface"]};
    color: {c["text"]};
    border: 1px solid {c["border_strong"]};
    border-radius: {RADIUS["lg"]}px;
    padding: 6px 14px;
    font-weight: 700;
    min-height: 22px;
}}

QPushButton#topFilterButton[hasBadge="true"] {{
    padding: 6px 38px 6px 14px;
}}

QPushButton#topFilterButton:hover {{
    background-color: {c["selection"]};
    border-color: {c["primary"]};
    color: {c["selection_text"]};
}}

QLabel#filterCountBadge {{
    background-color: {c["primary"]};
    color: {c["text_on_primary"]};
    border-radius: 9px;
    font-size: {FONTS["caption"]}pt;
    font-weight: 700;
    min-width: 18px;
    min-height: 18px;
    max-height: 18px;
}}

QPushButton#themeToggle {{
    background-color: {c["surface_alt"]};
    color: {c["text_muted"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["md"]}px;
    padding: 6px 10px;
    min-width: 34px;
    min-height: 22px;
    font-weight: 600;
}}

QPushButton#themeToggle:hover {{
    background-color: {c["selection"]};
    color: {c["selection_text"]};
    border-color: {c["primary"]};
}}

QWidget#filterDrawer {{
    background-color: {c["surface"]};
    border-left: 1px solid {c["border_strong"]};
}}

QLabel#drawerTitle {{
    color: {c["text"]};
    font-size: 14pt;
    font-weight: 700;
}}

QLabel#drawerSubtitle {{
    color: {c["text_subtle"]};
    font-size: {FONTS["body"]}pt;
}}

QPushButton#drawerClose {{
    background: transparent;
    border: 1px solid transparent;
    color: {c["text_subtle"]};
    border-radius: {RADIUS["md"]}px;
    font-size: 14pt;
    font-weight: 700;
    padding: 0px 8px;
    min-width: 24px;
    max-width: 32px;
    min-height: 26px;
}}

QPushButton#drawerClose:hover {{
    background-color: {c["danger_bg"]};
    color: {c["danger"]};
    border-color: {c["danger"]};
}}

QListWidget#drawerFilterList {{
    background-color: {c["surface_alt"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["md"]}px;
    padding: 4px;
}}

/* ============================================================
   CARDS / SECTIONS
   ============================================================ */
QWidget#sectionCard {{
    background-color: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["lg"]}px;
}}

QWidget#sectionCardBody {{
    background-color: transparent;
}}

QWidget#statCard {{
    background-color: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["lg"]}px;
}}

QWidget#statCard[accent="true"] {{
    border: 1px solid {c["primary"]};
    background-color: {c["info_bg"]};
}}

QLabel#statIcon {{
    font-size: 15pt;
    color: {c["primary"]};
}}

QLabel#statLabel {{
    font-size: {FONTS["caption"]}pt;
    color: {c["text_subtle"]};
    font-weight: 600;
}}

QLabel#statValue, QLabel[statValue="true"] {{
    font-size: 26px;
    font-weight: 700;
    color: {c["text"]};
}}

QLabel#statValue[compact="true"], QLabel[statValue="true"][compact="true"] {{
    font-size: 16px;
    font-weight: 700;
}}

QLabel#overviewStartValue, QLabel#overviewEndValue {{
    font-size: 26px;
    font-weight: 700;
    color: {c["text"]};
}}

QLabel#statSub {{
    font-size: {FONTS["caption"]}pt;
    color: {c["text_subtle"]};
}}

QWidget#emptyState {{
    background-color: {c["surface_alt"]};
    border: 1.5px dashed {c["border_strong"]};
    border-radius: {RADIUS["lg"]}px;
}}

QLabel#emptyStateIcon {{
    font-size: 24pt;
    color: {c["primary"]};
}}

QLabel#emptyStateTitle {{
    font-size: 11pt;
    font-weight: 700;
    color: {c["text"]};
}}

QLabel#emptyStateDesc {{
    font-size: {FONTS["body"]}pt;
    color: {c["text_subtle"]};
}}

QWidget#infoBanner {{
    border-radius: {RADIUS["md"]}px;
    border: 1px solid {c["border"]};
    background-color: {c["surface_alt"]};
}}

QWidget#infoBanner[level="info"] {{
    background-color: {c["info_bg"]};
    border: 1px solid {c["primary"]};
}}

QWidget#infoBanner[level="success"] {{
    background-color: {c["success_bg"]};
    border: 1px solid {c["success"]};
}}

QWidget#infoBanner[level="warning"] {{
    background-color: {c["warning_bg"]};
    border: 1px solid {c["warning"]};
}}

QWidget#infoBanner[level="danger"] {{
    background-color: {c["danger_bg"]};
    border: 1px solid {c["danger"]};
}}

QLabel#bannerIcon {{
    font-size: 11pt;
    font-weight: 700;
}}

QLabel#bannerMessage {{
    font-size: {FONTS["body"]}pt;
    color: {c["text"]};
}}

QLabel#bannerTitle {{
    font-size: {FONTS["body"]}pt;
    font-weight: 700;
    color: {c["text"]};
}}

QToolButton#bannerToggle {{
    background: transparent;
    border: none;
    color: {c["info"]};
    font-size: {FONTS["caption"]}pt;
    font-weight: 600;
    padding: 2px 4px;
}}

QToolButton#bannerToggle:hover {{
    text-decoration: underline;
}}

QLabel#membershipBadge {{
    padding: 3px 10px;
    border-radius: {RADIUS["sm"]}px;
    font-size: {FONTS["caption"]}pt;
    font-weight: 700;
    border: 1px solid {c["border"]};
    background-color: {c["surface_alt"]};
    color: {c["text_subtle"]};
}}

QLabel#membershipBadge[state="pass"] {{
    background-color: {c["success_bg"]};
    color: {c["success"]};
    border: 1px solid {c["success"]};
}}

QLabel#membershipBadge[state="fail"] {{
    background-color: {c["danger_bg"]};
    color: {c["danger"]};
    border: 1px solid {c["danger"]};
}}

QLabel#membershipBadge[state="pending"] {{
    background-color: {c["surface_alt"]};
    color: {c["text_subtle"]};
    border: 1px solid {c["border"]};
}}

/* ============================================================
   GROUP BOX (kept for widget compatibility)
   ============================================================ */
QGroupBox {{
    background-color: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["lg"]}px;
    margin-top: 12px;
    padding: 12px 14px 12px 14px;
    font-weight: 600;
    color: {c["text"]};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: 0px;
    padding: 0 6px;
    color: {c["primary"]};
    font-size: {FONTS["caption"]}pt;
    font-weight: 700;
    background-color: {c["surface"]};
}}

/* ============================================================
   BUTTONS
   ============================================================ */
QPushButton {{
    background-color: {c["surface"]};
    color: {c["text"]};
    border: 1px solid {c["border_strong"]};
    border-radius: {RADIUS["md"]}px;
    padding: 7px 16px;
    font-size: {FONTS["body"]}pt;
    font-weight: 600;
    min-height: 20px;
}}

QPushButton:hover {{
    background-color: {c["surface_alt"]};
    border: 1px solid {c["primary"]};
    color: {c["primary"]};
}}

QPushButton:pressed {{
    background-color: {c["selection"]};
    border: 1px solid {c["primary_press"]};
}}

QPushButton:focus {{
    border: 2px solid {c["primary"]};
}}

QPushButton:disabled {{
    background-color: {c["disabled_bg"]};
    color: {c["disabled_text"]};
    border: 1px solid {c["border"]};
}}

QPushButton[variant="primary"] {{
    background-color: {c["primary"]};
    color: {c["text_on_primary"]};
    border: 1px solid {c["primary"]};
}}

QPushButton[variant="primary"]:hover {{
    background-color: {c["primary_hover"]};
    border: 1px solid {c["primary_hover"]};
    color: {c["text_on_primary"]};
}}

QPushButton[variant="primary"]:pressed {{
    background-color: {c["primary_press"]};
    border: 1px solid {c["primary_press"]};
}}

QPushButton[variant="primary"]:focus {{
    border: 2px solid {c["primary_press"]};
}}

QPushButton[variant="primary"]:disabled {{
    background-color: {c["disabled_bg"]};
    color: {c["disabled_text"]};
    border: 1px solid {c["border"]};
}}

QPushButton[variant="danger"] {{
    background-color: {c["surface"]};
    color: {c["danger"]};
    border: 1px solid {c["danger"]};
}}

QPushButton[variant="danger"]:hover {{
    background-color: {c["danger_bg"]};
    border: 1px solid {c["danger"]};
    color: {c["danger_hover"]};
}}

QPushButton[variant="danger"]:pressed {{
    background-color: {c["danger"]};
    color: {c["text_on_primary"]};
}}

QPushButton[variant="danger"]:focus {{
    border: 2px solid {c["danger"]};
}}

QPushButton[variant="ghost"] {{
    background: transparent;
    border: 1px solid transparent;
    color: {c["primary"]};
    padding: 4px 8px;
}}

QPushButton[variant="ghost"]:hover {{
    background-color: {c["selection"]};
    border: 1px solid transparent;
    color: {c["selection_text"]};
}}

QPushButton[variant="ghost"]:focus {{
    border: 2px solid {c["primary"]};
}}

QPushButton#removeFilterButton {{
    background-color: transparent;
    color: {c["danger"]};
    border: 1px solid transparent;
    padding: 2px 8px;
    font-size: {FONTS["caption"]}pt;
    font-weight: 600;
}}

QPushButton#removeFilterButton:hover {{
    background-color: {c["danger_bg"]};
    border: 1px solid {c["danger"]};
}}

/* ============================================================
   PROGRESS BAR
   ============================================================ */
QProgressBar {{
    background-color: {c["border"]};
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
    color: transparent;
}}

QProgressBar::chunk {{
    background-color: {c["primary"]};
    border-radius: 3px;
}}

/* ============================================================
   INPUTS
   ============================================================ */
QLineEdit, QDateTimeEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {c["surface"]};
    border: 1px solid {c["border_strong"]};
    border-radius: {RADIUS["md"]}px;
    padding: 6px 10px;
    color: {c["text"]};
    font-size: {FONTS["body"]}pt;
    selection-background-color: {c["selection"]};
    selection-color: {c["selection_text"]};
}}

QLineEdit:focus, QDateTimeEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 2px solid {c["primary"]};
}}

QLineEdit:disabled, QDateTimeEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
    background-color: {c["disabled_bg"]};
    color: {c["disabled_text"]};
}}

QComboBox {{
    background-color: {c["surface"]};
    border: 1px solid {c["border_strong"]};
    border-radius: {RADIUS["md"]}px;
    padding: 6px 32px 6px 10px;
    color: {c["text"]};
    font-size: {FONTS["body"]}pt;
    min-width: 140px;
}}

QComboBox:hover {{
    border: 1px solid {c["primary"]};
}}

QComboBox:focus {{
    border: 2px solid {c["primary"]};
}}

QComboBox:disabled {{
    background-color: {c["disabled_bg"]};
    color: {c["disabled_text"]};
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border-left: 1px solid {c["border"]};
    border-top-right-radius: {RADIUS["md"]}px;
    border-bottom-right-radius: {RADIUS["md"]}px;
}}

QComboBox::down-arrow {{
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {c["text_muted"]};
}}

QComboBox QAbstractItemView {{
    background-color: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["md"]}px;
    selection-background-color: {c["selection"]};
    selection-color: {c["selection_text"]};
    padding: 4px;
    outline: none;
}}

QCheckBox {{
    spacing: 8px;
    color: {c["text"]};
    font-size: {FONTS["body"]}pt;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1.5px solid {c["border_strong"]};
    border-radius: 4px;
    background-color: {c["surface"]};
}}

QCheckBox::indicator:checked {{
    background-color: {c["primary"]};
    border-color: {c["primary"]};
}}

QCheckBox::indicator:hover {{
    border-color: {c["primary"]};
}}

QCheckBox:focus {{
    color: {c["primary"]};
}}

QCheckBox::indicator:focus {{
    border: 2px solid {c["primary"]};
}}

/* ============================================================
   TABS
   ============================================================ */
QTabWidget::pane {{
    border: 1px solid {c["border"]};
    border-radius: 0px {RADIUS["lg"]}px {RADIUS["lg"]}px {RADIUS["lg"]}px;
    background-color: {c["surface"]};
    top: -1px;
}}

QTabBar {{
    background: transparent;
}}

QTabBar::tab {{
    background-color: {c["header_bg"]};
    color: {c["text_subtle"]};
    padding: 7px 16px;
    margin-right: 2px;
    border-top-left-radius: {RADIUS["md"]}px;
    border-top-right-radius: {RADIUS["md"]}px;
    font-size: {FONTS["body"]}pt;
    font-weight: 600;
    border: 1px solid {c["border"]};
    border-bottom: none;
}}

QTabBar::tab:hover {{
    background-color: {c["selection"]};
    color: {c["primary"]};
}}

QTabBar::tab:selected {{
    background-color: {c["primary"]};
    color: {c["text_on_primary"]};
    border-color: {c["primary"]};
}}

QTabBar::tab:focus {{
    border: 2px solid {c["primary_press"]};
}}

/* ============================================================
   TABLES
   ============================================================ */
QTableView {{
    background-color: {c["surface"]};
    alternate-background-color: {c["alt_row"]};
    gridline-color: {c["border"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["md"]}px;
    color: {c["text"]};
    selection-background-color: {c["selection"]};
    selection-color: {c["selection_text"]};
    font-size: {FONTS["body"]}pt;
    outline: none;
}}

QTableView::item {{
    padding: 5px 8px;
    border: none;
}}

QTableView::item:selected {{
    background-color: {c["selection"]};
    color: {c["selection_text"]};
}}

QTableView:focus {{
    border: 2px solid {c["primary"]};
}}

QHeaderView::section {{
    background-color: {c["header_bg"]};
    color: {c["text"]};
    padding: 8px 10px;
    border: none;
    border-right: 1px solid {c["border"]};
    border-bottom: 1px solid {c["border"]};
    font-weight: 700;
    font-size: {FONTS["caption"]}pt;
}}

QHeaderView::section:first {{
    border-top-left-radius: {RADIUS["md"]}px;
}}

QHeaderView::section:last {{
    border-right: none;
    border-top-right-radius: {RADIUS["md"]}px;
}}

QHeaderView::section:checked {{
    background-color: {c["selection"]};
    color: {c["selection_text"]};
}}

QTableCornerButton::section {{
    background-color: {c["header_bg"]};
    border: none;
}}

/* ============================================================
   LIST WIDGETS
   ============================================================ */
QListWidget {{
    background-color: {c["surface"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["md"]}px;
    color: {c["text"]};
    outline: none;
    padding: 4px;
}}

QListWidget::item {{
    padding: 7px 8px;
    border-radius: {RADIUS["sm"]}px;
}}

QListWidget::item:hover {{
    background-color: {c["surface_alt"]};
}}

QListWidget::item:selected {{
    background-color: {c["selection"]};
    color: {c["selection_text"]};
}}

QListWidget:focus {{
    border: 2px solid {c["primary"]};
}}

/* ============================================================
   PLAIN TEXT EDIT
   ============================================================ */
QPlainTextEdit, QTextEdit {{
    background-color: {c["surface_alt"]};
    border: 1px solid {c["border"]};
    border-radius: {RADIUS["md"]}px;
    padding: 6px 8px;
    color: {c["text"]};
    font-size: {FONTS["caption"]}pt;
    selection-background-color: {c["selection"]};
}}

QPlainTextEdit:focus, QTextEdit:focus {{
    border: 2px solid {c["primary"]};
}}

/* ============================================================
   SCROLL AREAS / SPLITTERS
   ============================================================ */
QScrollArea {{
    border: none;
    background-color: {c["background"]};
}}

QScrollArea > QWidget > QWidget {{
    background-color: {c["background"]};
}}

QSplitter::handle {{
    background-color: {c["border"]};
}}

QSplitter::handle:horizontal {{
    width: 2px;
}}

QSplitter::handle:vertical {{
    height: 2px;
}}

/* ============================================================
   SCROLL BARS
   ============================================================ */
QScrollBar:vertical {{
    background: {c["scrollbar_bg"]};
    width: 8px;
    border-radius: 4px;
    margin: 2px 1px;
}}

QScrollBar::handle:vertical {{
    background: {c["scrollbar_handle"]};
    border-radius: 4px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: {c["scrollbar_handle_hover"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: {c["scrollbar_bg"]};
    height: 8px;
    border-radius: 4px;
    margin: 1px 2px;
}}

QScrollBar::handle:horizontal {{
    background: {c["scrollbar_handle"]};
    border-radius: 4px;
    min-width: 28px;
}}

QScrollBar::handle:horizontal:hover {{
    background: {c["scrollbar_handle_hover"]};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ============================================================
   FORM LABELS / TOOLTIPS
   ============================================================ */
QFormLayout QLabel {{
    color: {c["text_muted"]};
    font-size: {FONTS["body"]}pt;
}}

QToolTip {{
    background-color: {c["text"]};
    color: #FFFFFF;
    border: none;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: {FONTS["caption"]}pt;
}}
"""


def set_theme(app: QApplication, theme: str) -> str:
    """Switch the global theme and re-apply the stylesheet."""
    global _active_theme
    name = theme if theme in THEMES else "light"
    _active_theme = name
    app.setProperty("processMinerTheme", name)
    app.setFont(QFont("Segoe UI", FONTS["body"]))
    app.setStyleSheet(get_stylesheet(name))
    return name


def apply_to_app(app: QApplication, theme: str | None = None) -> None:
    """Apply the Process Miner stylesheet to the given QApplication."""
    set_theme(app, theme or _active_theme)
