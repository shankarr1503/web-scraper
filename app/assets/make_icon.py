"""Generate EdTech Author app icon (app/assets/icon.ico)."""
from PIL import Image, ImageDraw, ImageFont
import os, math

def make_icon():
    sizes = [256, 128, 64, 48, 32, 16]
    frames = []

    for size in sizes:
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        # Background rounded rect (blue gradient simulation via ellipse fill)
        pad = int(size * 0.04)
        r = int(size * 0.18)
        bg_color = (37, 99, 235)       # blue-600
        accent   = (99, 179, 237)      # light blue

        # Draw rounded rectangle background
        d.rounded_rectangle([pad, pad, size - pad, size - pad],
                            radius=r, fill=bg_color)

        # ── Book shape ──────────────────────────────────────────────────────
        bx1 = int(size * 0.18)
        bx2 = int(size * 0.82)
        by1 = int(size * 0.20)
        by2 = int(size * 0.80)
        spine = int(size * 0.44)       # vertical spine x

        # Pages (right half)
        d.rectangle([spine, by1, bx2, by2], fill=(255, 255, 255, 240))

        # Cover (left half)
        d.rectangle([bx1, by1, spine, by2], fill=(224, 242, 255, 255))

        # Spine line
        d.rectangle([spine - int(size*0.015), by1, spine + int(size*0.015), by2],
                    fill=(30, 64, 175))

        # Lines on right page (text lines)
        if size >= 32:
            lw = max(1, int(size * 0.025))
            gap = (by2 - by1) // 6
            lx1 = spine + int(size * 0.06)
            lx2 = bx2 - int(size * 0.06)
            for i in range(1, 5):
                ly = by1 + gap * i
                d.rectangle([lx1, ly - lw, lx2, ly + lw], fill=accent)

        # Star / AI sparkle on cover (top-left quadrant)
        if size >= 48:
            cx = int((bx1 + spine) / 2)
            cy = int((by1 + by2) / 2)
            sr = int(size * 0.10)
            points = []
            for i in range(10):
                angle = math.pi / 5 * i - math.pi / 2
                radius = sr if i % 2 == 0 else sr // 2
                points.append((cx + radius * math.cos(angle),
                                cy + radius * math.sin(angle)))
            d.polygon(points, fill=(255, 215, 0))   # gold star

        frames.append(img)

    out_path = os.path.join(os.path.dirname(__file__), "icon.ico")
    frames[0].save(out_path, format="ICO",
                   sizes=[(f.width, f.height) for f in frames],
                   append_images=frames[1:])
    print(f"Icon saved: {out_path}")
    return out_path

if __name__ == "__main__":
    make_icon()
