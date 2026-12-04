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

def deaccent(w):
    """'résumé' → 'resume' (the narration spells it with accents so the voice says the noun)."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", w) if not unicodedata.combining(c))


def norm(w):
    return re.sub(r"[^a-z0-9'\-]", "", deaccent(w).lower().replace("’", "'")).strip("-'")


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
    toks = [{"text": deaccent(w["text"]).upper(), "start": w["start"], "end": w["end"], "color": INK} for w in ws]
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
def calendar_image(filled, plan=None, colors=None):
    """Quest calendar Mon-Sun; filled = how many days are filled in. plan/colors default to Episode 1's week."""
    plan, colors = plan or DAY_PLAN, colors or DAY_COLORS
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
            col = colors[i]
            d.rounded_rectangle((x0 + 16, 116, x0 + cw - 16, h - 40), radius=16, fill=col, outline=INK, width=4)
            lines = plan[i]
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

    def __init__(self, out, crf=18, preset="medium", tune=None):
        """tune="animation" (x264's setting for flat cartoon art) with crf 16 / preset slow is the HQ setting
        (from Episode 3); the defaults keep Episodes 1-2 reproducible."""
        extra = ["-tune", tune] if tune else []
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", preset,
                                   *extra, "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)],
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


# ---------- Episode 2: arena mode (the studio at night) ----------

ARENA_WALL, ARENA_FLOOR, ARENA_LINE = (19, 25, 42), (12, 16, 28), (59, 130, 246)
PURPLE = (139, 92, 246)
BOSS_DIR = ROOT / "brand/characters/the-scan"


def _radial(w, h, cx, cy, r):
    import numpy as np
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return np.clip(1 - d, 0, 1) ** 1.6


@lru_cache(None)
def arena_background(red10=6, gx=1380, gy=430):
    """The grid studio at night: ink-navy wall, glowing blue grid, a perspective grid on the floor,
    red light from the boss at (gx, gy) at strength red10/10, and a vignette."""
    import numpy as np
    img = Image.new("RGB", (W, H), ARENA_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle((0, FLOOR_Y, W, H), fill=ARENA_FLOOR)
    lines = Image.new("RGB", (W, H), (0, 0, 0))
    ld = ImageDraw.Draw(lines)
    for x in range(0, W + 1, 48):
        ld.line((x, 0, x, FLOOR_Y), fill=(28, 62, 118), width=1)
    for y in range(0, FLOOR_Y, 48):
        ld.line((0, y, W, y), fill=(28, 62, 118), width=1)
    # floor: lines converging on a vanishing point above the horizon, and receding cross lines
    vx, vy = W / 2, FLOOR_Y - 260
    for k in range(-24, 25):
        x1 = W / 2 + k * 160
        x0 = vx + (x1 - vx) * (FLOOR_Y - vy) / (H + 400 - vy)
        ld.line((x0, FLOOR_Y, x1, H + 400), fill=(34, 74, 140), width=2)
    for i in range(1, 9):
        y = FLOOR_Y + (H - FLOOR_Y) * (i / 8) ** 1.8
        ld.line((0, y, W, y), fill=(34, 74, 140), width=2)
    ld.line((0, FLOOR_Y, W, FLOOR_Y), fill=ARENA_LINE, width=4)
    glow = lines.filter(ImageFilter.GaussianBlur(6))
    a = np.asarray(img).astype(np.float32)
    a += np.asarray(lines).astype(np.float32) * 0.9 + np.asarray(glow).astype(np.float32) * 1.6
    # boss light (red) and a cool fill from the left
    red = _radial(W, H, gx, gy, 1100)[..., None] * np.array([150, 20, 30], np.float32) * (red10 / 10)
    blue = _radial(W, H, 300, 500, 1000)[..., None] * np.array([10, 30, 70], np.float32)
    a += red + blue
    vig = 1 - 0.55 * (1 - _radial(W, H, W / 2, H / 2, 1250)) ** 1.2
    a *= vig[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


@lru_cache(None)
def studio_arena(k20, red10=6):
    """Cross-fade between the grid studio (0) and the arena (20)."""
    if k20 <= 0:
        return background()
    if k20 >= 20:
        return arena_background(red10)
    return Image.blend(background(), arena_background(red10), k20 / 20)


def outer_glow(img, color, radius=24, strength=1.0):
    """img with a soft colored glow around its alpha."""
    pad = radius * 2
    big = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = Image.new("L", big.size, 0)
    a.paste(img.getchannel("A"), (pad, pad))
    a = a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(radius))
    a = a.point(lambda v: min(255, int(v * 1.6 * strength)))
    g = Image.new("RGBA", big.size, color + (0,))
    g.putalpha(a)
    g.alpha_composite(img, (pad, pad))
    return g


@lru_cache(None)
def boss(height=520, glow10=10, hurt=False):
    """The Scan (brand/characters/the-scan), with its red glow. hurt: a white-hot tint for the hit frame."""
    c = Image.open(BOSS_DIR / "the-scan_v1_cutout.png").convert("RGBA")
    c = c.resize((round(c.width * height / c.height), height), Image.LANCZOS)
    if hurt:
        white = Image.new("RGBA", c.size, (255, 255, 255, 0))
        white.putalpha(c.getchannel("A").point(lambda v: v * 180 // 255))
        c = c.copy()
        c.alpha_composite(white)
    return outer_glow(c, RED, 28, glow10 / 10) if glow10 else c


@lru_cache(None)
def rim_lit(name, height=CHAR_H, color=RED, dx=-7, strength=0.85, cool=0.12):
    """A Hiro cutout lit for the arena: a colored rim on the side facing the light (dx < 0: light from
    the right), and a slight cool tint overall."""
    import numpy as np
    c = character(name, height)
    a = np.asarray(c.getchannel("A")).astype(np.float32) / 255
    shifted = np.zeros_like(a)
    if dx < 0:
        shifted[:, :dx] = a[:, -dx:]
    else:
        shifted[:, dx:] = a[:, :-dx]
    rim = np.clip(a - shifted, 0, 1)
    rim = np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    rgb = np.asarray(c.convert("RGB")).astype(np.float32)
    rgb = rgb * (1 - cool) + np.array([40, 60, 110], np.float32) * cool
    k = (rim * strength)[..., None]
    rgb = rgb * (1 - k) + np.array(color, np.float32) * k + 60 * k
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    out.putalpha(c.getchannel("A"))
    return out


# ---------- Episode 2: fight devices ----------

BOSS_TITLE = "BOSS 1 · THE 7-SECOND SCAN"


@lru_cache(None)
def hp_bar(hp, chip=None, title=BOSS_TITLE, flash=False, w=1040):
    """The boss health bar: title, ink frame, red fill to hp (0-100), a white 'chip' from hp up to chip
    (the damage just taken, catching up), the percentage on the right. flash: the frame lights white."""
    chip = hp if chip is None else max(chip, hp)
    h = 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((4, 20), title, font=font(34), fill=WHITE, anchor="lm", stroke_width=4, stroke_fill=INK)
    d.rounded_rectangle((0, 46, w - 1, 120), radius=20, fill=INK, outline=WHITE if flash else GOLD, width=5)
    x0, x1, y0, y1 = 96, w - 130, 60, 106
    d.rounded_rectangle((x0, y0, x1, y1), radius=12, fill=(70, 26, 34))
    span = x1 - x0
    if chip > hp:
        d.rounded_rectangle((x0, y0, x0 + span * chip / 100, y1), radius=12, fill=WHITE)
    if hp > 0:
        d.rounded_rectangle((x0, y0, x0 + max(24, span * hp / 100), y1), radius=12, fill=RED)
        d.rounded_rectangle((x0 + 8, y0 + 6, x0 + max(24, span * hp / 100) - 8, y0 + 14), radius=4, fill=(255, 140, 140))
    d.text((48, 83), "HP", font=font(30), fill=GOLD, anchor="mm")
    d.text((w - 66, 83), f"{hp}%", font=font(32), fill=WHITE, anchor="mm")
    return img


@lru_cache(None)
def move_tracker(done=(), current=None, finisher_q=True):
    """Top-left strip: MOVES 1-5. Done moves tick green; 5 is the gold FINISHER (a '?' until it lands)."""
    slot, gap = 64, 12
    w = 150 + 5 * (slot + gap)
    img = Image.new("RGBA", (w, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 8, w - 1, 88), radius=20, fill=INK, outline=WHITE, width=4)
    d.text((22, 48), "MOVES", font=font(28), fill=GOLD, anchor="lm")
    for i in range(5):
        n = i + 1
        x = 140 + i * (slot + gap)
        fin = n == 5
        col = GREEN if n in done and not fin else GOLD if n in done else (GOLD if fin else (60, 70, 92))
        fill = col if n in done else (36, 45, 66)
        out = WHITE if n == current else (GOLD if fin else (90, 100, 122))
        d.rounded_rectangle((x, 16, x + slot, 80), radius=14, fill=fill, outline=out, width=5 if n == current else 3)
        if n in done:
            check_mark(d, x + slot / 2, 48, 34, WHITE, 7)
        else:
            d.text((x + slot / 2, 49), "?" if fin and finisher_q else str(n), font=font(32), fill=GOLD if fin else WHITE,
                   anchor="mm")
    return img


@lru_cache(None)
def impact(color, k20, r=300, spikes=14, seed=3):
    """An anime impact star at expansion k20/20: jagged spikes in color with a white core, fading out."""
    import random
    rnd = random.Random(seed)
    k = k20 / 20
    R = int(r * (0.35 + 0.65 * ease(k)))
    img = Image.new("RGBA", (2 * r + 20, 2 * r + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = r + 10
    pts, pts2 = [], []
    for i in range(spikes * 2):
        a = math.pi * i / spikes + rnd.uniform(-0.08, 0.08)
        rr = R * (1.0 if i % 2 == 0 else 0.45) * rnd.uniform(0.8, 1.1)
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        pts2.append((c + rr * 0.6 * math.cos(a), c + rr * 0.6 * math.sin(a)))
    alpha = int(255 * (1 - max(0, k - 0.45) / 0.55))
    d.polygon(pts, fill=color + (alpha,))
    d.polygon(pts2, fill=(255, 255, 255, alpha))
    if k < 0.6:  # a shock ring
        rr = R * 1.15
        d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=(255, 255, 255, int(alpha * 0.8)), width=8)
    return img


@lru_cache(None)
def focus_lines(seed=0, color=(255, 255, 255), alpha=120, cx=960, cy=540, inner=430):
    """Anime focus (speed) lines converging on (cx, cy), full frame; vary seed per frame for flicker."""
    import random
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    R = 1400
    for i in range(90):
        a = rnd.uniform(0, 2 * math.pi)
        r0 = inner * rnd.uniform(0.9, 1.4)
        wdt = rnd.uniform(0.004, 0.014)
        p = [(cx + r0 * math.cos(a), cy + r0 * 0.62 * math.sin(a)),
             (cx + R * math.cos(a - wdt), cy + R * math.sin(a - wdt)),
             (cx + R * math.cos(a + wdt), cy + R * math.sin(a + wdt))]
        d.polygon(p, fill=color + (int(alpha * rnd.uniform(0.5, 1)),))
    return img


@lru_cache(None)
def dmg_text(text, color=RED, size=110):
    f = font(size)
    l, t, r, b = f.getbbox(text, stroke_width=8)
    img = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((10 - l, 10 - t), text, font=f, fill=color, stroke_width=8, stroke_fill=INK)
    return img


@lru_cache(None)
def big_text(text, size=120, color=WHITE, stroke=INK, sw=10):
    """Big stroked title text (BOSS DEFEATED, the countdown digits)."""
    f = font(size)
    l, t, r, b = f.getbbox(text, stroke_width=sw)
    img = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((10 - l, 10 - t), text, font=f, fill=color, stroke_width=sw, stroke_fill=stroke)
    return img


def shake(t, t0, amp=26, dur=0.45, freq=31):
    """Screen-shake offset (dx, dy) for a hit at t0, decaying over dur."""
    if t < t0 or t > t0 + dur:
        return 0, 0
    k = 1 - (t - t0) / dur
    return int(amp * k * math.sin((t - t0) * freq * 2 * math.pi / 3)), int(amp * 0.6 * k * math.cos((t - t0) * freq * 1.7))


def offset_frame(f, dx, dy, fill=ARENA_FLOOR):
    if not dx and not dy:
        return f
    out = Image.new("RGBA", f.size, fill + (255,))
    out.alpha_composite(f, (dx, dy)) if dx >= 0 and dy >= 0 else out.paste(f, (dx, dy))
    return out


def flash(f, a, color=(255, 255, 255)):
    """Blend the frame toward a color by a (0-1): hit flashes."""
    if a <= 0.01:
        return f
    return Image.blend(f, Image.new("RGBA", f.size, color + (255,)), min(1.0, a))


def camera(f, zoom=1.0, cx=W / 2, cy=H / 2):
    """Zoom into (cx, cy) by zoom (>= 1), keeping the frame filled."""
    if zoom <= 1.002:
        return f
    w, h = W / zoom, H / zoom
    x0 = clamp(cx - w / 2, 0, W - w)
    y0 = clamp(cy - h / 2, 0, H - h)
    return f.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def confetti(canvas, t, t0, n=140, seed=5, colors=None, burst_xy=(960, 420)):
    """Gold/green/blue confetti bursting from burst_xy at t0, then falling and fluttering."""
    import random
    if t < t0:
        return
    colors = colors or (GOLD, GREEN, BLUE, WHITE, PURPLE, RED)
    rnd = random.Random(seed)
    d = ImageDraw.Draw(canvas)
    dt = t - t0
    for i in range(n):
        a = rnd.uniform(-math.pi, 0)
        v = rnd.uniform(500, 1300)
        x = burst_xy[0] + math.cos(a) * v * dt * 0.9 + 40 * math.sin(dt * 5 + i)
        y = burst_xy[1] + math.sin(a) * v * dt + 520 * dt * dt
        if y > H + 40:
            continue
        s = rnd.uniform(9, 18)
        rot = dt * rnd.uniform(4, 12) + i
        cw = abs(math.cos(rot)) * s + 2
        col = colors[i % len(colors)]
        d.polygon([(x - cw, y - s / 2), (x + cw, y - s / 2 + 3), (x + cw, y + s / 2), (x - cw, y + s / 2 - 3)], fill=col)


def sparkles(canvas, t, cx, cy, r=260, n=18, seed=2, color=GOLD):
    """Twinkling four-point stars around (cx, cy)."""
    import random
    rnd = random.Random(seed)
    d = ImageDraw.Draw(canvas)
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        rr = r * rnd.uniform(0.4, 1.0)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.8
        tw = max(0.0, math.sin(t * rnd.uniform(3, 6) + i))
        s = 4 + 18 * tw
        if s < 6:
            continue
        d.polygon([(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s, y), (x + s * 0.25, y + s * 0.25), (x, y + s),
                   (x - s * 0.25, y + s * 0.25), (x - s, y), (x - s * 0.25, y - s * 0.25)], fill=color)


@lru_cache(None)
def breathing(img_key, phase12, height=CHAR_H, lit=False):
    """A character cutout with a subtle breathing scale (phase 0-11 of a ~3 s cycle)."""
    c = rim_lit(img_key, height) if lit else character(img_key, height)
    k = 1 + 0.012 * math.sin(2 * math.pi * phase12 / 12)
    return c.resize((int(c.width * (2 - k)), int(c.height * k)), Image.BILINEAR)


def put_char(canvas, name, cx, t, feet_y=FEET_Y, height=CHAR_H, lit=False, land_t=None, alpha=1.0):
    """Place a character with idle breathing; land_t: a squash-and-stretch landing at that time."""
    img = breathing(name, int(t / 3 * 12) % 12, height, lit)
    if land_t is not None and land_t <= t < land_t + 0.3:
        k = (t - land_t) / 0.3
        sy = 1 - 0.1 * math.sin(math.pi * k) * (1 - k)
        img = img.resize((int(img.width * (2 - sy)), int(img.height * sy)), Image.BILINEAR)
    put_feet(canvas, img, cx, feet_y, alpha=alpha)


class VideoClip:
    """An AI video clip, decoded once to JPEG frames at 1920x1080 / 30 fps; frame(t) holds the last frame."""

    def __init__(self, mp4, cache_dir):
        self.dir = Path(cache_dir)
        if not (self.dir / "0001.jpg").exists():
            self.dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf",
                            f"scale={W}:{H}:flags=lanczos,fps={FPS}", "-q:v", "2", str(self.dir / "%04d.jpg")], check=True)
        self.n = len(list(self.dir.glob("*.jpg")))
        self.duration = self.n / FPS

    def frame(self, t, speed=1.0):
        i = min(self.n, max(1, int(t * speed * FPS) + 1))
        return Image.open(self.dir / f"{i:04d}.jpg").convert("RGBA")


# --- the resume that levels up through Episode 2 ---

RES_W, RES_H = 600, 800
JOB_TITLES = ("ACCOUNT COORDINATOR", "CUSTOMER SUPPORT SPECIALIST", "SALES INTERN")
HEADLINE = "ACCOUNT MANAGER · SOFTWARE RENEWALS · CLIENT ONBOARDING"


@lru_cache(None)
def fight_resume(cols=2, decor=True, gap=0, bold=0, headers=0, bullets=False, star=False, headline=0,
                 glow_top=False, edu_first=False, top_line_gold=False):
    """The Episode 2 resume, one flag per move:
    cols 2 → 1 (move 2), decor: skill bars, stars, icons, photo (move 2), gap 0-10: white space (move 2),
    bold: how many job titles are bold on their own line (move 1), headers 0/1: standard section names
    (move 3; 0 = vague 'MY JOURNEY' style labels), bullets: short bullets instead of paragraphs (move 4),
    star: a gold star on the first bullet (move 4), headline: characters of HEADLINE typed under the
    name (move 5), glow_top / top_line_gold: the top line glows (the open loop)."""
    pad = 34
    img = Image.new("RGBA", (RES_W + 16, RES_H + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 12, RES_W + 10, RES_H + 12), radius=20, fill=(0, 0, 0, 60))
    d.rounded_rectangle((0, 0, RES_W, RES_H), radius=20, fill=WHITE, outline=INK, width=6)
    # name + headline
    d.rounded_rectangle((pad, 30, pad + 300, 62), radius=8, fill=INK)
    hl_y = 76
    if headline:
        txt = HEADLINE[:headline]
        if glow_top or top_line_gold:
            d.rounded_rectangle((pad - 10, hl_y - 8, RES_W - pad + 10, hl_y + 32), radius=10, fill=(255, 240, 190),
                                outline=GOLD, width=3)
        d.text((pad, hl_y + 12), txt, font=font(15), fill=GOLD_TEXT if top_line_gold else INK, anchor="lm")
    else:
        if glow_top:
            d.rounded_rectangle((pad - 10, hl_y - 8, RES_W - pad + 10, hl_y + 32), radius=10, fill=(255, 240, 190),
                                outline=GOLD, width=4)
        d.rounded_rectangle((pad, hl_y + 4, pad + 220, hl_y + 20), radius=6, fill=LIGHT)
    y = 128 + gap * 3
    x0, x1 = pad, RES_W - pad
    layout = {}
    if cols == 2:  # sidebar on the left
        sx1 = 210
        d.rectangle((6, 112, sx1, RES_H - 6), fill=(232, 238, 246))
        if decor:
            d.ellipse((50, 128, 150, 228), fill=LIGHT, outline=INK, width=4)
            img.alpha_composite(person_icon(GRAY, 50), (75, 150))
        sy = 250
        d.text((24, sy), "MY SUPERPOWERS" if not headers else "SKILLS", font=font(17), fill=MUTED, anchor="lm")
        sy += 28
        for i in range(5):
            d.rounded_rectangle((24, sy, 120, sy + 10), radius=4, fill=LIGHT)
            if decor:
                d.rounded_rectangle((24, sy + 16, 190, sy + 26), radius=5, fill=LIGHT)
                d.rounded_rectangle((24, sy + 16, 24 + 166 * (0.5 + 0.1 * ((i * 3) % 5)), sy + 26), radius=5, fill=BLUE)
                for k in range(5):
                    cx = 30 + k * 22
                    col = GOLD if k < 3 + (i % 2) else LIGHT
                    d.regular_polygon((cx, sy + 44, 9), 5, rotation=-18, fill=col)
            sy += 62 if decor else 30
        if decor:
            for k in range(4):
                d.ellipse((24 + k * 44, RES_H - 70, 60 + k * 44, RES_H - 34), fill=[BLUE, GREEN, RED, PURPLE][k])
        x0 = sx1 + 20
        layout["sidebar"] = (6, 112, sx1, RES_H - 6)

    def header(label_std, label_vague):
        nonlocal y
        if headers:
            d.text((x0, y), label_std, font=font(22), fill=INK, anchor="lm")
            d.line((x0, y + 16, x1, y + 16), fill=INK, width=3)
        else:
            d.text((x0, y), label_vague, font=font(16), fill=GRAY, anchor="lm")
        layout[label_std] = y
        y += 34 + gap * 2

    def experience():
        nonlocal y
        header("EXPERIENCE", "MY JOURNEY")
        for j, title in enumerate(JOB_TITLES[:3 if cols == 1 else 2]):
            if j < bold:
                d.text((x0, y + 8), title if cols == 1 or len(title) < 20 else title.replace("CUSTOMER ", "CUST. "),
                       font=font(21 if cols == 1 else 17), fill=INK, anchor="lm")
                y += 28
                d.rounded_rectangle((x0, y, x0 + 150, y + 10), radius=4, fill=GRAY)
                d.rounded_rectangle((x1 - 90, y, x1, y + 10), radius=4, fill=LIGHT)
                y += 22
            else:
                d.rounded_rectangle((x0, y, x0 + 120, y + 10), radius=4, fill=GRAY)
                d.text((x0 + 130, y + 5), title.title()[:22 if cols == 2 else 40], font=font(13), fill=LIGHT, anchor="lm")
                y += 22
            layout[f"job{j}"] = y
            if bullets:
                for b in range(3):
                    lw = (x1 - x0 - 30) * (0.92 - 0.18 * ((b + j) % 3))
                    d.ellipse((x0 + 2, y + 2, x0 + 12, y + 12), fill=INK)
                    if star and j == 0 and b == 0:
                        d.regular_polygon((x0 + 7, y + 7, 13), 5, rotation=-18, fill=GOLD, outline=INK)
                        d.rounded_rectangle((x0 + 24, y + 1, x0 + 24 + lw, y + 13), radius=5, fill=GREEN)
                    else:
                        d.rounded_rectangle((x0 + 24, y + 1, x0 + 24 + lw, y + 13), radius=5, fill=LIGHT if b else GRAY)
                    y += 22
            else:
                for b in range(4):
                    d.rounded_rectangle((x0, y + 1, x1 - (60 if b == 3 else 0), y + 9), radius=4, fill=LIGHT)
                    y += 13
            y += 14 + gap * 2

    def education():
        nonlocal y
        header("EDUCATION", "WHERE I LEARNED")
        d.rounded_rectangle((x0, y, x0 + 220, y + 12), radius=5, fill=GRAY)
        d.rounded_rectangle((x1 - 90, y, x1, y + 10), radius=4, fill=LIGHT)
        y += 40 + gap * 2

    def skills():
        nonlocal y
        header("SKILLS", "WHAT I BRING")
        sx = x0
        for k, wdt in enumerate((110, 90, 130, 80)):
            d.rounded_rectangle((sx, y, sx + wdt, y + 24), radius=12, fill=(226, 236, 250), outline=BLUE, width=2)
            sx += wdt + 12
        y += 40

    if edu_first:
        education()
        experience()
    else:
        experience()
        education()
    if cols == 1:
        skills()
    elif decor and y < RES_H - 120:  # a crammed decorative footer in the main column
        for k in range(3):
            d.rounded_rectangle((x0, y + k * 14, x1, y + k * 14 + 8), radius=4, fill=(242, 214, 220))
    return img, layout


def fight_resume_img(**kw):
    return fight_resume(**kw)[0]


@lru_cache(None)
def heat_overlay(k20, w=RES_W, h=RES_H):
    """An eye-tracking style heat glow following a skim path (across the top, down the left, shorter and
    shorter lines), revealed up to k20/20. An illustration, not real data."""
    import numpy as np
    path = scan_path(w, h)
    n = max(1, int(len(path) * k20 / 20))
    heat = np.zeros((h // 4, w // 4), np.float32)
    yy, xx = np.mgrid[0:h // 4, 0:w // 4]
    for (x, y) in path[:n]:
        heat += np.exp(-(((xx - x / 4) ** 2) + ((yy - y / 4) ** 2)) / (2 * 9 ** 2))
    heat = np.clip(heat / 6, 0, 1)
    col = np.zeros((h // 4, w // 4, 4), np.float32)
    # green → yellow → red
    col[..., 0] = np.clip(heat * 2, 0, 1) * 255
    col[..., 1] = np.clip(2 - heat * 2, 0, 1) * 220
    col[..., 2] = 40
    col[..., 3] = np.clip(heat * 1.4, 0, 0.75) * 255
    im = Image.fromarray(col.astype(np.uint8), "RGBA").resize((w, h), Image.BILINEAR)
    return im.filter(ImageFilter.GaussianBlur(6))


@lru_cache(None)
def scan_path(w=RES_W, h=RES_H):
    """Points of a top-down skim: a full sweep across the top, then down the left with shrinking sweeps."""
    pts = []
    rows = [(60, 0.95), (110, 0.85), (200, 0.6), (300, 0.45), (400, 0.35), (500, 0.25), (600, 0.2), (700, 0.12)]
    for y, reach in rows:
        for k in range(14):
            pts.append((40 + (w - 80) * reach * k / 13, y))
        pts.append((40, y + 50))
    return tuple(pts)


# ---------- limited animation (code-only character motion, no AI video) ----------
# TV anime moves characters with a few strong key poses, held frames, smear frames between poses, and
# secondary motion (hair, cloth) on top. These helpers do that with the approved cutouts, for free.

def on_twos(t, fps=12):
    """Quantize time to anime's 'on twos' (12 drawings a second): snappier, and halves warp renders."""
    return math.floor(t * fps) / fps


def mesh_warp(img, dx_fn, cols=12, rows=24):
    """Warp img by a horizontal displacement field dx_fn(x, y) (pixels, in img coordinates)."""
    w, h = img.size
    cw, ch = w / cols, h / rows
    mesh = []
    for j in range(rows):
        for i in range(cols):
            x0, y0, x1, y1 = i * cw, j * ch, (i + 1) * cw, (j + 1) * ch
            box = (int(x0), int(y0), int(x1), int(y1))
            quad = (x0 - dx_fn(x0, y0), y0, x0 - dx_fn(x0, y1), y1, x1 - dx_fn(x1, y1), y1, x1 - dx_fn(x1, y0), y0)
            mesh.append((box, quad))
    return img.transform(img.size, Image.MESH, mesh, Image.BICUBIC)


@lru_cache(maxsize=512)
def wind(name, height, tq, amp=9.0, hair=0.17, lean=4.0, whip=0.0, lit=False):
    """A character cutout with hair swaying (top `hair` of the figure, strongest at the tips) and a gentle
    whole-body lean, at quantized time tq. whip > 0 throws the hair back (to the left) after a lunge."""
    c = rim_lit(name, height) if lit else character(name, height)
    h = c.height
    hy = hair * h

    def dx(x, y):
        k = clamp((hy - y) / hy) ** 1.3                       # 1 at the top of the hair, 0 at the forehead
        sway = amp * k * math.sin(2 * math.pi * 0.9 * tq - y / 55)
        flick = 0.35 * amp * k * math.sin(2 * math.pi * 2.3 * tq + x / 40)
        body = lean * (1 - y / h) * math.sin(2 * math.pi * 0.45 * tq)
        return sway + flick + body - whip * k
    pad = int(amp + abs(whip) + lean + 4)
    big = Image.new("RGBA", (c.width + 2 * pad, h), (0, 0, 0, 0))
    big.alpha_composite(c, (pad, 0))
    return mesh_warp(big, lambda x, y: dx(x - pad, y))


def smear(img, dx, dy=0, copies=7, fade=0.7):
    """An anime smear: the drawing moved by (dx, dy) this frame; fading copies trail behind it.
    Returns (image, (ox, oy)): paste the image so that (ox, oy) lands where img's top-left would."""
    w, h = img.width + abs(int(dx)), img.height + abs(int(dy))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fx, fy = max(int(dx), 0), max(int(dy), 0)          # the sharp drawing's top-left in `out`
    for k in range(copies, 0, -1):
        f = k / copies
        out.alpha_composite(faded(img, (1 - f) * fade + 0.05), (int(fx - dx * f), int(fy - dy * f)))
    out.alpha_composite(img, (fx, fy))
    return out, (fx, fy)


@lru_cache(maxsize=64)
def tinted_ghost(name, height, color, alpha):
    """A flat-colored ghost of a cutout, for afterimages."""
    c = character(name, height)
    g = Image.new("RGBA", c.size, color + (0,))
    g.putalpha(c.getchannel("A").point(lambda v: v * alpha // 255))
    return g



# ---------- quality pass (from Episode 3): anti-aliasing, grounding, glow, a living idle ----------

HQ = dict(crf=16, preset="slow", tune="animation")   # Encoder(out, **HQ)


@lru_cache(None)
def impact_aa(color, k20, r=300, spikes=14, seed=3):
    """impact() drawn at 2x and scaled down: smooth edges instead of Pillow's jaggies."""
    big = impact(color, k20, r * 2, spikes, seed)
    return big.resize((big.width // 2, big.height // 2), Image.LANCZOS)


@lru_cache(None)
def focus_lines_aa(seed=0, color=(255, 255, 255), alpha=120, cx=960, cy=540, inner=430):
    """focus_lines() drawn at 2x and scaled down."""
    import random
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    R = 2800
    for i in range(90):
        a = rnd.uniform(0, 2 * math.pi)
        r0 = inner * 2 * rnd.uniform(0.9, 1.4)
        wdt = rnd.uniform(0.004, 0.014)
        d.polygon([(2 * cx + r0 * math.cos(a), 2 * cy + r0 * 0.62 * math.sin(a)),
                   (2 * cx + R * math.cos(a - wdt), 2 * cy + R * math.sin(a - wdt)),
                   (2 * cx + R * math.cos(a + wdt), 2 * cy + R * math.sin(a + wdt))],
                  fill=color + (int(alpha * rnd.uniform(0.5, 1)),))
    return img.resize((W, H), Image.LANCZOS)


def aa_beam(canvas, p0, p1, color, widths=(40, 20, 8), cap=True):
    """An energy beam from p0 to p1 (glow, color, white core), drawn at 2x on its bounding box: smooth edges."""
    pad = max(widths) + 40
    x0, y0 = min(p0[0], p1[0]) - pad, min(p0[1], p1[1]) - pad
    x1, y1 = max(p0[0], p1[0]) + pad, max(p0[1], p1[1]) + pad
    w, h = int(x1 - x0), int(y1 - y0)
    big = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    a = ((p0[0] - x0) * 2, (p0[1] - y0) * 2)
    b = ((p1[0] - x0) * 2, (p1[1] - y0) * 2)
    glow = Image.new("RGBA", big.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).line((a, b), fill=color + (150,), width=widths[0] * 3)
    big.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    for wdt, col in ((widths[1] * 2, color + (240,)), (widths[2] * 2, (255, 255, 255, 255))):
        d.line((a, b), fill=col, width=wdt)
        if cap:
            for c in (a, b):
                d.ellipse((c[0] - wdt / 2, c[1] - wdt / 2, c[0] + wdt / 2, c[1] + wdt / 2), fill=col)
    canvas.alpha_composite(big.resize((w, h), Image.LANCZOS), (int(x0), int(y0)))


@lru_cache(None)
def _shadow_blob(w, h, alpha):
    img = Image.new("L", (w * 2, h * 4), 0)
    ImageDraw.Draw(img).ellipse((w * 0.5, h * 1.5, w * 1.5, h * 2.5), fill=alpha)
    img = img.filter(ImageFilter.GaussianBlur(h * 0.35))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.putalpha(img)
    return out


def ground_shadow(canvas, cx, width=300, alpha=110, feet_y=FEET_Y, lift=0.0):
    """A soft contact shadow under a character's feet; lift (0-1) shrinks and fades it for a jump."""
    k = 1 - 0.5 * clamp(lift)
    w, h = int(width * k), int(width * 0.16 * k)
    put(canvas, _shadow_blob(max(w, 4), max(h, 2), int(alpha * (1 - 0.6 * clamp(lift)))), cx, feet_y - 4)


def bloom(f, threshold=170, strength=0.55, radius=10):
    """A glow pass: bright parts of the frame bleed light (computed at half size). Returns a new frame."""
    import numpy as np
    small = f.convert("RGB").resize((W // 2, H // 2), Image.BILINEAR)
    a = np.asarray(small).astype(np.float32)
    lum = a.max(axis=2, keepdims=True)
    bright = a * np.clip((lum - threshold) / (255 - threshold), 0, 1)
    glow = Image.fromarray(bright.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)).resize((W, H), Image.BILINEAR)
    base = np.asarray(f.convert("RGB")).astype(np.float32)
    g = np.asarray(glow).astype(np.float32) * strength
    out = 255 - (255 - base) * (255 - g) / 255                # screen blend
    return Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert("RGBA")


def mesh_warp2(img, fn, cols=14, rows=28):
    """Warp img by a displacement field fn(x, y) -> (dx, dy) in img pixels (where each point moves to)."""
    w, h = img.size
    cw, ch = w / cols, h / rows
    mesh = []
    for j in range(rows):
        for i in range(cols):
            x0, y0, x1, y1 = i * cw, j * ch, (i + 1) * cw, (j + 1) * ch
            q = []
            for (x, y) in ((x0, y0), (x0, y1), (x1, y1), (x1, y0)):
                dx, dy = fn(x, y)
                q += [x - dx, y - dy]
            mesh.append(((int(x0), int(y0), int(x1), int(y1)), tuple(q)))
    return img.transform(img.size, Image.MESH, mesh, Image.BICUBIC)


def _noise(t, seed=0.0):
    """Smooth organic motion: incommensurate sines, roughly -1..1."""
    return (0.55 * math.sin(2 * math.pi * 0.47 * t + seed) + 0.3 * math.sin(2 * math.pi * 0.83 * t + 1.7 + seed)
            + 0.15 * math.sin(2 * math.pi * 1.71 * t + 4.1 + seed))


@lru_cache(None)
def _figure_bounds(name, height):
    """Per-row left/right extent of a cutout's silhouette, and its center column."""
    import numpy as np
    a = np.asarray(character(name, height).getchannel("A")) > 64
    cols = np.where(a.any(0))[0]
    return int((cols.min() + cols.max()) / 2), a.shape[1]


def alive(name, height, t, wind_amp=8.0, breath=3.0, shift=3.0, cloth=5.0, whip=0.0, lit=False,
          hair=0.17, hips=0.52):
    """A held pose that looks alive (smooth, 30 fps): breathing lifts the chest and shoulders, a slow weight
    shift sways the hips with the head following (feet planted), hair waves root to tip with the tips
    lagging and lifting, the blazer's edges flutter in the same wind. whip > 0 throws the hair back."""
    c = rim_lit(name, height) if lit else character(name, height)
    h, w = c.height, c.width
    cx, _ = _figure_bounds(name, height)
    hy, py = hair * h, hips * h
    b = 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.4)            # breath cycle, about 3.4 s
    sh = _noise(t * 0.6, 0.3)                                    # weight shift

    def fn(x, y):
        dx = dy = 0.0
        # weight shift: 0 at the feet, full at the hips, 0.7 at the head
        if y > py:
            k = (h - y) / (h - py)
        else:
            k = 1 - 0.3 * (py - y) / py
        dx += shift * sh * clamp(k) ** 1.2
        # breathing: the chest and shoulders rise (strongest at the shoulders, nothing below the waist)
        if y < py:
            kb = clamp(1 - abs(y - 0.25 * h) / (0.27 * h))
            dy -= breath * b * kb
        # hair: a wave travelling from the roots to the tips, tips lagging and lifting
        if y < hy:
            k = clamp((hy - y) / hy) ** 1.4
            lag = 0.35 * k
            wv = _noise(t - lag, 1.1) + 0.35 * math.sin(2 * math.pi * 2.1 * (t - lag) + x / 35)
            dx += wind_amp * k * wv - whip * k
            dy -= 0.25 * abs(wind_amp * k * wv) + 0.15 * whip * k
        # cloth: the blazer's outer edges (beyond the torso) flutter, between the shoulders and the hem
        if 0.24 * h < y < 0.58 * h:
            ke = clamp((abs(x - cx) - 0.16 * w) / (0.18 * w)) * clamp(1 - abs(y - 0.45 * h) / (0.16 * h))
            dx += cloth * ke * (_noise(t * 1.6, 2.2) + 0.3 * math.sin(2 * math.pi * 3.0 * t + y / 20))
        return dx, dy
    pad = int(wind_amp + abs(whip) + shift + cloth + 6)
    big = Image.new("RGBA", (w + 2 * pad, h + pad), (0, 0, 0, 0))
    big.alpha_composite(c, (pad, pad))
    return mesh_warp2(big, lambda x, y: fn(x - pad, y - pad))   # feet stay on the bottom edge (put_feet)
