"""Application theme: color palette and a global Qt stylesheet (QSS).

A clean, professional clinical aesthetic — calm blues, generous spacing, card-style
panels, and clear status colors for the three referral-urgency tiers.
"""

COLORS = {
    "primary": "#1F3864",
    "primary_light": "#2E75B6",
    "accent": "#1CA6A0",
    "bg": "#EEF2F7",
    "surface": "#FFFFFF",
    "text": "#1A2230",
    "muted": "#667085",
    "border": "#D8E0EA",
    "routine": "#2E7D32",
    "prompt": "#E65100",
    "emergency": "#C62828",
    "warn_bg": "#FFF4E5",
}

QSS = f"""
QWidget {{
    background: {COLORS['bg']};
    color: {COLORS['text']};
    font-family: 'Segoe UI', 'Arial';
    font-size: 14px;
}}
#Sidebar {{
    background: {COLORS['primary']};
    border: none;
}}
#Sidebar QLabel#Brand {{
    color: white; font-size: 16px; font-weight: 700; padding: 18px 16px;
}}
#Sidebar QLabel {{ color: #C9D6E8; }}
QPushButton#NavItem {{
    color: #C9D6E8; background: transparent; border: none; text-align: left;
    padding: 12px 18px; font-size: 14px; border-radius: 0px;
}}
QPushButton#NavItem:checked {{
    color: white; background: {COLORS['primary_light']};
    border-left: 4px solid {COLORS['accent']};
}}
QPushButton#NavItem:hover {{ color: white; }}

QPushButton#NavAction {{
    color: #DCE6F4; background: transparent; border: none; text-align: left;
    padding: 11px 18px; font-size: 14px; font-weight: 600;
}}
QPushButton#NavAction:hover {{ color: white; background: rgba(255,255,255,0.08); }}
QFrame#NavDivider {{ background: rgba(255,255,255,0.16); border: none; }}
#Sidebar QLabel#Muted {{ color: #8FA3C0; }}

#Card {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
}}
QLabel#H1 {{ font-size: 22px; font-weight: 700; color: {COLORS['primary']}; }}
QLabel#H2 {{ font-size: 16px; font-weight: 600; color: {COLORS['primary']}; }}
QLabel#Muted {{ color: {COLORS['muted']}; }}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {{
    background: white; border: 1px solid {COLORS['border']};
    border-radius: 8px; padding: 8px 10px; min-height: 20px;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus {{
    border: 1px solid {COLORS['primary_light']};
}}
QPushButton {{
    background: {COLORS['primary_light']}; color: white; border: none;
    border-radius: 8px; padding: 10px 18px; font-weight: 600;
}}
QPushButton:hover {{ background: {COLORS['primary']}; }}
QPushButton:disabled {{ background: #AEB9C7; }}
QPushButton#Secondary {{ background: white; color: {COLORS['primary']};
    border: 1px solid {COLORS['border']}; }}
QPushButton#Secondary:hover {{ background: #F2F6FB; }}

QProgressBar {{
    border: none; background: #DCE4EE; border-radius: 8px; height: 14px; text-align: center;
}}
QProgressBar::chunk {{ background: {COLORS['accent']}; border-radius: 8px; }}

QFrame#Banner {{ background: {COLORS['warn_bg']}; border: 1px solid #F0C98A;
    border-radius: 8px; }}
"""
