"""Tile rendered slide PNGs (slideNN.png) into contact_sheet.png in the same folder, 3 columns, numbered.

    python scripts/contact_sheet.py competition/championship_preview
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

folder = Path(sys.argv[1])
slides = sorted(folder.glob("slide*.png"))
cols, tw, th, pad = 3, 640, 360, 16
rows = -(-len(slides) // cols)
sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + 22) + pad), (5, 8, 15))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 16)
except OSError:
    font = ImageFont.load_default()
for i, path in enumerate(slides):
    x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + pad + 22)
    sheet.paste(Image.open(path).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y + 22))
    draw.text((x, y + 2), f"{i + 1:02d}", fill=(140, 157, 182), font=font)
sheet.save(folder / "contact_sheet.png")
print(f"contact sheet: {folder / 'contact_sheet.png'} ({len(slides)} slides)")
