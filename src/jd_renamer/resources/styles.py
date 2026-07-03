"""Qt Stylesheets für Light/Dark Mode."""

DARK_STYLE = """
QMainWindow, QDialog, QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-size: {font_size}pt;
}
QToolBar {
    background-color: #181825;
    border: none;
    spacing: 4px;
    padding: 4px;
}
QToolButton {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 6px 12px;
    color: #cdd6f4;
}
QToolButton:hover {
    background-color: #45475a;
}
QTreeView, QTableView, QListWidget, QLineEdit, QComboBox, QSpinBox, QTextEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
}
QHeaderView::section {
    background-color: #181825;
    color: #cdd6f4;
    padding: 4px;
    border: 1px solid #45475a;
}
QStatusBar {
    background-color: #181825;
    color: #a6adc8;
}
QPushButton {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    border-radius: 4px;
    padding: 6px 16px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #b4befe;
}
QPushButton:disabled {
    background-color: #45475a;
    color: #6c7086;
}
QGroupBox {
    border: 1px solid #45475a;
    border-radius: 4px;
    margin-top: 8px;
    padding-top: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    padding: 0 4px;
}
QTabWidget::pane {
    border: 1px solid #45475a;
}
QTabBar::tab {
    background-color: #313244;
    padding: 6px 12px;
    border: 1px solid #45475a;
}
QTabBar::tab:selected {
    background-color: #89b4fa;
    color: #1e1e2e;
}
QCheckBox, QRadioButton, QLabel {
    color: #cdd6f4;
}
QSplitter::handle {
    background-color: #45475a;
}
"""

LIGHT_STYLE = """
QMainWindow, QDialog, QWidget {
    background-color: #eff1f5;
    color: #4c4f69;
    font-size: {font_size}pt;
}
QToolBar {
    background-color: #dce0e8;
    border: none;
    spacing: 4px;
    padding: 4px;
}
QToolButton {
    background-color: #ccd0da;
    border: 1px solid #bcc0cc;
    border-radius: 4px;
    padding: 6px 12px;
}
QToolButton:hover {
    background-color: #bac2de;
}
QTreeView, QTableView, QListWidget, QLineEdit, QComboBox, QSpinBox, QTextEdit {
    background-color: #ffffff;
    border: 1px solid #bcc0cc;
    border-radius: 4px;
    selection-background-color: #1e66f5;
    selection-color: #ffffff;
}
QHeaderView::section {
    background-color: #dce0e8;
    padding: 4px;
    border: 1px solid #bcc0cc;
}
QStatusBar {
    background-color: #dce0e8;
}
QPushButton {
    background-color: #1e66f5;
    color: #ffffff;
    border: none;
    border-radius: 4px;
    padding: 6px 16px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #3584e4;
}
QGroupBox {
    border: 1px solid #bcc0cc;
    border-radius: 4px;
    margin-top: 8px;
    padding-top: 8px;
}
QSplitter::handle {
    background-color: #bcc0cc;
}
"""

STATUS_COLORS = {
    "ok": "#a6e3a1",
    "warning": "#f9e2af",
    "error": "#f38ba8",
}

STATUS_COLORS_LIGHT = {
    "ok": "#40a02b",
    "warning": "#df8e1d",
    "error": "#d20f39",
}
