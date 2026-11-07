"""Theme colors for the dark emerald & glassmorphism visual style."""

# Deep dark obsidian & emerald glass theme
BG = "#070E0A"             # Deepest dark forest obsidian
BG2 = "#0C1712"            # Dark emerald surface
CARD = "#0F2018"           # Dark emerald glass card base
CARD_GLASS = "rgba(15, 32, 24, 0.72)"  # Frosted glass
CARD_HOVER = "#162E23"     # Card hover highlight
BORDER = "rgba(52, 211, 153, 0.22)"   # Frosted mint rim
BORDER_NEON = "#00F5A0"    # Vibrant neon emerald glow

ACCENT = "#10B981"         # Emerald green (Fluent primary theme)
ACCENT_LIGHT = "#34D399"   # Mint green
ACCENT_NEON = "#00F5A0"    # High-voltage neon green
ACCENT2 = "#06B6D4"        # Electric cyan / neon teal (matches Image 2 context menu glow)

SUCCESS = "#10B981"        # Neon emerald
WARNING = "#F59E0B"        # Amber
ERROR = "#EF4444"          # Coral red
TEXT = "#F0FDF4"           # Mint tinted white
TEXT2 = "#94A3B8"          # Slate sage
IDLE = "#152E22"           # Jade idle

PROCESS_COLORS = [
    "#10B981",  # Emerald
    "#06B6D4",  # Cyan
    "#34D399",  # Mint
    "#00F5A0",  # Neon Green
    "#8B5CF6",  # Violet
    "#F59E0B",  # Amber
    "#EC4899",  # Neon Pink
    "#3B82F6",  # Electric Blue
    "#F97316",  # Orange
    "#14B8A6",  # Teal
]


def color_for(index: int) -> str:
    return PROCESS_COLORS[index % len(PROCESS_COLORS)]
