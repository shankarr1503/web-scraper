"""
Shared colour palette and typography constants.
Used by both Word and PDF exporters for brand consistency.
"""
# Brand colours (hex)
PRIMARY    = "#1A3C5E"   # deep navy
ACCENT     = "#E8A020"   # amber gold
TEXT       = "#2D2D2D"   # near-black body text
LIGHT_BG   = "#F5F7FA"   # off-white code block background
MUTED      = "#6B7280"   # grey for captions / notes
ERROR      = "#DC2626"   # red
SUCCESS    = "#16A34A"   # green

# Font sizes (pt)
FONT_SIZES = {
    "h1":      24,
    "h2":      18,
    "h3":      14,
    "h4":      12,
    "body":    11,
    "caption":  9,
    "code":     9,
}

# Font families
FONT_HEADING = "Calibri"
FONT_BODY    = "Calibri"
FONT_MONO    = "Courier New"

# Margins (inches, for Word)
MARGIN_TOP    = 1.0
MARGIN_BOTTOM = 1.0
MARGIN_LEFT   = 1.25
MARGIN_RIGHT  = 1.25


def hex_to_rgb(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
