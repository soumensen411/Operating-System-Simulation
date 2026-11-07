"""Theme colors — Modern Windows 11 Glassmorphism with dark slate & cyan-violet accents."""

# ── Base surfaces ──────────────────────────────────────────────────────
BG = "#0A0E1A"              # Deep dark navy-charcoal
BG2 = "#0F1525"             # Slightly lighter surface
BG3 = "#151D30"             # Tertiary surface / elevated

# ── Glassmorphism card layers ──────────────────────────────────────────
CARD = "rgba(18, 26, 46, 0.72)"          # Frosted glass base
CARD_SOLID = "#121A2E"                    # Fallback solid card
CARD_HOVER = "rgba(24, 34, 58, 0.82)"    # Glass hover
CARD_GLASS = "rgba(22, 32, 56, 0.65)"    # Lighter frosted glass
BORDER = "rgba(99, 179, 237, 0.18)"      # Subtle frost rim
BORDER_GLOW = "rgba(56, 189, 248, 0.45)" # Focused / hovered neon rim
BORDER_ACCENT = "rgba(139, 92, 246, 0.35)"  # Violet accent rim

# ── Primary accent: Electric Cyan ──────────────────────────────────────
ACCENT = "#38BDF8"          # Sky-cyan primary
ACCENT_LIGHT = "#7DD3FC"    # Lighter cyan
ACCENT_DIM = "rgba(56, 189, 248, 0.15)"  # Subtle cyan background
ACCENT_NEON = "#22D3EE"     # High-voltage cyan glow

# ── Secondary accent: Violet ──────────────────────────────────────────
ACCENT2 = "#8B5CF6"         # Purple / violet
ACCENT2_LIGHT = "#A78BFA"   # Lighter violet
ACCENT2_DIM = "rgba(139, 92, 246, 0.15)"

# ── Gradient endpoints ─────────────────────────────────────────────────
GRAD_START = "#38BDF8"      # Cyan
GRAD_MID = "#818CF8"        # Indigo
GRAD_END = "#A78BFA"        # Violet

# ── Semantic colors ────────────────────────────────────────────────────
SUCCESS = "#10B981"         # Emerald green
SUCCESS_DIM = "rgba(16, 185, 129, 0.15)"
WARNING = "#F59E0B"         # Amber
WARNING_DIM = "rgba(245, 158, 11, 0.15)"
ERROR = "#EF4444"           # Red
ERROR_DIM = "rgba(239, 68, 68, 0.15)"
INFO = "#3B82F6"            # Blue

# ── Typography ─────────────────────────────────────────────────────────
TEXT = "#F1F5F9"            # Bright white-slate
TEXT2 = "#94A3B8"           # Secondary slate gray
TEXT_MUTED = "#64748B"      # Muted / disabled text
TEXT_ON_ACCENT = "#FFFFFF"  # Text on accent backgrounds

# ── Idle / empty states ───────────────────────────────────────────────
IDLE = "#1E293B"            # Dark slate for idle blocks

# ── Process colors for Gantt charts, memory blocks, etc. ──────────────
PROCESS_COLORS = [
    "#38BDF8",  # Cyan
    "#8B5CF6",  # Violet
    "#10B981",  # Emerald
    "#F59E0B",  # Amber
    "#EC4899",  # Pink
    "#3B82F6",  # Blue
    "#F97316",  # Orange
    "#06B6D4",  # Teal
    "#A78BFA",  # Light Violet
    "#14B8A6",  # Cyan-teal
    "#E879F9",  # Fuchsia
    "#FBBF24",  # Yellow
]


def color_for(index: int) -> str:
    return PROCESS_COLORS[index % len(PROCESS_COLORS)]
