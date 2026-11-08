"""One unified glassmorphic stylesheet for every page. Widgets opt in through their objectName."""
from styles import colors as C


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
    background: #0B1416;
    color: {C.TEXT};
    border: 1px solid rgba(0, 229, 163, 0.4);
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
}}
#pageTitle {{
    font-size: 22px;
    font-weight: 600;
    color: #FFFFFF;
    letter-spacing: -0.3px;
}}
#pageSub {{
    color: {C.TEXT2};
    font-size: 13px;
}}
#sectionTitle {{
    font-size: 14px;
    font-weight: 600;
    color: #FFFFFF;
    letter-spacing: -0.2px;
}}
#caption {{
    color: {C.TEXT3};
    font-size: 12px;
}}
#panel {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(19, 31, 33, 0.85), stop:1 rgba(11, 18, 20, 0.92));
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-top: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: 14px;
}}
#divider {{
    background: rgba(255, 255, 255, 0.08);
}}
#field {{
    background: rgba(16, 28, 30, 0.70);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
}}
QLineEdit#input {{
    background: rgba(14, 25, 27, 0.75);
    color: {C.TEXT};
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 0 12px;
    font-size: 13px;
    selection-background-color: {C.NEON};
    selection-color: {C.ON_NEON};
}}
QLineEdit#input:hover {{
    border: 1px solid rgba(0, 229, 163, 0.40);
}}
QLineEdit#input:focus {{
    border: 1px solid {C.NEON};
    background: rgba(16, 32, 35, 0.88);
}}
QTableWidget {{
    background: transparent;
    border: none;
    outline: 0;
    color: {C.TEXT};
    font-size: 13px;
}}
QTableWidget::item {{
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    padding: 0 8px;
}}
QTableWidget::item:selected {{
    background: rgba(0, 229, 163, 0.12);
    color: #FFFFFF;
}}
QHeaderView {{
    background: transparent;
}}
QHeaderView::section {{
    background: transparent;
    color: {C.TEXT3};
    border: none;
    border-bottom: 1px solid rgba(255, 255, 255, 0.10);
    padding: 0 8px;
    font-size: 12px;
    font-weight: 500;
}}
QTableCornerButton::section {{
    background: transparent;
    border: none;
}}
QTableWidget QLineEdit {{
    background: rgba(15, 27, 29, 0.95);
    color: {C.TEXT};
    border: 1px solid {C.NEON};
    border-radius: 6px;
    padding: 0 6px;
    selection-background-color: {C.NEON};
    selection-color: {C.ON_NEON};
}}
QPushButton#primary {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #24F8B7, stop:1 #00E5A3);
    color: {C.ON_NEON};
    border: 1px solid rgba(255, 255, 255, 0.35);
    border-radius: 10px;
    font-size: 13px;
    font-weight: 600;
    padding: 0 18px;
}}
QPushButton#primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #57FCD0, stop:1 #24F8B7);
    border-color: #A3FFE8;
}}
QPushButton#primary:pressed {{
    background: #00BD86;
}}
QPushButton#primary:disabled {{
    background: rgba(255, 255, 255, 0.05);
    color: {C.TEXT3};
    border: 1px solid rgba(255, 255, 255, 0.06);
}}
QPushButton#primary:focus {{
    border: 2px solid #FFFFFF;
}}
QPushButton#quiet {{
    background: rgba(255, 255, 255, 0.04);
    color: {C.TEXT2};
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    font-size: 12px;
    font-weight: 500;
    padding: 0 14px;
}}
QPushButton#quiet:hover {{
    background: rgba(0, 229, 163, 0.12);
    border: 1px solid {C.NEON};
    color: #FFFFFF;
}}
QPushButton#quiet:checked {{
    background: rgba(0, 229, 163, 0.18);
    border-color: {C.NEON};
    color: {C.NEON};
}}
QPushButton#quiet:disabled {{
    color: {C.TEXT3};
    border-color: rgba(255, 255, 255, 0.05);
}}
QPushButton#quiet:focus {{
    border-color: {C.TEXT2};
}}
QToolButton#tbtn {{
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
}}
QToolButton#tbtn:hover {{
    background: rgba(0, 229, 163, 0.12);
    border: 1px solid {C.NEON};
}}
QToolButton#tbtn:focus {{
    border-color: {C.NEON};
}}
QToolButton#play {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #24F8B7, stop:1 #00BD86);
    border: 1px solid #73FFDC;
    border-radius: 10px;
}}
QToolButton#play:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #57FCD0, stop:1 #24F8B7);
    border: 1px solid #B8FFEE;
}}
QToolButton#play:pressed {{
    background: #00966B;
}}
QToolButton#play:disabled {{
    background: rgba(0, 229, 163, 0.20);
    border: 1px solid rgba(0, 229, 163, 0.30);
}}
QToolButton#play:focus {{
    border: 2px solid #FFFFFF;
}}
QCheckBox {{
    color: {C.TEXT2};
    spacing: 8px;
    font-size: 13px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 5px;
    border: 1px solid rgba(255, 255, 255, 0.25);
    background: rgba(14, 25, 27, 0.7);
}}
QCheckBox::indicator:hover {{
    border-color: {C.NEON};
}}
QCheckBox::indicator:checked {{
    background: {C.NEON};
    border-color: {C.NEON};
}}
QCheckBox:focus {{
    color: {C.TEXT};
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: rgba(255, 255, 255, 0.10);
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {C.NEON};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: #FFFFFF;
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
    background: rgba(255, 255, 255, 0.15);
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: rgba(0, 229, 163, 0.40);
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QDialog {{
    background: #0C1517;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px;
}}
"""
