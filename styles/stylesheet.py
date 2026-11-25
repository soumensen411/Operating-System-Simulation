"""One unified stylesheet for every page and application chrome."""
from styles import colors as C


def app_qss() -> str:
    """Application-level QSS generated from the active color tokens."""
    return f"""
#cpuSchedulingPage, #cpuContent, #dashboard, #task_manager, #bankers, #memory, #disk, #sync, #compare {{
    background-color: {C.BG};
}}

NavigationInterface, NavigationPanel {{
    background-color: {C.NAV_BG};
    border-right: 1px solid {C.NAV_BORDER};
}}

NavigationToolButton {{
    background-color: transparent;
    border-radius: 8px;
    color: {C.TEXT2};
}}

NavigationToolButton:hover {{
    background-color: {C.NAV_HOVER};
    color: {C.TEXT};
}}

NavigationToolButton:checked {{
    background-color: {C.INSET};
    color: {C.GOLDEN};
}}

QScrollArea {{
    background: transparent;
    border: none;
}}

QLabel {{
    color: {C.TEXT};
    background: transparent;
}}

CardWidget, #panel {{
    background-color: {C.PANEL};
    border: 1px solid {C.LINE};
    border-radius: 12px;
}}

CardWidget:hover {{
    border: 1px solid {C.LINE_HOVER};
    background-color: {C.PANEL_GLASS_HOVER};
}}

#divider {{
    background: {C.LINE};
}}

PrimaryPushButton, QPushButton#primary {{
    background-color: {C.GOLDEN};
    color: {C.ON_GOLDEN};
    border: none;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    padding: 7px 18px;
}}

PrimaryPushButton:hover, QPushButton#primary:hover {{
    background-color: {C.GOLDEN_HOVER};
}}

PrimaryPushButton:pressed, QPushButton#primary:pressed {{
    background-color: {C.GOLDEN_PRESSED};
}}

PrimaryPushButton:focus, QPushButton#primary:focus {{
    border: 2px solid {C.TEXT};
}}

PushButton, QPushButton#quiet {{
    background-color: transparent;
    color: {C.TEXT2};
    border: 1px solid {C.LINE};
    border-radius: 8px;
    font-size: 12px;
    font-weight: 500;
    padding: 6px 14px;
}}

PushButton:hover, QPushButton#quiet:hover {{
    background-color: {C.INSET};
    border-color: {C.LINE_HOVER};
    color: {C.TEXT};
}}

PushButton:focus, QPushButton#quiet:focus {{
    border-color: {C.GOLDEN};
}}

QToolButton#tbtn {{
    background: transparent;
    border: 1px solid {C.LINE};
    border-radius: 8px;
}}

QToolButton#tbtn:hover {{
    background-color: {C.INSET};
    border-color: {C.LINE_HOVER};
}}

QToolButton#tbtn:focus {{
    border-color: {C.GOLDEN};
}}

QToolButton#tbtn:disabled {{
    border-color: {C.LINE};
}}

QToolButton#play {{
    background-color: {C.GOLDEN};
    border: none;
    border-radius: 8px;
}}

QToolButton#play:hover {{
    background-color: {C.GOLDEN_HOVER};
}}

QToolButton#play:pressed {{
    background-color: {C.GOLDEN_PRESSED};
}}

QToolButton#play:disabled {{
    background-color: {C.PLAY_DISABLED};
}}

QToolButton#play:focus {{
    border: 2px solid {C.TEXT};
}}

LineEdit, SearchLineEdit, #field {{
    background-color: {C.INSET};
    border: 1px solid {C.LINE};
    border-radius: 8px;
    color: {C.TEXT};
    padding: 6px 12px;
    font-size: 13px;
}}

LineEdit:hover, SearchLineEdit:hover {{
    border: 1px solid {C.LINE_HOVER};
}}

LineEdit:focus, SearchLineEdit:focus {{
    border: 1px solid {C.GOLDEN};
    background-color: {C.INSET};
    selection-background-color: {C.GOLDEN};
    selection-color: {C.ON_GOLDEN};
}}

ComboBox {{
    background-color: {C.INSET};
    border: 1px solid {C.LINE};
    border-radius: 8px;
    color: {C.TEXT};
    padding: 6px 12px;
    font-size: 13px;
}}

ComboBox:hover {{
    border: 1px solid {C.LINE_HOVER};
}}

TableWidget, QTableWidget {{
    background-color: transparent;
    border: none;
    outline: 0;
    color: {C.TEXT};
    font-size: 13px;
}}

QTableWidget::item, TableWidget::item {{
    border-bottom: 1px solid {C.LINE};
    padding: 0 8px;
}}

QTableWidget::item:selected, TableWidget::item:selected {{
    background-color: {C.INSET};
    color: {C.TEXT};
}}

QHeaderView {{
    background: transparent;
}}

QHeaderView::section {{
    background: transparent;
    color: {C.TEXT3};
    border: none;
    border-bottom: 1px solid {C.LINE};
    padding: 0 8px;
    font-size: 12px;
    font-weight: 500;
}}

QTableWidget QLineEdit {{
    background-color: {C.INSET};
    color: {C.TEXT};
    border: 1px solid {C.GOLDEN};
    border-radius: 6px;
    padding: 0 6px;
    selection-background-color: {C.GOLDEN};
    selection-color: {C.ON_GOLDEN};
}}

QCheckBox {{
    color: {C.TEXT2};
    spacing: 8px;
    font-size: 13px;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {C.LINE_HOVER};
    background-color: {C.INSET};
}}

QCheckBox::indicator:hover {{
    border-color: {C.GOLDEN};
}}

QCheckBox::indicator:checked {{
    background-color: {C.GOLDEN};
    border-color: {C.GOLDEN};
}}

QCheckBox:focus {{
    color: {C.TEXT};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background-color: {C.LINE};
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background-color: {C.GOLDEN};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: {C.TEXT};
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background-color: {C.SCROLL_HANDLE};
    border-radius: 4px;
    min-height: 24px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {C.SCROLL_HANDLE_HOVER};
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background-color: {C.SCROLL_HANDLE};
    border-radius: 4px;
    min-width: 24px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {C.SCROLL_HANDLE_HOVER};
}}
"""


def page_qss() -> str:
    return f"""
QScrollArea {{
    background: transparent;
    border: none;
}}
#pageContent {{
    background: transparent;
}}
QLabel {{
    color: {C.TEXT};
    background: transparent;
}}
QToolTip {{
    background: {C.PANEL};
    color: {C.TEXT};
    border: 1px solid {C.LINE};
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 12px;
}}
#pageTitle {{
    font-size: 22px;
    font-weight: 600;
    color: {C.TEXT};
    letter-spacing: -0.3px;
}}
#pageSub {{
    color: {C.TEXT2};
    font-size: 13px;
}}
#sectionTitle {{
    font-size: 14px;
    font-weight: 600;
    color: {C.TEXT};
    letter-spacing: -0.2px;
}}
#caption {{
    color: {C.TEXT3};
    font-size: 12px;
}}
#panel {{
    background-color: {C.PANEL};
    border: 1px solid {C.LINE};
    border-radius: 12px;
}}
#divider {{
    background-color: {C.LINE};
}}
#field {{
    background-color: {C.INSET};
    border: 1px solid {C.LINE};
    border-radius: 8px;
}}
QLineEdit#input {{
    background-color: {C.INSET};
    color: {C.TEXT};
    border: 1px solid {C.LINE};
    border-radius: 8px;
    padding: 0 12px;
    font-size: 13px;
    selection-background-color: {C.GOLDEN};
    selection-color: {C.ON_GOLDEN};
}}
QLineEdit#input:hover {{
    border: 1px solid {C.LINE_HOVER};
}}
QLineEdit#input:focus {{
    border: 1px solid {C.GOLDEN};
    background-color: {C.INSET};
}}
QTableWidget {{
    background-color: transparent;
    border: none;
    outline: 0;
    color: {C.TEXT};
    font-size: 13px;
}}
QTableWidget::item {{
    border-bottom: 1px solid {C.LINE};
    padding: 0 8px;
}}
QTableWidget::item:selected {{
    background-color: {C.INSET};
    color: {C.TEXT};
}}
QHeaderView {{
    background: transparent;
}}
QHeaderView::section {{
    background: transparent;
    color: {C.TEXT3};
    border: none;
    border-bottom: 1px solid {C.LINE};
    padding: 0 8px;
    font-size: 12px;
    font-weight: 500;
}}
QTableCornerButton::section {{
    background: transparent;
    border: none;
}}
QTableWidget QLineEdit {{
    background-color: {C.INSET};
    color: {C.TEXT};
    border: 1px solid {C.GOLDEN};
    border-radius: 6px;
    padding: 0 6px;
    selection-background-color: {C.GOLDEN};
    selection-color: {C.ON_GOLDEN};
}}
QPushButton#primary {{
    background-color: {C.GOLDEN};
    color: {C.ON_GOLDEN};
    border: none;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    padding: 0 18px;
}}
QPushButton#primary:hover {{
    background-color: {C.GOLDEN_HOVER};
}}
QPushButton#primary:pressed {{
    background-color: {C.GOLDEN_PRESSED};
}}
QPushButton#primary:disabled {{
    background-color: {C.INSET};
    color: {C.TEXT3};
}}
QPushButton#primary:focus {{
    border: 2px solid {C.TEXT};
}}
QPushButton#quiet {{
    background-color: transparent;
    color: {C.TEXT2};
    border: 1px solid {C.LINE};
    border-radius: 8px;
    font-size: 12px;
    font-weight: 500;
    padding: 0 14px;
}}
QPushButton#quiet:hover {{
    background-color: {C.INSET};
    border-color: {C.LINE_HOVER};
    color: {C.TEXT};
}}
QPushButton#quiet:checked {{
    background-color: {C.INSET};
    border-color: {C.GOLDEN};
    color: {C.GOLDEN};
}}
QPushButton#quiet:disabled {{
    color: {C.TEXT3};
    border-color: {C.LINE};
}}
QPushButton#quiet:focus {{
    border-color: {C.TEXT2};
}}
QToolButton#tbtn {{
    background: transparent;
    border: 1px solid {C.LINE};
    border-radius: 8px;
}}
QToolButton#tbtn:hover {{
    background-color: {C.INSET};
    border-color: {C.LINE_HOVER};
}}
QToolButton#tbtn:focus {{
    border-color: {C.GOLDEN};
}}
QToolButton#play {{
    background-color: {C.GOLDEN};
    border: none;
    border-radius: 8px;
}}
QToolButton#play:hover {{
    background-color: {C.GOLDEN_HOVER};
}}
QToolButton#play:pressed {{
    background-color: {C.GOLDEN_PRESSED};
}}
QToolButton#play:disabled {{
    background-color: {C.PLAY_DISABLED};
}}
QToolButton#play:focus {{
    border: 2px solid {C.TEXT};
}}
QCheckBox {{
    color: {C.TEXT2};
    spacing: 8px;
    font-size: 13px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {C.LINE_HOVER};
    background-color: {C.INSET};
}}
QCheckBox::indicator:hover {{
    border-color: {C.GOLDEN};
}}
QCheckBox::indicator:checked {{
    background-color: {C.GOLDEN};
    border-color: {C.GOLDEN};
}}
QCheckBox:focus {{
    color: {C.TEXT};
}}
QSlider::groove:horizontal {{
    height: 4px;
    background-color: {C.LINE};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background-color: {C.GOLDEN};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {C.TEXT};
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background-color: {C.SCROLL_HANDLE};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background-color: {C.SCROLL_HANDLE_HOVER};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QDialog {{
    background-color: {C.PANEL};
    border: 1px solid {C.LINE};
    border-radius: 12px;
}}
"""
