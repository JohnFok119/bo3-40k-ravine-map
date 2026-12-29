"""Draws the lower level from above, cut at eye height: grey is solid, dark is free. Run: uv run tools/plan.py"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT/'mapgen'))
import build_map as B  # noqa: E402
import layout as L  # noqa: E402

CUT = L.DEEP+60
SCALE = .3          # pixels per unit
EDGE = 200          # units of rock drawn around the rooms
FREE, SOLID, LINE, TEXT = (38, 40, 48), (150, 150, 150), (90, 170, 230), (255, 225, 120)


def main():
    rooms = [c for c in L.CELLS if c.area in ('arena', 'hall', 'boss')]
    xs, ys = zip(*(p for c in rooms for p in c.outline))
    west, east, south, north = min(xs)-EDGE, max(xs)+EDGE, min(ys)-EDGE, max(ys)+EDGE

    def pixel(x, y):
        return (x-west)*SCALE, (north-y)*SCALE

    picture = Image.new('RGB', (round((east-west)*SCALE), round((north-south)*SCALE)), SOLID)
    draw = ImageDraw.Draw(picture)
    for cell in L.CELLS:
        if cell.floor <= CUT < cell.top:
            draw.polygon([pixel(*p) for p in cell.outline], fill=FREE)
    for brush in B.solids():
        if min(brush.low) <= CUT < max(brush.high):
            draw.polygon([pixel(*p) for p in brush.outline], fill=SOLID)
    for a, b in L.PATHS:
        draw.line([pixel(*L.CLEARINGS[a]), pixel(*L.CLEARINGS[b])], fill=LINE, width=2)
    for name, at in L.CLEARINGS.items():
        x, y = pixel(*at)
        draw.ellipse((x-5, y-5, x+5, y+5), fill=TEXT)
        draw.text((x+8, y-24), name, fill=TEXT, font_size=22)

    target = ROOT/'out/pics/arena-plan.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    picture.save(target)
    print(target)


if __name__ == '__main__':
    main()
