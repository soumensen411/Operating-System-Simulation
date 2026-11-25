"""Design tokens: Dark theme (#101010 / #1B1B1B / #F2A437) and White theme (#F8F9FA / #FFFFFF / #D97706)."""
from __future__ import annotations

import sys

_DARK = True

DARK_PALETTE: dict[str, object] = {
    "BG": "#101010",
    "PANEL": "#1B1B1B",
    "PANEL_GLASS_HOVER": "#242424",
    "INSET": "#242424",
    "LINE": "#282828",
    "LINE_HOVER": "#383838",
    "NAV_BG": "#141414",
    "NAV_BORDER": "#222222",
    "NAV_HOVER": "#1F1F1F",
    "SCROLL_HANDLE": "#333333",
    "SCROLL_HANDLE_HOVER": "#444444",
    "PLAY_DISABLED": "#4A3A25",
    "TEXT": "#F4F4F4",
    "TEXT2": "#A8A8A8",
    "TEXT3": "#707070",
    "BLOCK": "#3D3D3D",
    "GOLDEN": "#F2A437",
    "GOLDEN_HOVER": "#F6B858",
    "GOLDEN_PRESSED": "#DD8F26",
    "GOLDEN_DIM": "#2A241A",
    "ON_GOLDEN": "#1A1204",
    "SUCCESS": "#52C46A",
    "SUCCESS_DIM": "#1D3B23",
    "ERROR": "#E55353",
    "ERROR_DIM": "#4A1B1B",
    "PROCESS_COLORS": [
        "#F2A437",  # Golden
        "#38BDF8",  # Cyber Cyan
        "#A78BFA",  # Cyber Violet
        "#F472B6",  # Pink
        "#4ADE80",  # Green
        "#FB923C",  # Orange
        "#E879F9",  # Magenta
        "#34D399",  # Mint
    ],
}

LIGHT_PALETTE: dict[str, object] = {
    "BG": "#F5F6F8",
    "PANEL": "#FFFFFF",
    "PANEL_GLASS_HOVER": "#F0F2F5",
    "INSET": "#F1F3F5",
    "LINE": "#E2E8F0",
    "LINE_HOVER": "#CBD5E1",
    "NAV_BG": "#FFFFFF",
    "NAV_BORDER": "#E5E7EB",
    "NAV_HOVER": "#F3F4F6",
    "SCROLL_HANDLE": "#CBD5E1",
    "SCROLL_HANDLE_HOVER": "#94A3B8",
    "PLAY_DISABLED": "#FDE68A",
    "TEXT": "#111827",
    "TEXT2": "#4B5563",
    "TEXT3": "#6B7280",
    "BLOCK": "#E2E8F0",
    "GOLDEN": "#D97706",
    "GOLDEN_HOVER": "#B45309",
    "GOLDEN_PRESSED": "#92400E",
    "GOLDEN_DIM": "#FEF3C7",
    "ON_GOLDEN": "#FFFFFF",
    "SUCCESS": "#16A34A",
    "SUCCESS_DIM": "#DCFCE7",
    "ERROR": "#DC2626",
    "ERROR_DIM": "#FEE2E2",
    "PROCESS_COLORS": [
        "#D97706",  # Amber
        "#0284C7",  # Sky Blue
        "#7C3AED",  # Violet
        "#DB2777",  # Pink
        "#16A34A",  # Green
        "#EA580C",  # Orange
        "#C026D3",  # Magenta
        "#0D9488",  # Teal
    ],
}


def is_dark() -> bool:
    return _DARK


def set_dark_theme(dark: bool = True) -> None:
    """Update all color tokens in-place for dark or white (light) theme."""
    global _DARK
    _DARK = bool(dark)
    p = DARK_PALETTE if _DARK else LIGHT_PALETTE

    tokens: dict[str, object] = {
        "BG": p["BG"],
        "PANEL": p["PANEL"],
        "PANEL_GLASS": p["PANEL"],
        "PANEL_GLASS_HOVER": p["PANEL_GLASS_HOVER"],
        "INSET": p["INSET"],
        "INSET_GLASS": p["INSET"],
        "LINE": p["LINE"],
        "LINE_GLASS": p["LINE"],
        "LINE_SHINE": p["LINE"],
        "LINE_HOVER": p["LINE_HOVER"],
        "NAV_BG": p["NAV_BG"],
        "NAV_BORDER": p["NAV_BORDER"],
        "NAV_HOVER": p["NAV_HOVER"],
        "SCROLL_HANDLE": p["SCROLL_HANDLE"],
        "SCROLL_HANDLE_HOVER": p["SCROLL_HANDLE_HOVER"],
        "PLAY_DISABLED": p["PLAY_DISABLED"],
        "TEXT": p["TEXT"],
        "TEXT2": p["TEXT2"],
        "TEXT3": p["TEXT3"],
        "BLOCK": p["BLOCK"],
        "GOLDEN": p["GOLDEN"],
        "GOLDEN_HOVER": p["GOLDEN_HOVER"],
        "GOLDEN_PRESSED": p["GOLDEN_PRESSED"],
        "GOLDEN_GLOW": p["GOLDEN"],
        "GOLDEN_DIM": p["GOLDEN_DIM"],
        "ON_GOLDEN": p["ON_GOLDEN"],
        "AMBER": p["GOLDEN"],
        "AMBER_HOVER": p["GOLDEN_HOVER"],
        "AMBER_PRESSED": p["GOLDEN_PRESSED"],
        "ON_AMBER": p["ON_GOLDEN"],
        "NEON": p["GOLDEN"],
        "NEON_HOVER": p["GOLDEN_HOVER"],
        "NEON_PRESSED": p["GOLDEN_PRESSED"],
        "NEON_GLOW": p["GOLDEN"],
        "NEON_DIM": p["GOLDEN_DIM"],
        "ON_NEON": p["ON_GOLDEN"],
        "SUCCESS": p["SUCCESS"],
        "SUCCESS_DIM": p["SUCCESS_DIM"],
        "ERROR": p["ERROR"],
        "ERROR_DIM": p["ERROR_DIM"],
        "WARNING": p["GOLDEN"],
        "BG2": p["PANEL"],
        "BG3": p["INSET"],
        "CARD": p["INSET"],
        "CARD_SOLID": p["PANEL"],
        "CARD_GLASS": p["PANEL"],
        "CARD_HOVER": p["INSET"],
        "BORDER": p["LINE"],
        "BORDER_GLOW": p["GOLDEN"],
        "BORDER_ACCENT": p["GOLDEN"],
        "BORDER_NEON": p["GOLDEN"],
        "ACCENT": p["GOLDEN"],
        "ACCENT_LIGHT": p["GOLDEN_HOVER"],
        "ACCENT_DIM": p["GOLDEN_DIM"],
        "ACCENT_NEON": p["GOLDEN"],
        "ACCENT2": p["TEXT2"],
        "ACCENT2_LIGHT": p["TEXT"],
        "IDLE": p["LINE"],
        "SAFE": p["SUCCESS"],
        "DANGER": p["ERROR"],
        "TEXT_MUTED": p["TEXT3"],
        "TEXT_PRIMARY": p["TEXT"],
        "TEXT_SECONDARY": p["TEXT2"],
        "TEXT_ON_ACCENT": p["ON_GOLDEN"],
        "PROCESS_COLORS": p["PROCESS_COLORS"],
    }

    g = globals()
    g.update(tokens)

    # Keep styles.design and styles.cpu_theme in sync if already imported
    for mod_name in ("styles.design", "styles.cpu_theme"):
        mod = sys.modules.get(mod_name)
        if mod is not None:
            for k, v in tokens.items():
                if hasattr(mod, k):
                    setattr(mod, k, v)


def color_for(index: int) -> str:
    return PROCESS_COLORS[index % len(PROCESS_COLORS)]


# Initialize with dark theme by default
set_dark_theme(True)
