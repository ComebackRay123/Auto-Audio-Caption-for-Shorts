"""
UI styling and theme definitions for the video editor application.
"""

# Main application stylesheet
DARK_THEME_STYLESHEET = """
QMainWindow, QWidget { 
    background-color: #1e1e1e; 
    color: #ffffff; 
    font-family: "SF Pro Display", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px; 
}

QTabWidget::pane { 
    border: 1px solid #3c3c3c; 
    background-color: #2d2d2d;
    border-radius: 8px;
}

QTabBar::tab { 
    background: #3c3c3c; 
    color: #cccccc; 
    padding: 12px 20px; 
    margin-right: 2px;
    border-top-left-radius: 6px; 
    border-top-right-radius: 6px; 
    font-weight: 500;
}

QTabBar::tab:selected { 
    background: #2d2d2d; 
    color: #ffffff; 
    border-bottom: 2px solid #007ACC;
}

QTabBar::tab:hover:!selected {
    background: #404040;
    color: #ffffff;
}

QGroupBox { 
    font-size: 14px; 
    font-weight: 600; 
    border: 2px solid #4a4a4a; 
    border-radius: 8px; 
    margin-top: 12px;
    padding-top: 8px;
    background-color: #252525;
}

QGroupBox::title { 
    subcontrol-origin: margin; 
    subcontrol-position: top left; 
    padding: 0 8px;
    color: #ffffff;
    left: 10px;
}

QPushButton { 
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #0078d7, stop:1 #005a9e); 
    border: none; 
    padding: 12px 20px; 
    border-radius: 6px;
    font-weight: 500;
    font-size: 13px;
    color: #ffffff;
}

QPushButton:hover { 
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #106ebe, stop:1 #005a9e); 
}

QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #005a9e, stop:1 #004578);
}

QPushButton:disabled { 
    background-color: #555555; 
    color: #888888;
}

#ClearButton { 
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #d13438, stop:1 #a32317); 
}

#ClearButton:hover { 
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #e74c3c, stop:1 #c0392b); 
}

#GenerateButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #27ae60, stop:1 #229954);
    font-size: 14px;
    font-weight: 600;
    padding: 15px 25px;
}

#GenerateButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #2ecc71, stop:1 #27ae60);
}

QLabel { 
    font-size: 13px; 
    color: #e0e0e0;
    font-weight: normal; 
}

QLineEdit, QComboBox, QTextEdit, QSpinBox, QDoubleSpinBox { 
    background-color: #3c3c3c; 
    border: 2px solid #555555; 
    border-radius: 6px; 
    padding: 8px 12px;
    color: #ffffff;
    font-size: 13px;
}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #007ACC;
    background-color: #404040;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
}

QComboBox::down-arrow {
    border: none;
    width: 12px;
    height: 12px;
}

QSlider::groove:horizontal { 
    border: 1px solid #555; 
    height: 10px; 
    background: #3c3c3c; 
    margin: 2px 0; 
    border-radius: 5px;
}

QSlider::handle:horizontal { 
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #007ACC, stop:1 #005a9e); 
    border: 2px solid #005a9e; 
    width: 20px; 
    margin: -6px 0; 
    border-radius: 10px; 
}

QSlider::handle:horizontal:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
        stop:0 #106ebe, stop:1 #007ACC);
}

QProgressBar {
    border: 2px solid #555555;
    border-radius: 8px;
    text-align: center;
    background-color: #3c3c3c;
    color: #ffffff;
    font-weight: 500;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
        stop:0 #007ACC, stop:1 #106ebe);
    border-radius: 6px;
}

#PreviewLabel { 
    border: 3px solid #007ACC; 
    background-color: #000000; 
    border-radius: 8px;
}

QCheckBox {
    spacing: 8px;
    color: #e0e0e0;
    font-size: 13px;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
}

QCheckBox::indicator:unchecked {
    border: 2px solid #555555;
    background-color: #3c3c3c;
    border-radius: 3px;
}

QCheckBox::indicator:checked {
    border: 2px solid #007ACC;
    background-color: #007ACC;
    border-radius: 3px;
}

QRadioButton {
    spacing: 8px;
    color: #e0e0e0;
    font-size: 13px;
}

QRadioButton::indicator {
    width: 16px;
    height: 16px;
}

QRadioButton::indicator:unchecked {
    border: 2px solid #555555;
    background-color: #3c3c3c;
    border-radius: 8px;
}

QRadioButton::indicator:checked {
    border: 2px solid #007ACC;
    background-color: #007ACC;
    border-radius: 8px;
}

QScrollArea {
    border: 1px solid #4a4a4a;
    border-radius: 6px;
    background-color: #2d2d2d;
}

QSplitter::handle {
    background-color: #4a4a4a;
}

QFrame {
    border: 1px solid #4a4a4a;
    border-radius: 6px;
    background-color: #2d2d2d;
}

QTextEdit {
    selection-background-color: #007ACC;
    selection-color: #ffffff;
}

QStatusBar {
    background-color: #2d2d2d;
    border-top: 1px solid #4a4a4a;
    color: #e0e0e0;
}

QMenuBar {
    background-color: #2d2d2d;
    color: #e0e0e0;
}

QMenuBar::item {
    background-color: transparent;
    padding: 4px 8px;
}

QMenuBar::item:selected {
    background-color: #007ACC;
}

QMenu {
    background-color: #2d2d2d;
    border: 1px solid #4a4a4a;
    color: #e0e0e0;
}

QMenu::item {
    padding: 6px 12px;
}

QMenu::item:selected {
    background-color: #007ACC;
}

QToolTip {
    background-color: #2d2d2d;
    border: 1px solid #4a4a4a;
    color: #e0e0e0;
    padding: 4px;
    border-radius: 4px;
}
"""


def apply_theme(app):
    """Apply the dark theme to the application."""
    app.setStyleSheet(DARK_THEME_STYLESHEET)


# Color constants for consistency
class Colors:
    PRIMARY = "#007ACC"
    PRIMARY_HOVER = "#106ebe"
    PRIMARY_PRESSED = "#005a9e"

    SUCCESS = "#27ae60"
    SUCCESS_HOVER = "#2ecc71"

    DANGER = "#d13438"
    DANGER_HOVER = "#e74c3c"

    BACKGROUND = "#1e1e1e"
    SURFACE = "#2d2d2d"
    SURFACE_VARIANT = "#3c3c3c"

    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#e0e0e0"
    TEXT_MUTED = "#cccccc"
    TEXT_DISABLED = "#888888"

    BORDER = "#4a4a4a"
    BORDER_LIGHT = "#555555"


# Font settings
class Fonts:
    FAMILY = '"SF Pro Display", "Helvetica Neue", Arial, sans-serif'
    SIZE_SMALL = "11px"
    SIZE_NORMAL = "13px"
    SIZE_LARGE = "14px"
    SIZE_HEADING = "16px"

    WEIGHT_NORMAL = "normal"
    WEIGHT_MEDIUM = "500"
    WEIGHT_BOLD = "600"


# Spacing constants
class Spacing:
    TINY = 4
    SMALL = 8
    NORMAL = 12
    LARGE = 16
    XLARGE = 20
    XXLARGE = 24


# Component-specific style functions
def get_button_style(variant="primary"):
    """Get button style for different variants."""
    base_style = """
    QPushButton {
        border: none;
        padding: 12px 20px;
        border-radius: 6px;
        font-weight: 500;
        font-size: 13px;
        color: #ffffff;
    }
    """

    if variant == "primary":
        return base_style + f"""
        QPushButton {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_PRESSED});
        }}
        QPushButton:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 {Colors.PRIMARY_HOVER}, stop:1 {Colors.PRIMARY_PRESSED});
        }}
        """
    elif variant == "success":
        return base_style + f"""
        QPushButton {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 {Colors.SUCCESS}, stop:1 #229954);
        }}
        QPushButton:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 {Colors.SUCCESS_HOVER}, stop:1 {Colors.SUCCESS});
        }}
        """
    elif variant == "danger":
        return base_style + f"""
        QPushButton {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 {Colors.DANGER}, stop:1 #a32317);
        }}
        QPushButton:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                stop:0 {Colors.DANGER_HOVER}, stop:1 #c0392b);
        }}
        """

    return base_style


def get_input_style():
    """Get standard input field styling."""
    return f"""
    QLineEdit, QComboBox, QTextEdit, QSpinBox, QDoubleSpinBox {{
        background-color: {Colors.SURFACE_VARIANT};
        border: 2px solid {Colors.BORDER_LIGHT};
        border-radius: 6px;
        padding: 8px 12px;
        color: {Colors.TEXT_PRIMARY};
        font-size: {Fonts.SIZE_NORMAL};
    }}
    
    QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border-color: {Colors.PRIMARY};
        background-color: #404040;
    }}
    """


def get_group_box_style():
    """Get group box styling."""
    return f"""
    QGroupBox {{
        font-size: {Fonts.SIZE_LARGE};
        font-weight: {Fonts.WEIGHT_BOLD};
        border: 2px solid {Colors.BORDER};
        border-radius: 8px;
        margin-top: {Spacing.NORMAL}px;
        padding-top: 8px;
        background-color: #252525;
        color: {Colors.TEXT_PRIMARY};
    }}
    
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 8px;
        left: 10px;
    }}
    """