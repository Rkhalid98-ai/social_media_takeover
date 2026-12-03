"""Cut characters out of plain white backgrounds into transparent PNGs.

Removes only the white area connected to the image border (a flood fill), so
white parts *inside* the character (sneakers, shirts, paper) stay, as long as
the lineart encloses them. Output is cropped to the character with a small margin.

usage:
    python tools/cutout.py <image> [<image> ...] [--out DIR] [--thresh 40]

Writes <name>_cutout.png next to each input (or into --out).
Check the result on a dark background: a leak shows up as a missing white area.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

MARKER = (255, 0, 255)


def cutout(src: Path, dst: Path, thresh: int = 40, pad: int = 12) -> tuple[int, int]:
    im = Image.open(src).convert("RGB")
    w, h = im.size
    work = im.copy()
    step = 20
    seeds = ([(x, 0) for x in range(0, w, step)] + [(x, h - 1) for x in range(0, w, step)] +
             [(0, y) for y in range(0, h, step)] + [(w - 1, y) for y in range(0, h, step)])
    for s in seeds:
        px = work.getpixel(s)
        if px != MARKER and min(px) > 200:  # only start fills on near-white border pixels
            ImageDraw.floodfill(work, s, MARKER, thresh=thresh)

    diff = ImageChops.difference(work, Image.new("RGB", (w, h), MARKER)).convert("L")
    mask = diff.point(lambda v: 255 if v > 0 else 0)
    mask = mask.filter(ImageFilter.MinFilter(3))       # shave the light anti-aliased fringe
    mask = mask.filter(ImageFilter.GaussianBlur(0.7))  # soften the edge

    out = im.convert("RGBA")
    out.putalpha(mask)
    box = mask.point(lambda v: 255 if v > 8 else 0).getbbox()
    if box:
        box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, w), min(box[3] + pad, h))
        out = out.crop(box)
    out.save(dst)
    return out.size


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", default=None)
    ap.add_argument("--thresh", type=int, default=40, help="how far from white still counts as background (default 40)")
    args = ap.parse_args()
    for p in map(Path, args.images):
        out_dir = Path(args.out) if args.out else p.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        dst = out_dir / f"{p.stem}_cutout.png"
        size = cutout(p, dst, args.thresh)
        print(f"{dst}  {size[0]}x{size[1]}")


if __name__ == "__main__":
    main()
