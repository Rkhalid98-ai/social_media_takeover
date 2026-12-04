"""Shared renderer pieces: the set, colors, fonts, easing, word-timed captions, every on-screen
device in brand/style.md (drawn with Pillow), placement helpers and the ffmpeg encoder.

Scenes (ep01_hook_animatic.py, ep01_full.py) import from here. Devices are cached with
lru_cache, so pass hashable arguments (tuples, not lists) and quantize animated values.
"""
import json
import math
import re
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 30

# Palette (brand/style.md). Text on white labels uses the darker green and gold.
INK, WHITE = (27, 35, 51), (255, 255, 255)
GREEN, RED, GOLD, BLUE, NAVY = (31, 181, 107), (229, 72, 77), (242, 179, 61), (59, 130, 246), (38, 51, 92)
GREEN_TEXT, GOLD_TEXT = (17, 140, 79), (176, 112, 0)
BROWN, GRAY, LIGHT, PAPER, MUTED = (140, 96, 64), (154, 163, 174), (205, 212, 222), (238, 242, 246), (96, 106, 122)
CREAM, NOTE = (251, 246, 230), (255, 240, 170)
COLORS = {"*": RED, "+": GREEN_TEXT, "^": GOLD_TEXT, "~": MUTED}

FONT_PATH = str(ROOT / "brand/fonts/ArchivoBlack-Regular.ttf")
CHAR_DIR = ROOT / "brand/characters/hiro"
CUTOUTS = CHAR_DIR / "cutouts"
SET_PATH = ROOT / "brand/assets/grid-studio-1920x1080.png"

# Layout (render/README.md)
CHAR_H, FEET_Y, FLOOR_Y, CAPTION_Y = 700, 905, 742, 985


# ---------- basics ----------

@lru_cache(None)
def font(size):
    return ImageFont.truetype(FONT_PATH, size)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, t0, d):
    """0 → 1 as t goes from t0 to t0 + d."""
    return clamp((t - t0) / d) if d > 0 else float(t >= t0)


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 3


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_back(x):
    """Overshoots a little past 1, then settles: for pops."""
    x = clamp(x)
    c1 = 1.70158
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def lerp(a, b, k):
    return a + (b - a) * k


def plain(chunk):
    return re.sub(r"[*+^~]", "", chunk)


def parse_markup(text):
    """'A *red* word' → [('A ', INK), ('red', RED), (' word', INK)]. Markers: *red* +green+ ^gold^ ~muted~."""
    tokens = re.findall(r"([*+^~])(.+?)\1|([^*+^~]+)", text)
    return tuple((t[1], COLORS[t[0]]) if t[0] else (t[2], INK) for t in tokens)


# ---------- word timestamps ----------

def norm(w):
    return re.sub(r"[^a-z0-9'\-]", "", w.lower().replace("’", "'")).strip("-'")


class Words:
    """A clip's word timestamps (<clip>.words.json). t('phrase') is when the phrase starts."""

    def __init__(self, path):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        self.words = d["words"]
        self.norm = [norm(w["text"]) for w in self.words]

    def find(self, phrase, after=0.0):
        p = [norm(x) for x in phrase.split()]
        for i in range(len(self.norm) - len(p) + 1):
            if self.norm[i:i + len(p)] == p and self.words[i]["start"] >= after - 1e-6:
                return i, i + len(p) - 1
        raise KeyError(f"phrase not found: {phrase!r} after {after}")

    def t(self, phrase, after=0.0):
        return self.words[self.find(phrase, after)[0]]["start"]

    def end(self, phrase, after=0.0):
        return self.words[self.find(phrase, after)[1]]["end"]

    @property
    def last_end(self):
        return self.words[-1]["end"]


def build_captions(words, highlights=(), subs=(), max_words=4, max_chars=22, clear_gap=0.7):
    """Caption chunks (2-5 words) timed by real word timestamps.

    highlights: (phrase, marker) pairs; matching words take the marker's color.
    subs: (phrase, replacements) pairs; e.g. ("twelve thousand", ("12,000", "")) shows digits.
    A chunk ends at punctuation, at max_words, or before max_chars. A chunk shows from its
    first word until the next chunk starts, or clears during a pause longer than clear_gap."""
    ws = words.words
    toks = [{"text": w["text"].upper(), "start": w["start"], "end": w["end"], "color": INK} for w in ws]
    nrm = words.norm

    def matches(phrase):
        p = [norm(x) for x in phrase.split()]
        return [i for i in range(len(nrm) - len(p) + 1) if nrm[i:i + len(p)] == p], len(p)

    for phrase, reps in subs:
        idx, n = matches(phrase)
        for i in idx:
            for k in range(n):
                orig = toks[i + k]["text"]
                lead = re.match(r'^["“]*', orig).group(0)
                trail = re.search(r'[.,?!:;"”]*$', orig).group(0)
                toks[i + k]["text"] = (lead + reps[k] + trail) if reps[k] else ""
                if not reps[k] and trail and k > 0:  # keep punctuation on the previous token
                    toks[i + k - 1]["text"] += trail
    for phrase, marker in highlights:
        idx, n = matches(phrase)
        for i in idx:
            for k in range(n):
                toks[i + k]["color"] = COLORS[marker]

    chunks, cur = [], []

    def flush():
        if cur:
            chunks.append(list(cur))
            cur.clear()

    for tok in toks:
        if not tok["text"]:
            continue
        length = len(" ".join(x["text"] for x in cur + [tok]))
        if cur and length > max_chars:
            flush()
        cur.append(tok)
        if re.search(r'[.?!:;,]["”]?$', tok["text"]) or len(cur) >= max_words:
            flush()
    flush()
    # don't strand a single short word: merge it into its neighbour when they fit
    merged = []
    for ch in chunks:
        if merged and len(ch) == 1 and not re.search(r'[.?!:;]["”]?$', merged[-1][-1]["text"]) \
                and len(" ".join(x["text"] for x in merged[-1] + ch)) <= max_chars + 6:
            merged[-1] += ch
        else:
            merged.append(ch)
    out = []
    for i, ch in enumerate(merged):
        start = max(0.0, ch[0]["start"] - 0.04)
        nxt = merged[i + 1][0]["start"] - 0.04 if i + 1 < len(merged) else ch[-1]["end"] + 0.5
        end = nxt if nxt - ch[-1]["end"] <= clear_gap else ch[-1]["end"] + 0.35
        parts = []
        for tok in ch:
            txt = tok["text"]
            if parts and parts[-1][1] == tok["color"]:
                parts[-1] = (parts[-1][0] + " " + txt, tok["color"])
            else:
                parts.append(((" " if parts else "") + txt, tok["color"]))
        out.append({"parts": tuple(parts), "start": start, "end": end})
    return out


# ---------- placement ----------

def scaled(img, s, fast=False):
    if abs(s - 1) < 0.005:
        return img
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))),
                      Image.BILINEAR if fast else Image.LANCZOS)


def faded(img, alpha):
    if alpha >= 0.999:
        return img
    im = img.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    return im


def put(canvas, img, cx, cy, s=1.0, alpha=1.0, rot=0.0):
    """Paste img centered at (cx, cy), scaled by s, faded by alpha, rotated by rot degrees."""
    if alpha <= 0.003 or s <= 0.01:
        return
    im = scaled(img, s, fast=abs(s - 1) > 0.005)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    im = faded(im, alpha)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def put_feet(canvas, img, cx, feet_y=FEET_Y, alpha=1.0, sx=1.0):
    """Paste a character by the middle of its feet. sx < 1 squashes horizontally (a card-flip turn)."""
    if alpha <= 0.003:
        return
    im = img
    if abs(sx - 1) > 0.01:
        im = img.resize((max(1, int(img.width * abs(sx))), img.height), Image.BILINEAR)
    im = faded(im, alpha)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(feet_y - im.height)))


def put_tl(canvas, img, x, y, alpha=1.0):
    if alpha > 0.003:
        canvas.alpha_composite(faded(img, alpha), (int(x), int(y)))


@lru_cache(None)
def background():
    return Image.open(SET_PATH).convert("RGBA")


@lru_cache(None)
def character(name, height=CHAR_H):
    """A Hiro cutout (brand/characters/hiro/cutouts/hiro_<name>_v1_cutout.png) scaled to height."""
    c = Image.open(CUTOUTS / f"hiro_{name}_v1_cutout.png").convert("RGBA")
    return c.resize((round(c.width * height / c.height), height), Image.LANCZOS)


@lru_cache(None)
def asset(rel, height=None, width=None):
    c = Image.open(ROOT / rel).convert("RGBA")
    if height:
        c = c.resize((round(c.width * height / c.height), height), Image.LANCZOS)
    elif width:
        c = c.resize((width, round(c.height * width / c.width)), Image.LANCZOS)
    return c


@lru_cache(None)
def tinted(rel, height, color, alpha=255):
    """A silhouette asset recolored to a flat color."""
    a = asset(rel, height=height).getchannel("A").point(lambda v: v * alpha // 255)
    im = Image.new("RGBA", a.size, color + (0,))
    im.putalpha(a)
    return im


@lru_cache(None)
def badge(level):
    """Level badge on its lanyard, cut from brand/assets/level-badges_v1.png (0 gray, 1 blue, 2 purple, 3 gold)."""
    src = Image.open(ROOT / "brand/assets/level-badges_v1.png").convert("RGB")
    x0 = [28, 440, 856, 1270][level]
    crop = src.crop((x0, 0, x0 + 380, 880))
    rgba = crop.convert("RGBA")
    # white background → transparent (only the white connected to the sides, so the clear holder stays)
    work = crop.copy()
    for y in range(0, crop.height, 20):
        for x in (0, crop.width - 1):
            if min(work.getpixel((x, y))) > 225:
                ImageDraw.floodfill(work, (x, y), (255, 0, 255), thresh=30)
    for x in range(0, crop.width, 20):
        if min(work.getpixel((x, crop.height - 1))) > 225:
            ImageDraw.floodfill(work, (x, crop.height - 1), (255, 0, 255), thresh=30)
    px = work.load()
    a = Image.new("L", crop.size, 255)
    ap = a.load()
    for y in range(crop.height):
        for x in range(crop.width):
            if px[x, y] == (255, 0, 255):
                ap[x, y] = 0
    a = a.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    rgba.putalpha(a)
    return rgba.crop(a.getbbox())


# ---------- drawing primitives ----------

def rounded(size, radius=24, fill=WHITE, outline=INK, width=6):
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((width // 2, width // 2, w - 1 - width // 2, h - 1 - width // 2),
                                          radius=radius, fill=fill, outline=outline, width=width)
    return img


@lru_cache(None)
def text_img(text, size, color=INK):
    f = font(size)
    l, t, r, b = f.getbbox(text)
    img = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((2 - l, 2 - t), text, font=f, fill=color)
    return img


def draw_parts(d, x, y, parts, size):
    f = font(size)
    for text, color in parts:
        d.text((x, y), text, font=f, fill=color)
        x += f.getlength(text)
    return x


def parts_width(parts, size):
    return sum(font(size).getlength(t) for t, _ in parts)


def check_mark(d, cx, cy, s, color=WHITE, width=None):
    width = width or max(3, int(s * 0.22))
    d.line([(cx - s * 0.45, cy), (cx - s * 0.12, cy + s * 0.32), (cx + s * 0.48, cy - s * 0.38)], fill=color,
           width=width, joint="curve")


def x_mark(d, cx, cy, s, color=RED, width=None):
    width = width or max(3, int(s * 0.22))
    d.line([(cx - s * 0.4, cy - s * 0.4), (cx + s * 0.4, cy + s * 0.4)], fill=color, width=width)
    d.line([(cx - s * 0.4, cy + s * 0.4), (cx + s * 0.4, cy - s * 0.4)], fill=color, width=width)


# ---------- devices from the hook ----------

@lru_cache(None)
def caption_image(parts):
    """Sticky-note caption: white rounded label, ink outline, Archivo Black. parts = ((text, color), ...)."""
    size = 56
    tw = parts_width(parts, size)
    if tw > 1500:
        size = int(56 * 1500 / tw)
        tw = parts_width(parts, size)
    pad_x, pad_y = 34, 20
    w, h = int(tw) + 2 * pad_x, 56 + 2 * pad_y + 10
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 6, w + 6, h + 6), radius=24, fill=WHITE, outline=INK, width=6)
    draw_parts(d, 6 + pad_x, 6 + pad_y - 6 + (56 - size) // 2, parts, size)
    return img


@lru_cache(None)
def stamp_image(text, color=RED, size=72, angle=-9):
    f = font(size)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 70, size + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 6, tw + 64, size + 54), radius=14, fill=(255, 255, 255, 215), outline=color, width=10)
    d.text((35, 22), text, font=f, fill=color)
    return img.rotate(angle, resample=Image.BICUBIC, expand=True)


@lru_cache(None)
def resume_image(kind):
    """Placeholder resume: 'empty', 'wrong' (a coffee cup from the old job) or 'full'."""
    img = Image.new("RGBA", (330, 430), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((5, 5, 325, 425), radius=18, fill=WHITE, outline=INK, width=6)
    d.rounded_rectangle((35, 40, 210, 62), radius=8, fill=INK)
    lines = [(35, 95, 290), (35, 125, 230)] if kind == "empty" else \
        [(35, 95, 290), (35, 125, 250), (35, 175, 290), (35, 205, 270), (35, 255, 290), (35, 285, 240), (35, 335, 280)]
    for x, y, x2 in lines:
        d.rounded_rectangle((x, y, x2, y + 12), radius=6, fill=LIGHT)
    if kind == "wrong":
        d.rounded_rectangle((235, 30, 285, 80), radius=8, fill=BROWN)
        d.arc((272, 40, 300, 68), start=270, end=90, fill=BROWN, width=7)
    return img


@lru_cache(None)
def card_image(n, outline=None, show_q=True, ghost=None, face=None, dim=False, tick=False):
    """Character-select card. face: a cutout name to show head-and-shoulders;
    ghost: (cutout name, height, alpha) for a faded silhouette."""
    img = Image.new("RGBA", (260, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 4, 256, 316), radius=22, fill=INK, outline=outline or INK, width=10 if outline else 4)
    if face:
        inner = Image.new("RGBA", (226, 286), (0, 0, 0, 0))
        ImageDraw.Draw(inner).rounded_rectangle((0, 0, 225, 285), radius=14, fill=PAPER)
        c = character(face, 560)
        crop = c.crop((max(0, c.width // 2 - 160), 0, min(c.width, c.width // 2 + 160), 300))
        crop = crop.resize((int(crop.width * 0.95), int(crop.height * 0.95)), Image.LANCZOS)
        layer = Image.new("RGBA", inner.size, (0, 0, 0, 0))
        layer.alpha_composite(crop, ((226 - crop.width) // 2, 14))
        mask = inner.getchannel("A")
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
        inner.alpha_composite(layer)
        img.alpha_composite(inner, (17, 17))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((12, 12, 68, 64), radius=12, fill=INK)
    if ghost is not None:
        g = ghost_image(*ghost)
        img.alpha_composite(g, ((260 - g.width) // 2, 316 - g.height - 10))
    d.text((22, 16), str(n), font=font(34), fill=GOLD)
    if show_q and not face:
        d.text((130, 165), "?", font=font(150), fill=WHITE, anchor="mm")
    if tick:
        d.ellipse((196, 8, 252, 64), fill=GREEN, outline=INK, width=4)
        check_mark(d, 224, 36, 34, WHITE)
    if dim:
        img.alpha_composite(rounded((260, 320), 22, fill=(238, 242, 246, 150), outline=(0, 0, 0, 0), width=0))
    return img


@lru_cache(None)
def ghost_image(name, height, alpha):
    return silhouette(Image.open(CUTOUTS / f"hiro_{name}_v1_cutout.png").convert("RGBA"), height, alpha)


def silhouette(cutout, height, alpha):
    c = cutout.resize((round(cutout.width * height / cutout.height), height), Image.LANCZOS)
    a = c.getchannel("A").point(lambda v: int(v * alpha))
    sil = Image.new("RGBA", c.size, (238, 242, 246, 0))
    sil.putalpha(a)
    return sil


@lru_cache(None)
def banner_image(text, size=40, fg=GOLD, bg=INK):
    f = font(size)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 80, size + 38), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw + 79, size + 37), radius=16, fill=bg)
    d.text((40, 14), text, font=f, fill=fg)
    return img


@lru_cache(None)
def cursor_image():
    img = Image.new("RGBA", (70, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(8, 6), (8, 76), (26, 60), (40, 90), (54, 83), (40, 55), (64, 55)]
    d.polygon(pts, fill=WHITE, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=5, joint="curve")
    return img


# ---------- quest devices ----------

@lru_cache(None)
def title_card(label, title):
    """Quest title card: small gold label above a big white title on an ink game-UI panel."""
    ft, fl = font(76), font(34)
    tw = int(max(ft.getlength(title), fl.getlength(label) + 40))
    w, h = tw + 130, 190
    img = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 12, w + 10, h + 12), radius=22, fill=(0, 0, 0, 60))
    d.rounded_rectangle((0, 0, w, h), radius=22, fill=INK, outline=GOLD, width=6)
    d.rounded_rectangle((22, 22, 34, h - 22), radius=6, fill=GOLD)
    d.text((62, 24), label, font=fl, fill=GOLD)
    d.text((60, 74), title, font=ft, fill=WHITE)
    return img


@lru_cache(None)
def tracker_image(current, done, n=6):
    """Quest tracker strip: numbered slots, the current one gold, finished ones green with a tick."""
    s, gap = 56, 12
    w = 150 + n * (s + gap) + 10
    img = Image.new("RGBA", (w, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, 83), radius=18, fill=(255, 255, 255, 235), outline=INK, width=4)
    d.text((22, 26), "TYPES", font=font(30), fill=INK)
    for i in range(1, n + 1):
        x = 140 + (i - 1) * (s + gap)
        box = (x, 14, x + s, 14 + s)
        if i in done:
            d.rounded_rectangle(box, radius=12, fill=GREEN, outline=INK, width=3)
            check_mark(d, x + s / 2, 14 + s / 2, s * 0.62, WHITE)
        elif i == current:
            d.rounded_rectangle(box, radius=12, fill=WHITE, outline=GOLD, width=6)
            d.text((x + s / 2, 14 + s / 2), str(i), font=font(30), fill=INK, anchor="mm")
        else:
            d.rounded_rectangle(box, radius=12, fill=PAPER, outline=LIGHT, width=3)
            d.text((x + s / 2, 14 + s / 2), str(i), font=font(28), fill=GRAY, anchor="mm")
    return img


@lru_cache(None)
def quest_banner(text, checked=False):
    """'QUEST' tag + the week's quest on an ink banner, with a checkbox that ticks when it's done."""
    f = font(50)
    tag_w = int(font(36).getlength("QUEST")) + 44
    tw = int(f.getlength(text))
    w, h = 40 + tag_w + 30 + tw + 40 + 84, 124
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 10, w + 8, h + 10), radius=26, fill=(0, 0, 0, 60))
    d.rounded_rectangle((0, 0, w, h), radius=26, fill=INK, outline=GOLD, width=6)
    d.rounded_rectangle((28, 30, 28 + tag_w, h - 30), radius=14, fill=GOLD)
    d.text((28 + tag_w / 2, h / 2), "QUEST", font=font(36), fill=INK, anchor="mm")
    d.text((28 + tag_w + 30, h / 2), text, font=f, fill=WHITE, anchor="lm")
    bx = w - 40 - 60
    d.rounded_rectangle((bx, 32, bx + 60, 92), radius=12, fill=GREEN if checked else WHITE, outline=WHITE, width=5)
    if checked:
        check_mark(d, bx + 30, 62, 40, WHITE)
    return img


@lru_cache(None)
def source_tag(text):
    f = font(24)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 40, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw + 39, 51), radius=14, fill=(255, 255, 255, 235), outline=LIGHT, width=3)
    d.text((20, 26), text, font=f, fill=MUTED, anchor="lm")
    return img


@lru_cache(None)
def tag_pill(text, color=GREEN, size=30, fg=WHITE):
    f = font(size)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 44, size + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw + 43, size + 29), radius=(size + 30) // 2, fill=color, outline=INK, width=4)
    d.text(((tw + 44) / 2, (size + 30) / 2), text, font=f, fill=fg, anchor="mm")
    return img


@lru_cache(None)
def text_card(lines, size=40, header=None, header_color=INK, fill=WHITE, min_w=0, line_gap=16, pad=36,
              outline=INK, align="left"):
    """A white card with an optional header strip and lines in caption markup (*red* +green+ ^gold^ ~muted~)."""
    parsed = [parse_markup(l) for l in lines]
    lw = max([parts_width(p, size) for p in parsed] + [0])
    hh = 64 if header else 0
    w = int(max(lw + 2 * pad, min_w, (font(30).getlength(header) + 60) if header else 0))
    h = hh + pad * 2 + len(lines) * size + (len(lines) - 1) * line_gap + 8
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 10, w + 8, h + 10), radius=24, fill=(0, 0, 0, 45))
    d.rounded_rectangle((0, 0, w, h), radius=24, fill=fill, outline=outline, width=6)
    if header:
        d.rounded_rectangle((0, 0, w, hh + 20), radius=24, fill=header_color, outline=outline, width=6)
        d.rectangle((3, hh, w - 3, hh + 20), fill=fill)
        d.line((3, hh, w - 3, hh), fill=outline, width=6)
        d.text((30, hh / 2 + 2), header, font=font(30), fill=WHITE, anchor="lm")
    y = hh + pad
    for p in parsed:
        x = pad if align == "left" else (w - parts_width(p, size)) / 2
        draw_parts(d, x, y - 4, p, size)
        y += size + line_gap
    return img


@lru_cache(None)
def speech_bubble(text, size=52, tail="left", color=WHITE, fg=INK):
    f = font(size)
    tw = int(f.getlength(text))
    w, h = tw + 80, size + 60
    img = Image.new("RGBA", (w + 20, h + 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tx = 70 if tail == "left" else w - 70
    d.polygon([(tx - 26, h - 4), (tx + 26, h - 4), (tx - 34 if tail == "left" else tx + 34, h + 40)], fill=color,
              outline=INK)
    d.line([(tx - 26, h - 6), (tx - 34 if tail == "left" else tx + 34, h + 40), (tx + 26, h - 6)], fill=INK, width=6)
    d.rounded_rectangle((0, 0, w, h), radius=(h // 2), fill=color, outline=INK, width=6)
    d.rectangle((tx - 22, h - 9, tx + 22, h - 1), fill=color)
    d.text((w / 2, h / 2), text, font=f, fill=fg, anchor="mm")
    return img


@lru_cache(None)
def chat_bubble(i):
    """A sent message: white bubble, gray lines, a small green tick."""
    w, h = 300, 120
    img = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(w - 60, h - 6), (w - 20, h - 6), (w + 14, h + 24)], fill=WHITE)
    d.line([(w - 60, h - 6), (w + 14, h + 24), (w - 20, h - 6)], fill=INK, width=5)
    d.rounded_rectangle((0, 0, w, h), radius=30, fill=WHITE, outline=INK, width=5)
    d.rectangle((w - 56, h - 10, w - 24, h - 3), fill=WHITE)
    d.rounded_rectangle((30, 32, 30 + [220, 190, 230][i % 3], 48), radius=8, fill=LIGHT)
    d.rounded_rectangle((30, 66, 30 + [150, 170, 120][i % 3], 82), radius=8, fill=LIGHT)
    d.ellipse((w - 54, 58, w - 22, 90), fill=GREEN)
    check_mark(d, w - 38, 74, 22, WHITE, 4)
    return img


@lru_cache(None)
def counter_image(n, total=None, label=None, color=INK):
    s = f"{n}" if total is None else f"{n}/{total}"
    f = font(96)
    tw = int(f.getlength(s))
    lw = int(font(30).getlength(label)) if label else 0
    w = max(tw, lw) + 80
    h = 150 + (44 if label else 0)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=28, fill=WHITE, outline=INK, width=6)
    d.text((w / 2, 78), s, font=f, fill=color, anchor="mm")
    if label:
        d.text((w / 2, 160), label, font=font(30), fill=MUTED, anchor="mm")
    return img


# ---------- charts and props ----------

@lru_cache(None)
def stopwatch(tenths, total=7):
    """A stopwatch at tenths/10 seconds: red sweep over a white face, the count in the middle."""
    sec = tenths / 10
    img = Image.new("RGBA", (320, 370), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, r = 160, 205, 150
    d.rounded_rectangle((132, 18, 188, 52), radius=8, fill=INK)
    d.rectangle((150, 48, 170, 62), fill=INK)
    d.line([(262, 78), (284, 56)], fill=INK, width=14)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=INK, width=12)
    frac = clamp(sec / total)
    if frac > 0:
        d.pieslice((cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18), -90, -90 + 360 * frac, fill=(250, 214, 216))
    for k in range(total):
        a = math.radians(-90 + 360 * k / total)
        d.line([(cx + (r - 30) * math.cos(a), cy + (r - 30) * math.sin(a)),
                (cx + (r - 14) * math.cos(a), cy + (r - 14) * math.sin(a))], fill=INK, width=6)
    a = math.radians(-90 + 360 * frac)
    d.line([(cx, cy), (cx + (r - 40) * math.cos(a), cy + (r - 40) * math.sin(a))], fill=RED, width=8)
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=RED)
    d.text((cx, cy + 62), f"{int(sec)}s" if sec < total else f"{total}s", font=font(64), fill=INK, anchor="mm",
           stroke_width=6, stroke_fill=WHITE)
    return img


@lru_cache(None)
def heatmap_layers():
    """A resume plus a separate eye-tracking glow over its job titles."""
    w, h = 520, 660
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((5, 5, w - 5, h - 5), radius=20, fill=WHITE, outline=INK, width=6)
    d.rounded_rectangle((40, 40, 300, 72), radius=10, fill=INK)
    d.rounded_rectangle((40, 88, 380, 102), radius=7, fill=LIGHT)
    titles = []
    y = 150
    for k in range(3):
        d.rounded_rectangle((40, y, [330, 290, 350][k], y + 30), radius=9, fill=NAVY)
        titles.append((40, y, [330, 290, 350][k], y + 30))
        for j in range(3):
            d.rounded_rectangle((40, y + 50 + j * 28, [440, 400, 420][j], y + 64 + j * 28), radius=7, fill=LIGHT)
        y += 160
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for (x0, y0, x1, y1) in titles:
        g.ellipse((x0 - 30, y0 - 34, x1 + 50, y1 + 34), fill=(255, 120, 40, 150))
        g.ellipse((x0 + 10, y0 - 12, x1 - 20, y1 + 12), fill=(229, 40, 40, 170))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    return base, glow


@lru_cache(None)
def heatmap_resume(k10):
    base, glow = heatmap_layers()
    im = base.copy()
    if k10:
        im.alpha_composite(faded(glow, k10 / 10))
    return im


@lru_cache(None)
def resume_text(lines, title_bar=True, w=600, size=30, stamp=None):
    """A resume with real text lines (caption markup); used for the before/after rewrites."""
    parsed = [parse_markup(l) for l in lines]
    h = 140 + len(lines) * (size + 26) + 30
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((5, 5, w - 5, h - 5), radius=20, fill=WHITE, outline=INK, width=6)
    if title_bar:
        d.rounded_rectangle((40, 40, 260, 70), radius=10, fill=INK)
        d.rounded_rectangle((40, 86, 400, 100), radius=7, fill=LIGHT)
    y = 130
    for p in parsed:
        d.ellipse((40, y + size / 2 - 6, 52, y + size / 2 + 6), fill=INK)
        draw_parts(d, 66, y - 2, p, size)
        y += size + 26
    return img


@lru_cache(None)
def envelope(size=96):
    w, h = size, int(size * 0.7)
    img = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 4, w, h), radius=8, fill=WHITE, outline=INK, width=5)
    d.line([(6, 8), (w / 2 + 2, h * 0.6), (w - 2, 8)], fill=INK, width=5, joint="curve")
    d.ellipse((w / 2 - 10, h * 0.6 - 8, w / 2 + 14, h * 0.6 + 16), fill=GOLD, outline=INK, width=3)
    return img


@lru_cache(None)
def checklist_card(items, ticks, title="JOB POSTING"):
    """A checklist card (a job posting's requirements). ticks: per item 0 empty, 1 green tick, 2 red cross."""
    w = 620
    h = 110 + len(items) * 76 + 20
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 10, w + 8, h + 10), radius=24, fill=(0, 0, 0, 45))
    d.rounded_rectangle((0, 0, w, h), radius=24, fill=WHITE, outline=INK, width=6)
    d.rounded_rectangle((0, 0, w, 84), radius=24, fill=INK)
    d.rectangle((3, 60, w - 3, 84), fill=INK)
    d.text((32, 42), title, font=font(34), fill=WHITE, anchor="lm")
    y = 112
    for item, tk in zip(items, ticks):
        d.rounded_rectangle((32, y, 80, y + 48), radius=10, fill={0: WHITE, 1: GREEN, 2: RED}[tk], outline=INK, width=4)
        if tk == 1:
            check_mark(d, 56, y + 24, 34, WHITE)
        elif tk == 2:
            x_mark(d, 56, y + 24, 30, WHITE, 6)
        d.text((104, y + 24), item, font=font(32), fill={0: MUTED, 1: INK, 2: RED}[tk], anchor="lm")
        y += 76
    return img


@lru_cache(None)
def apply_button(pressed=False):
    w, h, depth = 360, 120, 0 if pressed else 12
    img = Image.new("RGBA", (w + 10, h + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 16, w + 4, h + 16), radius=30, fill=(12, 110, 62), outline=INK, width=6)
    top = 16 - depth if not pressed else 14
    d.rounded_rectangle((4, top, w + 4, top + h), radius=30, fill=GREEN if not pressed else (24, 150, 88),
                        outline=INK, width=6)
    d.text((w / 2 + 4, top + h / 2), "APPLY", font=font(60), fill=WHITE, anchor="mm")
    return img


@lru_cache(None)
def search_bar(text, w=820, caret=False):
    h = 96
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((3, 3, w - 3, h - 3), radius=h // 2, fill=WHITE, outline=INK, width=6)
    d.ellipse((34, 26, 70, 62), outline=INK, width=7)
    d.line([(64, 58), (80, 74)], fill=INK, width=8)
    x = draw_parts(d, 104, 22, ((text.upper(), INK),), 40)
    if caret:
        d.rectangle((x + 6, 24, x + 11, 72), fill=INK)
    return img


@lru_cache(None)
def result_row(kind=0, w=700):
    """A search result: avatar, name bar, a green tick (a match)."""
    h = 92
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((3, 3, w - 3, h - 3), radius=20, fill=WHITE, outline=INK, width=4)
    d.ellipse((24, 20, 76, 72), fill=[BLUE, (130, 160, 220), NAVY, (90, 140, 230)][kind % 4])
    d.rounded_rectangle((100, 26, 100 + [300, 260, 330, 280][kind % 4], 44), radius=8, fill=INK)
    d.rounded_rectangle((100, 56, 100 + [220, 250, 200, 240][kind % 4], 68), radius=6, fill=LIGHT)
    d.ellipse((w - 76, 22, w - 26, 72), fill=GREEN)
    check_mark(d, w - 51, 47, 32, WHITE)
    return img


@lru_cache(None)
def door_image(label, wide=False, glow=False):
    dw, dh = (300, 440) if wide else (200, 440)
    pad = 60
    img = Image.new("RGBA", (dw + 2 * pad, dh + pad + 90), (0, 0, 0, 0))
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle((pad - 30, 90 - 30, pad + dw + 30, 90 + dh + 20), radius=40,
                                            fill=GREEN + (170,))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(img)
    x0, y0 = pad, 90
    d.rounded_rectangle((x0, y0, x0 + dw, y0 + dh), radius=14, fill=(250, 252, 255) if glow else (176, 184, 196),
                        outline=INK, width=8)
    d.rounded_rectangle((x0 + 26, y0 + 30, x0 + dw - 26, y0 + dh * 0.45), radius=10,
                        outline=INK, width=5, fill=(232, 247, 238) if glow else (160, 168, 182))
    d.rounded_rectangle((x0 + 26, y0 + dh * 0.52, x0 + dw - 26, y0 + dh - 30), radius=10, outline=INK, width=5)
    d.ellipse((x0 + dw - 56, y0 + dh * 0.5 - 14, x0 + dw - 28, y0 + dh * 0.5 + 14), fill=GOLD, outline=INK, width=4)
    pill = tag_pill(label, GREEN if glow else MUTED, 34)
    img.alpha_composite(pill, ((img.width - pill.width) // 2, 10))
    return img


@lru_cache(None)
def line_chart(p100, zone=False, month=None):
    """Callbacks falling over months 1-12, steepest in months 1-8. Shape only: no y-axis numbers."""
    w, h = 940, 560
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((3, 3, w - 3, h - 3), radius=26, fill=WHITE, outline=INK, width=6)
    x0, y0, x1, y1 = 120, 60, w - 50, h - 110
    if zone:
        zx = x0 + (x1 - x0) * 7 / 11
        d.rectangle((x0, y0, zx, y1), fill=(253, 228, 229))
        d.text(((x0 + zx) / 2, y0 + 24), "MOST OF THE DROP", font=font(28), fill=RED, anchor="mm")
    d.line([(x0, y0 - 10), (x0, y1), (x1 + 10, y1)], fill=INK, width=6)
    lbl = text_img("CALLBACKS", 26).rotate(90, expand=True)
    img.alpha_composite(lbl, (66 - lbl.width // 2, int((y0 + y1) / 2 - lbl.height / 2)))
    for m in range(1, 13):
        x = x0 + (x1 - x0) * (m - 1) / 11
        d.line([(x, y1), (x, y1 + 12)], fill=INK, width=4)
        d.text((x, y1 + 36), str(m), font=font(26), fill=INK, anchor="mm")
    d.text(((x0 + x1) / 2, y1 + 78), "MONTHS OUT OF WORK", font=font(28), fill=MUTED, anchor="mm")

    def fy(m):
        return 0.16 + 0.84 * math.exp(-(m - 1) / 2.6)
    upto = 1 + 11 * p100 / 100
    pts = []
    m = 1.0
    while m <= upto + 1e-6:
        pts.append((x0 + (x1 - x0) * (m - 1) / 11, y1 - (y1 - y0 - 40) * fy(m)))
        m += 0.1
    if len(pts) > 1:
        d.line(pts, fill=RED, width=9, joint="curve")
    if pts:
        x, y = pts[-1]
        d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=RED, outline=INK, width=4)
    return img


@lru_cache(None)
def timeline_image(state):
    """A resume timeline. state 0: two jobs and an empty gap; 1: the gap named; 2: plus a new course."""
    w, h = 1140, 230
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((3, 3, w - 3, h - 3), radius=26, fill=WHITE, outline=INK, width=6)
    d.text((34, 40), "EXPERIENCE", font=font(30), fill=INK, anchor="lm")
    y0, y1 = 84, 176
    segs = [(34, 300, "JOB", BLUE), (314, 580, "JOB", BLUE)]
    for x0, x1, lbl, col in segs:
        d.rounded_rectangle((x0, y0, x1, y1), radius=16, fill=col, outline=INK, width=4)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), lbl, font=font(32), fill=WHITE, anchor="mm")
    gx0, gx1 = 594, 900
    if state == 0:
        for x in range(gx0, gx1, 28):
            d.line([(x, y0), (min(x + 14, gx1), y0)], fill=RED, width=5)
            d.line([(x, y1), (min(x + 14, gx1), y1)], fill=RED, width=5)
        d.line([(gx0, y0), (gx0, y1)], fill=RED, width=5)
        d.line([(gx1, y0), (gx1, y1)], fill=RED, width=5)
        d.text(((gx0 + gx1) / 2, (y0 + y1) / 2), "?", font=font(60), fill=RED, anchor="mm")
    else:
        d.rounded_rectangle((gx0, y0, gx1, y1), radius=16, fill=NOTE, outline=INK, width=4)
        d.text(((gx0 + gx1) / 2, (y0 + y1) / 2 - 16), "CAREER BREAK", font=font(30), fill=INK, anchor="mm")
        d.text(((gx0 + gx1) / 2, (y0 + y1) / 2 + 20), "FAMILY CARE", font=font(24), fill=MUTED, anchor="mm")
    if state >= 2:
        d.rounded_rectangle((914, y0, w - 34, y1), radius=16, fill=GREEN, outline=INK, width=4)
        d.text(((914 + w - 34) / 2, (y0 + y1) / 2 - 16), "COURSE", font=font(30), fill=WHITE, anchor="mm")
        d.text(((914 + w - 34) / 2, (y0 + y1) / 2 + 20), "NEW SKILL", font=font(24), fill=WHITE, anchor="mm")
    return img


@lru_cache(None)
def person_icon(color, s=46):
    img = Image.new("RGBA", (s, int(s * 1.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((s * 0.28, 0, s * 0.72, s * 0.44), fill=color)
    d.rounded_rectangle((s * 0.08, s * 0.5, s * 0.92, s * 1.34), radius=int(s * 0.3), fill=color)
    return img


@lru_cache(None)
def crowd(lit, total=50, cols=10):
    s, gx, gy = 46, 64, 76
    rows = math.ceil(total / cols)
    img = Image.new("RGBA", (cols * gx + 40, rows * gy + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=26, fill=WHITE, outline=INK, width=6)
    for i in range(total):
        r, c = divmod(i, cols)
        img.alpha_composite(person_icon(GREEN if i < lit else LIGHT, s), (24 + c * gx, 22 + r * gy))
    return img


@lru_cache(None)
def thought_bubble(kind):
    """A thought cloud with a drawn icon: 'bored' (Zzz), 'money' ($), 'leave' (a door and arrow)."""
    w, h = 230, 190
    img = Image.new("RGBA", (w + 70, h + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    blobs = [(20, 40, 120, 140), (70, 10, 180, 120), (130, 30, 225, 135), (40, 80, 160, 185), (110, 80, 215, 180)]
    for b in blobs:
        d.ellipse((b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6), fill=INK)
    for b in blobs:
        d.ellipse(b, fill=WHITE)
    d.ellipse((24, 186, 58, 220), fill=WHITE, outline=INK, width=5)
    d.ellipse((6, 222, 26, 242), fill=WHITE, outline=INK, width=4)
    cx, cy = 122, 98
    if kind == "bored":
        d.text((cx - 40, cy + 18), "Z", font=font(64), fill=BLUE, anchor="mm")
        d.text((cx + 8, cy - 6), "Z", font=font(48), fill=BLUE, anchor="mm")
        d.text((cx + 44, cy - 28), "Z", font=font(34), fill=BLUE, anchor="mm")
    elif kind == "money":
        d.ellipse((cx - 52, cy - 52, cx + 52, cy + 52), fill=GOLD, outline=INK, width=6)
        d.text((cx, cy + 2), "$", font=font(70), fill=INK, anchor="mm")
    else:
        d.rectangle((cx - 50, cy - 56, cx + 10, cy + 56), fill=(176, 184, 196), outline=INK, width=6)
        d.ellipse((cx - 8, cy - 4, cx + 4, cy + 8), fill=INK)
        d.line([(cx + 16, cy), (cx + 66, cy)], fill=RED, width=12)
        d.polygon([(cx + 60, cy - 22), (cx + 86, cy), (cx + 60, cy + 22)], fill=RED)
    return img


@lru_cache(None)
def certificate(i=0, w=300, h=96):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, w - 2, h - 2), radius=10, fill=CREAM, outline=INK, width=4)
    d.rounded_rectangle((12, 12, w - 12, h - 12), radius=6, outline=GOLD, width=3)
    d.rounded_rectangle((34, 30, 34 + [170, 150, 190, 160][i % 4], 44), radius=6, fill=(200, 180, 140))
    d.rounded_rectangle((34, 56, 34 + [120, 140, 110, 130][i % 4], 66), radius=5, fill=(220, 205, 170))
    d.ellipse((w - 78, 24, w - 30, 72), fill=[RED, BLUE, GREEN, GOLD][i % 4], outline=INK, width=3)
    return img


@lru_cache(None)
def bars_image(p100):
    """Two bars: 'other title' and 'exact title' at about ten times the height."""
    w, h = 760, 600
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((3, 3, w - 3, h - 3), radius=26, fill=WHITE, outline=INK, width=6)
    base = h - 120
    d.line([(60, base), (w - 60, base)], fill=INK, width=6)
    d.text((w / 2, 46), "INTERVIEW RATE", font=font(34), fill=INK, anchor="mm")
    k = p100 / 100
    full = 360
    for i, (lbl, frac, col) in enumerate([("OTHER TITLE", 0.1, GRAY), ("EXACT TITLE", 1.0, GREEN)]):
        cx = 220 + i * 320
        top = base - max(6, full * frac * ease(clamp(k * (1.0 if i else 3.0))))
        d.rounded_rectangle((cx - 80, top, cx + 80, base), radius=12, fill=col, outline=INK, width=5)
        d.text((cx, base + 46), lbl, font=font(30), fill=INK, anchor="mm")
    if k > 0.9:
        d.text((540, base - full - 34), "≈10×", font=font(56), fill=GREEN_TEXT, anchor="mm")
    return img


@lru_cache(None)
def funnel_image(lit, marker=None, label=None):
    """Applied → Screened → Interview → Offer as narrowing blocks; lit = how many are lit; marker = stuck stage."""
    stages = ["APPLIED", "SCREENED", "INTERVIEW", "OFFER"]
    bw, gap = 330, 46
    w, h = len(stages) * bw + (len(stages) - 1) * gap + 80, 520
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = 300
    for i, s in enumerate(stages):
        x0 = 40 + i * (bw + gap)
        hh = [230, 180, 130, 84][i]
        on = i < lit
        col = [BLUE, (88, 150, 248), (120, 170, 250), GREEN][i] if on else LIGHT
        d.rounded_rectangle((x0, cy - hh / 2, x0 + bw, cy + hh / 2), radius=18, fill=col, outline=INK, width=6)
        d.text((x0 + bw / 2, cy), s, font=font(36 if i else 38), fill=WHITE if on else MUTED, anchor="mm")
        if i < len(stages) - 1:
            ax = x0 + bw + 6
            d.polygon([(ax, cy - 18), (ax + gap - 12, cy), (ax, cy + 18)], fill=INK)
    if marker is not None:
        x0 = 40 + marker * (bw + gap) + bw / 2
        top = cy - [230, 180, 130, 84][marker] / 2 - 20
        d.polygon([(x0 - 26, top - 44), (x0 + 26, top - 44), (x0, top)], fill=RED, outline=INK)
        if label:
            f = font(32)
            tw = f.getlength(label)
            lx = clamp(x0 - tw / 2 - 26, 10, w - tw - 62)
            d.rounded_rectangle((lx, top - 120, lx + tw + 52, top - 56), radius=20, fill=RED, outline=INK, width=5)
            d.text((lx + 26 + tw / 2, top - 88), label, font=f, fill=WHITE, anchor="mm")
    return img


DAYS = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
DAY_PLAN = (("TYPE", "QUEST"), ("APPLY", "+ 2 MSGS"), ("APPLY", "+ 2 MSGS"), ("APPLY", "+ 2 MSGS"),
            ("CHECK", "NUMBERS"), ("REST",), ("REST",))
DAY_COLORS = (GOLD, BLUE, BLUE, BLUE, GREEN, LIGHT, LIGHT)


@lru_cache(None)
def calendar_image(filled):
    """Quest calendar Mon-Sun; filled = how many days are filled in."""
    cw, gap = 214, 18
    w, h = 7 * cw + 6 * gap + 60, 420
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, day in enumerate(DAYS):
        x0 = 30 + i * (cw + gap)
        d.rounded_rectangle((x0, 20, x0 + cw, h - 20), radius=20, fill=WHITE, outline=INK, width=6)
        d.rounded_rectangle((x0, 20, x0 + cw, 96), radius=20, fill=INK)
        d.rectangle((x0 + 3, 70, x0 + cw - 3, 96), fill=INK)
        d.text((x0 + cw / 2, 58), day, font=font(38), fill=GOLD if i < 5 else GRAY, anchor="mm")
        if i < filled:
            col = DAY_COLORS[i]
            d.rounded_rectangle((x0 + 16, 116, x0 + cw - 16, h - 40), radius=16, fill=col, outline=INK, width=4)
            lines = DAY_PLAN[i]
            fg = INK if col in (GOLD, LIGHT) else WHITE
            y = (116 + h - 40) / 2 - (len(lines) - 1) * 26
            for ln in lines:
                d.text((x0 + cw / 2, y), ln, font=font(34 if len(ln) < 7 else 28), fill=fg, anchor="mm")
                y += 52
    return img


@lru_cache(None)
def burst(r=260, rays=16):
    img = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for k in range(rays):
        a0 = 2 * math.pi * k / rays
        a1 = a0 + math.pi / rays * 0.7
        d.polygon([(r, r), (r + r * math.cos(a0), r + r * math.sin(a0)), (r + r * math.cos(a1), r + r * math.sin(a1))],
                  fill=GOLD + (210,))
    d.ellipse((r * 0.45, r * 0.45, r * 1.55, r * 1.55), fill=(255, 236, 170, 230))
    return img.filter(ImageFilter.GaussianBlur(2))


@lru_cache(None)
def badge_card(level):
    """The level badge with its label added in the editor's font (the art itself has no text)."""
    b = badge(level).copy()
    d = ImageDraw.Draw(b)
    lv, name = [("LV 1", "VISITOR"), ("LV 2", "CANDIDATE"), ("LV 3", "FINALIST"), ("LV 4", "HIRED")][level]
    cx = b.width / 2
    d.text((cx, b.height * 0.66), lv, font=font(70), fill=WHITE, anchor="mm", stroke_width=3, stroke_fill=INK)
    d.text((cx, b.height * 0.8), name, font=font(40 if len(name) > 7 else 46), fill=WHITE, anchor="mm",
           stroke_width=3, stroke_fill=INK)
    return b


@lru_cache(None)
def boss_bar(fill100, title="NEXT: THE 7-SECOND SCAN"):
    w, h = 1100, 150
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((0, 22), title, font=font(42), fill=INK, anchor="lm")
    d.rounded_rectangle((0, 62, w - 1, 132), radius=18, fill=INK)
    d.rounded_rectangle((110, 76, w - 16, 118), radius=12, fill=(70, 30, 36))
    if fill100 > 0:
        d.rounded_rectangle((110, 76, 110 + (w - 126) * fill100 / 100, 118), radius=12, fill=RED)
    d.text((56, 97), "BOSS", font=font(30), fill=GOLD, anchor="mm")
    return img


@lru_cache(None)
def boss_stopwatch(size=420, eyes=True):
    """The next episode's boss as a teaser: a stopwatch silhouette with glowing red eyes."""
    img = Image.new("RGBA", (size, int(size * 1.15)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size
    cx, cy, r = s / 2, s * 0.65, s * 0.46
    d.rounded_rectangle((cx - s * 0.1, s * 0.02, cx + s * 0.1, s * 0.13), radius=10, fill=INK)
    d.rectangle((cx - s * 0.04, s * 0.12, cx + s * 0.04, s * 0.2), fill=INK)
    d.line([(cx + r * 0.72, cy - r * 0.86), (cx + r * 0.9, cy - r * 1.06)], fill=INK, width=int(s * 0.06))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=INK)
    if eyes:
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(glow)
        for ex in (-1, 1):
            g.polygon([(cx + ex * r * 0.12, cy - r * 0.18), (cx + ex * r * 0.62, cy - r * 0.38),
                       (cx + ex * r * 0.5, cy + r * 0.02), (cx + ex * r * 0.16, cy + r * 0.02)], fill=RED + (255,))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
        img.alpha_composite(glow)
    return img


@lru_cache(None)
def profile_card(show_break):
    lines = ["EXPERIENCE", "EDUCATION"] + (["+CAREER BREAK+"] if show_break else [])
    w, h = 520, 200 + len(lines) * 70
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 10, w + 8, h + 10), radius=24, fill=(0, 0, 0, 45))
    d.rounded_rectangle((0, 0, w, h), radius=24, fill=WHITE, outline=INK, width=6)
    d.rounded_rectangle((0, 0, w, 90), radius=24, fill=BLUE, outline=INK, width=6)
    d.rectangle((3, 70, w - 3, 90), fill=BLUE)
    d.line((3, 90, w - 3, 90), fill=INK, width=6)
    d.ellipse((34, 50, 134, 150), fill=PAPER, outline=INK, width=6)
    img.alpha_composite(person_icon(GRAY, 56), (56, 66))
    d.rounded_rectangle((160, 110, 380, 132), radius=9, fill=INK)
    y = 190
    for ln in lines:
        p = parse_markup(ln)
        if ln.startswith("+"):
            d.rounded_rectangle((26, y - 12, w - 26, y + 50), radius=14, fill=(226, 247, 236), outline=GREEN, width=4)
        draw_parts(d, 46, y, p, 34)
        y += 70
    return img


# ---------- whole-frame helpers ----------

def whip_blur(img, amount):
    """Horizontal motion blur for whip transitions (amount 0-1)."""
    if amount < 0.05:
        return img
    k = int(2 + 22 * amount)
    small = img.resize((max(1, img.width // k), img.height), Image.BILINEAR)
    return small.resize(img.size, Image.BILINEAR)


class Encoder:
    """Pipes RGB frames into ffmpeg (H.264, yuv420p). Audio is muxed later."""

    def __init__(self, out, crf=18, preset="medium"):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", preset,
                                   "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)],
                                  stdin=subprocess.PIPE)

    def write(self, frame):
        self.p.stdin.write(frame.convert("RGB").tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait():
            raise RuntimeError("ffmpeg failed")


@lru_cache(None)
def toggle_image(on, label="AUTO-APPLY"):
    """A game settings toggle: label on an ink panel, a switch that's gray (off) or green (on)."""
    f = font(56)
    tw = int(f.getlength(label))
    w, h = tw + 330, 170
    img = Image.new("RGBA", (w + 14, h + 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 12, w + 10, h + 12), radius=36, fill=(0, 0, 0, 70))
    d.rounded_rectangle((0, 0, w, h), radius=36, fill=INK, outline=GREEN if on else GOLD, width=8)
    d.text((50, h / 2), label, font=f, fill=WHITE, anchor="lm")
    tx0, ty0, tx1, ty1 = w - 230, h / 2 - 44, w - 40, h / 2 + 44
    d.rounded_rectangle((tx0, ty0, tx1, ty1), radius=44, fill=GREEN if on else GRAY, outline=WHITE, width=5)
    kx = tx1 - 44 if on else tx0 + 44
    d.ellipse((kx - 34, h / 2 - 34, kx + 34, h / 2 + 34), fill=WHITE, outline=INK, width=4)
    d.text(((tx0 + kx - 34) / 2 if on else (kx + 34 + tx1) / 2, h / 2), "ON" if on else "OFF", font=font(30),
           fill=WHITE if on else INK, anchor="mm")
    return img


@lru_cache(None)
def step_pill(text, done):
    f = font(36)
    tw = int(f.getlength(text))
    w, h = tw + 120, 86
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, w - 2, h - 2), radius=24, fill=WHITE, outline=GREEN if done else INK, width=6)
    d.ellipse((22, 22, 64, 64), fill=GREEN if done else PAPER, outline=INK, width=4)
    if done:
        check_mark(d, 43, 43, 28, WHITE)
    d.text((84, h / 2), text, font=f, fill=INK, anchor="lm")
    return img
