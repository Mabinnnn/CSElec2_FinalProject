"""SorSU-themed Qt stylesheet and palette (maroon + gold + seal gray, taken from the university seal)."""
from PyQt6.QtGui import QColor, QPalette

from core.config import (BORDER, GOLD, GOLD_LIGHT, GOLD_PALE, INK, MAROON, MAROON_DARK, MAROON_LIGHT, MAROON_MID,
                         SEAL_GRAY)
from core.paths import assets_dir


def _icon(name: str) -> str:
    """Qt style sheets need forward slashes, even on Windows; a missing file just means 'no arrow image'."""
    p = assets_dir() / "ui" / name
    return f"url({p.as_posix()})" if p.exists() else "none"


DOWN, DOWN_OFF = _icon("chevron_down_maroon.png"), _icon("chevron_down_gray.png")
UP, UP_OFF = _icon("chevron_up_maroon.png"), _icon("chevron_up_gray.png")

# Neutral tints derived from the maroon, so greys stay warm and match the seal rather than looking blue-ish.
BG = "#f8f5f5"
TAB_BG = "#f1eaea"
TAB_IDLE = "#e8dcdc"
TAB_HOVER = "#dccaca"
ROW_ALT = "#fbf5f5"
SELECT = "#ecd3d3"
DISABLED_FG = "#a49c9c"

STYLE = f"""
QMainWindow, QWidget {{ font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 10pt; color: {INK}; }}
QMainWindow {{ background: {BG}; }}
QMenuBar {{ background: {MAROON_DARK}; color: white; }}
QMenuBar::item {{ padding: 5px 12px; background: transparent; }}
QMenuBar::item:selected {{ background: {MAROON_MID}; }}
QMenu {{ background: white; border: 1px solid {BORDER}; }}
QMenu::item {{ padding: 6px 24px; }}
QMenu::item:selected {{ background: {MAROON_LIGHT}; color: {MAROON}; }}

#header {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {MAROON_DARK}, stop:0.55 {MAROON}, stop:1 {MAROON_MID}); }}
#goldbar {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {GOLD}, stop:1 {GOLD_PALE}); min-height: 4px; max-height: 4px; }}
#logoHolder {{ background: white; border-radius: 32px; border: 2px solid {GOLD}; }}
#title {{ color: white; font-size: 16pt; font-weight: bold; }}
#subtitle {{ color: {GOLD_PALE}; font-size: 9pt; }}
#topbar {{ background: {MAROON_LIGHT}; border-bottom: 1px solid {BORDER}; }}
#topbar QLabel {{ color: {MAROON}; }}
#topbar QSpinBox {{ min-width: 74px; }}

QTabWidget::pane {{ border: none; border-top: 1px solid {BORDER}; background: white; }}
QTabBar {{ background: {TAB_BG}; }}
QTabBar::tab {{ padding: 9px 18px; margin-right: 2px; background: {TAB_IDLE}; color: {MAROON};
                border-top-left-radius: 6px; border-top-right-radius: 6px; border-bottom: 3px solid transparent; }}
QTabBar::tab:hover {{ background: {TAB_HOVER}; }}
QTabBar::tab:selected {{ background: white; font-weight: bold; color: {MAROON_DARK}; border-bottom: 3px solid {GOLD}; }}

QGroupBox {{ font-weight: bold; background: white; border: 1px solid {BORDER}; border-radius: 8px; margin-top: 14px; padding: 12px 8px 8px 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 6px; color: {MAROON}; background: white; }}

QPushButton {{ padding: 6px 14px; border: 1px solid #c4b3b3; border-radius: 5px; background: white; color: {MAROON}; }}
QPushButton:hover {{ background: {MAROON_LIGHT}; border-color: {MAROON_MID}; }}
QPushButton:pressed {{ background: {TAB_HOVER}; }}
QPushButton:disabled {{ color: {DISABLED_FG}; background: #f0eded; border-color: #e3dede; }}
QPushButton#primary {{ background: {MAROON}; color: white; border: 1px solid {MAROON_DARK}; font-weight: bold; }}
QPushButton#primary:hover {{ background: {MAROON_MID}; border-color: {GOLD}; }}
QPushButton#primary:pressed {{ background: {MAROON_DARK}; }}
QPushButton#primary:disabled {{ background: #c9a9a9; color: #f6eeee; border-color: #c9a9a9; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QListWidget, QTextEdit, QPlainTextEdit {{
    border: 1px solid {BORDER}; border-radius: 5px; padding: 3px 6px; background: white;
    selection-background-color: {MAROON}; selection-color: white; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QListWidget:focus {{ border: 1px solid {MAROON}; }}
QComboBox {{ padding-right: 26px; min-height: 22px; }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 24px; border-left: 1px solid {BORDER}; border-top-right-radius: 5px; border-bottom-right-radius: 5px; background: {MAROON_LIGHT}; }}
QComboBox::drop-down:hover {{ background: {SELECT}; }}
QComboBox::down-arrow {{ image: {DOWN}; width: 12px; height: 12px; }}
QComboBox::down-arrow:disabled {{ image: {DOWN_OFF}; }}
QComboBox QAbstractItemView {{ background: white; border: 1px solid {BORDER}; selection-background-color: {MAROON}; selection-color: white; outline: none; }}
QSpinBox, QDoubleSpinBox {{ padding-right: 22px; min-height: 22px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 20px; border-left: 1px solid {BORDER}; border-bottom: 1px solid {BORDER}; border-top-right-radius: 5px; background: {MAROON_LIGHT}; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 20px; border-left: 1px solid {BORDER}; border-bottom-right-radius: 5px; background: {MAROON_LIGHT}; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover, QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {{ background: {SELECT}; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: {UP}; width: 10px; height: 10px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: {DOWN}; width: 10px; height: 10px; }}
QSpinBox::up-arrow:disabled, QDoubleSpinBox::up-arrow:disabled {{ image: {UP_OFF}; }}
QSpinBox::down-arrow:disabled, QDoubleSpinBox::down-arrow:disabled {{ image: {DOWN_OFF}; }}
QListWidget::item:selected {{ background: {MAROON_LIGHT}; color: {MAROON_DARK}; }}

QTableView {{ gridline-color: #ebe3e3; alternate-background-color: {ROW_ALT}; selection-background-color: {SELECT};
              selection-color: {INK}; border: 1px solid {BORDER}; border-radius: 4px; }}
QHeaderView::section {{ background: {MAROON}; color: white; padding: 5px 8px; border: none; border-right: 1px solid {MAROON_MID}; font-weight: bold; }}
QTableCornerButton::section {{ background: {MAROON}; border: none; }}

QScrollBar:vertical {{ background: {TAB_BG}; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #bfaeae; border-radius: 5px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {MAROON_MID}; }}
QScrollBar:horizontal {{ background: {TAB_BG}; height: 12px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #bfaeae; border-radius: 5px; min-width: 28px; }}
QScrollBar::handle:horizontal:hover {{ background: {MAROON_MID}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}

QProgressBar {{ border: 1px solid {BORDER}; border-radius: 5px; background: white; text-align: center; height: 14px; }}
QProgressBar::chunk {{ background: {GOLD}; border-radius: 4px; }}
QStatusBar {{ background: {MAROON_DARK}; color: white; }}
QStatusBar QLabel {{ color: white; }}
QToolTip {{ background: {GOLD_LIGHT}; color: {INK}; border: 1px solid {GOLD}; padding: 4px; }}
QSplitter::handle {{ background: {BORDER}; }}
QTextBrowser {{ background: white; border: 1px solid {BORDER}; selection-background-color: {MAROON}; selection-color: white; }}

QLabel#banner {{ background: {GOLD_LIGHT}; border: 1px solid {GOLD}; border-left: 5px solid {GOLD}; padding: 8px; border-radius: 4px; color: #5a4a00; }}
QLabel#muted {{ color: #76696a; }}
QFrame#kpi {{ background: white; border: 1px solid {BORDER}; border-top: 3px solid {MAROON}; border-radius: 3px; }}
QFrame#kpi[warn="true"] {{ background: {GOLD_LIGHT}; border-top: 3px solid {GOLD}; }}
QFrame#kpi QLabel {{ background: transparent; border: none; }}
QLabel#kpiLabel {{ color: #76696a; font-size: 9pt; }}
QLabel#stat {{ font-size: 17pt; font-weight: 600; color: {MAROON}; }}

QFrame#welcome {{ background: white; border: 2px dashed #cdb8b8; border-radius: 10px; }}
QFrame#welcome QLabel {{ background: transparent; border: none; }}
QLabel#welcomeTitle {{ font-size: 16pt; font-weight: 600; color: {MAROON}; }}
QPushButton#sample {{ text-align: left; padding: 9px 14px; border: 1px solid {BORDER}; background: {BG}; color: {INK}; }}
QPushButton#sample:hover {{ border-color: {MAROON}; background: {MAROON_LIGHT}; }}

QFrame#footer {{ background: white; border-top: 1px solid {BORDER}; }}
QFrame#footer QLabel {{ background: transparent; }}
QPushButton#primary {{ min-height: 24px; }}
QMainWindow[dragging="true"] #welcome {{ border-color: {MAROON}; background: {MAROON_LIGHT}; }}
QLabel#explain {{ background: {MAROON_LIGHT}; border: 1px solid #e6d3d3; border-left: 5px solid {MAROON}; padding: 8px; border-radius: 4px; }}
"""


def apply_palette(app) -> None:
    """Set the Qt palette so native-drawn parts of the Fusion style (check marks, focus, highlights) are maroon, not blue."""
    pal = QPalette(app.palette())
    pal.setColor(QPalette.ColorRole.Highlight, QColor(MAROON))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("white"))
    pal.setColor(QPalette.ColorRole.Link, QColor(MAROON))
    pal.setColor(QPalette.ColorRole.LinkVisited, QColor(SEAL_GRAY))
    if hasattr(QPalette.ColorRole, "Accent"):  # Qt >= 6.6 uses this role for checkmarks, sliders and focus rings
        pal.setColor(QPalette.ColorRole.Accent, QColor(MAROON))
    app.setPalette(pal)
