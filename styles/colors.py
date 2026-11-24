"""Design tokens: Solid dark black background, #1B1B1B panels, and #F2A437 golden elements."""

# Solid dark black canvas and #1B1B1B panel surfaces (no glass transparency)
BG = "#101010"              # Deep solid dark black canvas background
PANEL = "#1B1B1B"           # Solid #1B1B1B raised panel surface
PANEL_GLASS = PANEL         # Kept as alias for backwards compatibility
PANEL_GLASS_HOVER = "#242424"
INSET = "#242424"           # Solid inset elements, cards, inputs
INSET_GLASS = INSET
LINE = "#282828"            # Solid hairlines and borders
LINE_GLASS = LINE
LINE_SHINE = LINE

# Typography: crisp white and neutral slate
TEXT = "#F4F4F4"            # Primary text
TEXT2 = "#A8A8A8"           # Secondary text
TEXT3 = "#707070"           # Muted captions & metadata
BLOCK = "#3D3D3D"           # Neutral work blocks

# Golden Element Colors (#F2A437)
GOLDEN = "#F2A437"
GOLDEN_HOVER = "#F6B858"
GOLDEN_PRESSED = "#DD8F26"
GOLDEN_GLOW = GOLDEN
GOLDEN_DIM = "#2A241A"
ON_GOLDEN = "#1A1204"       # High-contrast dark text on golden

# Accent & Amber tokens mapped to golden
AMBER = GOLDEN
AMBER_HOVER = GOLDEN_HOVER
AMBER_PRESSED = GOLDEN_PRESSED
ON_AMBER = ON_GOLDEN

# Neon aliases mapped to golden for seamless backward compatibility
NEON = GOLDEN
NEON_HOVER = GOLDEN_HOVER
NEON_PRESSED = GOLDEN_PRESSED
NEON_GLOW = GOLDEN_GLOW
NEON_DIM = GOLDEN_DIM
ON_NEON = ON_GOLDEN

# Semantic statuses
SUCCESS = "#52C46A"         # Safe, hit, granted
SUCCESS_DIM = "#1D3B23"
ERROR = "#E55353"           # Unsafe, fault, denied
ERROR_DIM = "#4A1B1B"
WARNING = GOLDEN

# Legacy aliases for backward compatibility across all modules
BG2 = PANEL
BG3 = INSET
CARD = INSET
CARD_SOLID = PANEL
CARD_GLASS = PANEL
CARD_HOVER = "#242424"
BORDER = LINE
BORDER_GLOW = GOLDEN
BORDER_ACCENT = GOLDEN
BORDER_NEON = GOLDEN
ACCENT = GOLDEN
ACCENT_LIGHT = GOLDEN_HOVER
ACCENT_DIM = GOLDEN_DIM
ACCENT_NEON = GOLDEN
ACCENT2 = TEXT2
ACCENT2_LIGHT = TEXT
IDLE = LINE
SAFE = SUCCESS
DANGER = ERROR
TEXT_MUTED = TEXT3
TEXT_PRIMARY = TEXT
TEXT_SECONDARY = TEXT2
TEXT_ON_ACCENT = ON_GOLDEN

# Categorical cyber palette for processes and resources featuring golden primary
PROCESS_COLORS = [
    "#F2A437",  # Golden
    "#38BDF8",  # Cyber Cyan
    "#A78BFA",  # Cyber Violet
    "#F472B6",  # Pink
    "#4ADE80",  # Green
    "#FB923C",  # Orange
    "#E879F9",  # Magenta
    "#34D399",  # Mint
]


def color_for(index: int) -> str:
    return PROCESS_COLORS[index % len(PROCESS_COLORS)]
