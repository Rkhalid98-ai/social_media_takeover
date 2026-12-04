"""Episode 1 covers for each platform, composed from approved art (no AI-rendered text):

    export/cover_vertical_v1.png   1080x1920  Instagram Reels / TikTok cover; everything important sits inside
                                              the centered 1080x1440 area that the Instagram profile grid (3:4) keeps
    export/thumb_youtube_v1.png    1280x720   YouTube thumbnail: big shocked Hiro + the question + six faces

usage:
    python render/ep01_covers.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import (GOLD, INK, RED, ROOT, WHITE, Image, ImageDraw,  # noqa: E402
                 card_image, character, font, scaled)

EP = ROOT / "episodes/01-every-type-of-job-seeker"
FACES = ("newgrad", "switcher", "laidoff", "returner", "overqualified", "perfect")
NAMES = ("NEW GRAD", "SWITCHER", "LAID OFF", "GAP", "OVERQUALIFIED", "PERFECT?")


def grid_bg(w, h, floor=None):
    img = Image.new("RGBA", (w, h), (238, 242, 246, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 48):
        d.line([(x, 0), (x, h)], fill=(213, 222, 232), width=1)
    for y in range(0, h, 48):
        d.line([(0, y), (w, y)], fill=(213, 222, 232), width=1)
    if floor:
        d.rectangle((0, floor, w, h), fill=(226, 231, 239))
        d.line([(0, floor), (w, floor)], fill=(200, 208, 220), width=3)
    return img


def title_block(lines, size, pad=48, outline=GOLD):
    f = font(size)
    tw = max(f.getlength(l) for l in lines)
    lh = int(size * 1.08)
    w, h = int(tw + 2 * pad), lh * len(lines) + 2 * pad - int(size * 0.1)
    img = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((12, 14, w + 12, h + 14), radius=40, fill=(0, 0, 0, 70))
    d.rounded_rectangle((0, 0, w, h), radius=40, fill=INK, outline=outline, width=10)
    y = pad
    for i, l in enumerate(lines):
        d.text((w / 2, y + size / 2), l, font=f, fill=WHITE if i == 0 else GOLD, anchor="mm")
        y += lh
    return img


def label(text, size=30, fg=INK, bg=WHITE):
    f = font(size)
    tw = f.getlength(text)
    img = Image.new("RGBA", (int(tw + 36), size + 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=14, fill=bg, outline=INK, width=4)
    d.text((img.width / 2, img.height / 2), text, font=f, fill=fg, anchor="mm")
    return img


def paste_c(canvas, img, cx, cy):
    canvas.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def vertical():
    W, H = 1080, 1920
    img = grid_bg(W, H)
    # 3:4 safe area: y 240..1680
    paste_c(img, title_block(["WHICH ONE", "ARE YOU?"], 128), W / 2, 430)
    for i in range(6):
        c = scaled(card_image(i + 1, face=FACES[i], outline=RED if i == 5 else None), 1.12)
        cx, cy = 210 + (i % 3) * 330, 870 + (i // 3) * 420
        paste_c(img, c, cx, cy)
        paste_c(img, label(NAMES[i], 26, RED if i == 5 else INK), cx, cy + 196)
    paste_c(img, label("EVERY TYPE OF JOB SEEKER", 38, WHITE, INK), W / 2, 1580)
    return img


def youtube():
    W, H = 1280, 720
    img = grid_bg(W, H, floor=560)
    hero = character("shocked", 1150)
    img.alpha_composite(hero.crop((0, 0, hero.width, 760)), (int(250 - hero.width / 2), -20))
    paste_c(img, title_block(["WHICH ONE", "ARE YOU?"], 86, pad=30), 880, 165)
    for i in range(6):
        c = scaled(card_image(i + 1, face=FACES[i], outline=RED if i == 5 else None), 0.62)
        paste_c(img, c, 690 + (i % 3) * 190, 410 + (i // 3) * 210)
    return img


def main():
    out = EP / "export"
    out.mkdir(parents=True, exist_ok=True)
    vertical().convert("RGB").save(out / "cover_vertical_v1.png")
    youtube().convert("RGB").save(out / "thumb_youtube_v1.png")
    print("wrote", out / "cover_vertical_v1.png", "and", out / "thumb_youtube_v1.png")


if __name__ == "__main__":
    main()
