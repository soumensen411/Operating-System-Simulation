"""Design tokens: dark obsidian glassmorphism with neon emerald / mint accents.
Inspired by the GLASSERMORTISIN and Neon Glass design specs.
"""

# Obsidian glass surfaces with deep dark greenish/teal undertones
BG = "#080E10"              # Deep canvas background
PANEL = "#0F181A"           # Frosted glass panel surface
PANEL_GLASS = "rgba(15, 25, 27, 0.82)"
PANEL_GLASS_HOVER = "rgba(22, 38, 41, 0.90)"
INSET = "#142326"           # Inset elements, cards, inputs
INSET_GLASS = "rgba(20, 35, 38, 0.70)"
LINE = "#1C3336"            # Hairlines, subtle borders
LINE_GLASS = "rgba(255, 255, 255, 0.12)"     # Polished glass border
LINE_SHINE = "rgba(255, 255, 255, 0.28)"     # Specular top rim shine

# Typography: crisp ice-white and muted sage/slate
TEXT = "#F2F7F6"            # Primary text
TEXT2 = "#9BB4B0"           # Secondary text
TEXT3 = "#68827E"           # Muted captions & metadata
BLOCK = "#233A3D"           # Neutral work blocks

# Vibrant Neon Emerald / Mint (matches the Neon Glass inspiration images)
NEON = "#00E5A3"
NEON_HOVER = "#24F8B7"
NEON_PRESSED = "#00BD86"
NEON_GLOW = "rgba(0, 229, 163, 0.35)"
NEON_DIM = "rgba(0, 229, 163, 0.12)"
ON_NEON = "#031711"         # High-contrast dark text on neon emerald

# Amber / Primary Accent tokens mapped to neon emerald
AMBER = NEON
AMBER_HOVER = NEON_HOVER
AMBER_PRESSED = NEON_PRESSED
ON_AMBER = ON_NEON

# Semantic statuses
SUCCESS = "#00E5A3"         # Safe, hit, granted
SUCCESS_DIM = "#0D382B"
ERROR = "#FF5C5C"           # Unsafe, fault, denied
ERROR_DIM = "#4A1818"
WARNING = "#FBBF24"

# Legacy aliases for backward compatibility across all modules
BG2 = PANEL
BG3 = INSET
CARD = INSET
CARD_SOLID = PANEL
CARD_GLASS = PANEL_GLASS
CARD_HOVER = INSET
BORDER = LINE
BORDER_GLOW = NEON
BORDER_ACCENT = NEON
BORDER_NEON = NEON
ACCENT = NEON
ACCENT_LIGHT = NEON_HOVER
ACCENT_DIM = NEON_DIM
ACCENT_NEON = NEON
ACCENT2 = TEXT2
IDLE = LINE
SAFE = SUCCESS
DANGER = ERROR
TEXT_MUTED = TEXT3
TEXT_PRIMARY = TEXT
TEXT_SECONDARY = TEXT2
TEXT_ON_ACCENT = ON_NEON

# Categorical cyber glass palette for processes and resources
PROCESS_COLORS = [
    "#00E5A3",  # Neon Emerald
    "#38BDF8",  # Neon Cyan
    "#818CF8",  # Neon Indigo
    "#C084FC",  # Neon Purple
    "#F472B6",  # Neon Pink
    "#FB923C",  # Neon Orange
    "#FACC15",  # Neon Yellow
    "#2DD4BF",  # Neon Teal
]


def color_for(index: int) -> str:
    return PROCESS_COLORS[index % len(PROCESS_COLORS)]
