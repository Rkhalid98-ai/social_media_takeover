"""Episode 1 cover: "WHICH ONE ARE YOU?" over the six forms on the set (from frames/lineup_preview.png),
with character-select numbers over their heads.

usage:
    python render/ep01_cover.py [out.png]      # default: episodes/01-every-type-of-job-seeker/export/cover_v1.png
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import GOLD, INK, ROOT, WHITE, Image, ImageDraw, font  # noqa: E402

EP = ROOT / "episodes/01-every-type-of-job-seeker"
# the forms' centers and head tops in lineup_preview.png
FORMS = [(160, 405), (480, 410), (800, 410), (1130, 420), (1440, 415), (1760, 410)]


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else EP / "export/cover_v1.png"
    img = Image.open(EP / "frames/lineup_preview.png").convert("RGBA")
    d = ImageDraw.Draw(img)
    # title on an ink game-UI banner
    text = "WHICH ONE ARE YOU?"
    f = font(132)
    tw = f.getlength(text)
    w, h = int(tw + 140), 230
    x0, y0 = (1920 - w) // 2, 58
    d.rounded_rectangle((x0 + 12, y0 + 14, x0 + w + 12, y0 + h + 14), radius=34, fill=(0, 0, 0, 70))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=34, fill=INK, outline=GOLD, width=10)
    d.text((960, y0 + h / 2 + 4), text, font=f, fill=WHITE, anchor="mm")
    # numbers over each form
    for i, (cx, top) in enumerate(FORMS):
        r = 40
        cy = top - 58
        d.rounded_rectangle((cx - r, cy - r, cx + r, cy + r), radius=16, fill=INK, outline=GOLD, width=6)
        d.text((cx, cy + 2), str(i + 1), font=font(50), fill=GOLD, anchor="mm")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
