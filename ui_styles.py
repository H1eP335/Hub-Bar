"""Hub-Bar v1.0.0 - ui_styles.py
Futuristic Control Center visual system. 4 themes, glass cards, neon glow.
"""
from PyQt6.QtWidgets import QWidget


THEMES = {
    "deep_cyber": {
        "name": "Deep Cyber",
        "bg": "#080D18",
        "card": "#111B2B",
        "card2": "#17263A",
        "accent": "#48A9FF",
        "glow": "#75C8FF",
        "text": "#F2F6FC",
        "text2": "#8496AC",
        "border": "rgba(117, 200, 255, 0.18)",
        "card_opacity": 0.92,
    },
    "obsidian_stealth": {
        "name": "Obsidian Stealth",
        "bg": "#0A0B0E",
        "card": "#14161D",
        "card2": "#1D202A",
        "accent": "#E2E8F0",
        "glow": "#FFFFFF",
        "text": "#F8FAFC",
        "text2": "#94A3B8",
        "border": "rgba(226, 232, 240, 0.16)",
        "card_opacity": 0.94,
    },
    "stark_arc": {
        "name": "Stark Arc",
        "bg": "#050B14",
        "card": "#0C192C",
        "card2": "#122540",
        "accent": "#00F0FF",
        "glow": "#70F8FF",
        "text": "#ECFEFF",
        "text2": "#67E8F9",
        "border": "rgba(0, 240, 255, 0.22)",
        "card_opacity": 0.90,
    },
    "amber_night": {
        "name": "Amber Night",
        "bg": "#120D08",
        "card": "#1F1710",
        "card2": "#2B2016",
        "accent": "#F59E0B",
        "glow": "#FBBF24",
        "text": "#FEF3C7",
        "text2": "#D97706",
        "border": "rgba(245, 158, 11, 0.20)",
        "card_opacity": 0.92,
    },
}

DEFAULT_THEME = "deep_cyber"


def get_theme(theme_name):
    if theme_name in THEMES:
        return THEMES[theme_name]
    return THEMES[DEFAULT_THEME]


def theme_names():
    return list(THEMES.keys())


def theme_display_name(theme_name):
    return get_theme(theme_name)["name"]


def hex_to_rgba(hex_color, alpha):
    cleaned = hex_color.lstrip("#")
    red = int(cleaned[0:2], 16)
    green = int(cleaned[2:4], 16)
    blue = int(cleaned[4:6], 16)
    return f"rgba({red}, {green}, {blue}, {alpha})"


def build_stylesheet(theme_name):
    theme = get_theme(theme_name)
    bg = theme["bg"]
    card = theme["card"]
    card2 = theme["card2"]
    accent = theme["accent"]
    glow = theme["glow"]
    text = theme["text"]
    text2 = theme["text2"]
    border = theme["border"]
    sheet = f"""
QWidget {{
    background-color: {bg};
    color: {text};
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}}
QFrame#GlassCard {{
    background-color: {card};
    border: 1px solid {border};
    border-top: 1px solid {glow};
    border-radius: 14px;
}}
QFrame#GlassCard2 {{
    background-color: {card2};
    border: 1px solid {border};
    border-radius: 10px;
}}
QPushButton {{
    background-color: {card2};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 7px 12px;
    font-weight: 600;
}}
QPushButton:hover {{
    border: 1px solid {accent};
    color: {glow};
}}
QPushButton:pressed {{
    background-color: {accent};
    color: {bg};
}}
QPushButton#AccentButton {{
    background-color: {accent};
    color: {bg};
    border: 1px solid {glow};
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 700;
}}
QPushButton#AccentButton:hover {{
    background-color: {glow};
}}
QPushButton#GhostButton {{
    background-color: transparent;
    border: 1px solid transparent;
    color: {text2};
    padding: 6px 8px;
}}
QPushButton#GhostButton:hover {{
    color: {glow};
    border: 1px solid {border};
}}
QLineEdit, QTimeEdit, QDateEdit, QComboBox {{
    background-color: {card2};
    color: {text};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 7px 9px;
    selection-background-color: {accent};
    selection-color: {bg};
}}
QListWidget, QTextEdit {{
    background-color: {card2};
    color: {text};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 6px;
}}
QListWidget::item {{
    padding: 6px;
    border-radius: 6px;
}}
QListWidget::item:selected {{
    background-color: {accent};
    color: {bg};
}}
QCheckBox {{
    color: {text};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {accent};
    background: {card2};
}}
QCheckBox::indicator:checked {{
    background: {accent};
}}
QTabWidget::pane {{
    border: 1px solid {border};
    border-radius: 12px;
    background: {card};
    padding: 10px;
}}
QTabBar::tab {{
    background: {card2};
    color: {text2};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 8px 14px;
    margin-right: 4px;
}}
QTabBar::tab:selected {{
    background: {accent};
    color: {bg};
    font-weight: 700;
}}
QTabBar::tab:hover {{
    color: {glow};
}}
QProgressBar {{
    background-color: {card2};
    border: 1px solid {border};
    border-radius: 7px;
    height: 14px;
    text-align: center;
    color: {text};
    font-size: 10px;
}}
QProgressBar::chunk {{
    background-color: {accent};
    border-radius: 6px;
    width: 12px;
}}
QSlider::groove:horizontal {{
    height: 6px;
    background: {card2};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 16px;
    height: 16px;
    background: {accent};
    border: 1px solid {glow};
    border-radius: 8px;
}}
QScrollArea {{
    border: none;
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {accent};
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QMenu {{
    background-color: {card};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 8px 22px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background-color: {accent};
    color: {bg};
}}
QLabel#TitleLabel {{
    font-size: 20px;
    font-weight: 800;
    color: {text};
}}
QLabel#SubtitleLabel {{
    font-size: 12px;
    color: {text2};
}}
QLabel#BigClock {{
    font-family: "Consolas", "JetBrains Mono", monospace;
    font-size: 42px;
    font-weight: 800;
    color: {text};
}}
QLabel#MonoLabel {{
    font-family: "Consolas", monospace;
    font-variant-numeric: tabular-nums;
}}
"""
    return sheet


def card_stylesheet(theme_name):
    theme = get_theme(theme_name)
    return (
        f"background-color: {theme['card']};"
        f"border: 1px solid {theme['border']};"
        f"border-top: 1px solid {theme['glow']};"
        f"border-radius: 14px;"
    )


def apply_stylesheet(widget, theme_name):
    if isinstance(widget, QWidget):
        widget.setStyleSheet(build_stylesheet(theme_name))


def accent_color(theme_name):
    return get_theme(theme_name)["accent"]


def glow_color(theme_name):
    return get_theme(theme_name)["glow"]


def text_color(theme_name):
    return get_theme(theme_name)["text"]


def text2_color(theme_name):
    return get_theme(theme_name)["text2"]


def card_color(theme_name):
    return get_theme(theme_name)["card"]


def bg_color(theme_name):
    return get_theme(theme_name)["bg"]