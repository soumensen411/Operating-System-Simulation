"""Theme tokens for the graphite + amber timetable board aesthetic.
Harmonized with styles.cpu_theme so the entire project shares one cohesive visual language.
"""
from styles import cpu_theme as T

# Base surfaces
BG = T.BG              # "#141414" deep neutral graphite page
BG2 = T.PANEL          # "#1B1B1B" raised panel surface
BG3 = T.INSET          # "#242423" tertiary / inset surface
CARD = T.PANEL         # "#1B1B1B" card base
CARD_SOLID = T.PANEL   # "#1B1B1B"
CARD_GLASS = T.PANEL   # "#1B1B1B"
CARD_HOVER = T.INSET   # "#242423" hover / selected row
LINE = T.LINE          # "#2E2E2C" hairlines
BORDER = T.LINE        # "#2E2E2C"
BORDER_GLOW = T.AMBER  # "#F2A33A"
BORDER_ACCENT = T.AMBER # "#F2A33A"
BORDER_NEON = T.AMBER  # "#F2A33A" signal lamp amber

# Accents
ACCENT = T.AMBER              # "#F2A33A" signal lamp amber
ACCENT_LIGHT = T.AMBER_HOVER  # "#F5B25A"
ACCENT_DIM = "rgba(242, 163, 58, 0.15)"
ACCENT_NEON = T.AMBER         # "#F2A33A"
ACCENT2 = "#E5A038"           # Golden amber
ACCENT2_LIGHT = "#F5B25A"
ACCENT2_DIM = "rgba(229, 160, 56, 0.15)"
ON_ACCENT = T.ON_AMBER        # "#1A1204" (dark text on amber, 9:1 contrast)
TEXT_ON_ACCENT = T.ON_AMBER

# Gradient endpoints
GRAD_START = T.AMBER
GRAD_MID = "#E5A038"
GRAD_END = "#D97706"

# Functional statuses
SUCCESS = "#4ADE80"           # Crisp green
SUCCESS_DIM = "rgba(74, 222, 128, 0.15)"
WARNING = T.AMBER             # Signal amber
WARNING_DIM = "rgba(242, 163, 58, 0.15)"
ERROR = "#EF4444"             # Red
ERROR_DIM = "rgba(239, 68, 68, 0.15)"
INFO = "#60A5FA"              # Blue

# Typography
TEXT = T.TEXT                 # "#ECEBE8" primary text
TEXT2 = T.TEXT2               # "#A3A29D" secondary text
TEXT3 = T.TEXT3               # "#86857F" muted captions / meta
TEXT_MUTED = T.TEXT3          # "#86857F" backwards compat
TEXT_PRIMARY = T.TEXT
TEXT_SECONDARY = T.TEXT2

# Idle / empty states
IDLE = "#2B2B2A"              # Idle blocks
BLOCK = T.BLOCK               # "#55544F" completed CPU blocks

# Curated process colors harmonious with graphite & amber
PROCESS_COLORS = [
    "#F2A33A",  # Signal Amber
    "#60A5FA",  # Sky Blue
    "#34D399",  # Mint
    "#F472B6",  # Pink
    "#A78BFA",  # Purple
    "#38BDF8",  # Cyan
    "#FB923C",  # Orange
    "#4ADE80",  # Green
    "#FACC15",  # Yellow
    "#E879F9",  # Fuchsia
]


def color_for(index: int) -> str:
    return PROCESS_COLORS[index % len(PROCESS_COLORS)]
