"""Draft animatic of Episode 1's hook (clip 01): the real voice, real art, rough motion.

Sentence timing comes from the pauses in the voice clip (ffmpeg silencedetect); word
timing inside a sentence is spread by character count, so captions are approximate.
Final captions should use real word timestamps (the editor's auto-captions or ElevenLabs).

usage:
    python render/ep01_hook_animatic.py <voice.mp3> <out.mp4> [--stills DIR]
Needs Pillow and ffmpeg on PATH.
"""
import argparse
import math
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 30
INK, WHITE = (27, 35, 51), (255, 255, 255)
GREEN, RED, GOLD, BROWN = (31, 181, 107), (229, 72, 77), (242, 179, 61), (140, 96, 64)
FONT_PATH = str(ROOT / "brand/fonts/ArchivoBlack-Regular.ttf")
CUTOUTS = ROOT / "brand/characters/hiro/cutouts"
# Caption text uses darker shades of green and gold: the brand ones are too light to read on white labels.
GREEN_TEXT, GOLD_TEXT = (17, 140, 79), (176, 112, 0)
COLORS = {"*": RED, "+": GREEN_TEXT, "^": GOLD_TEXT}

# The hook, as (sentence -> caption chunks). Markup: *red*, +green+, ^gold^.
GROUPS = [  # each group is the speech between two pauses in the clip
    [["A NEW GRAD'S", "RESUME LOOKS", "*EMPTY.*"],
     ["A CAREER SWITCHER'S", "RESUME LOOKS LIKE", "*THE WRONG JOB.*"],
     ["SAME JOB HUNT,", "^OPPOSITE PROBLEMS.^"]],
    [["THERE ARE", "+SIX TYPES+", "OF JOB SEEKER,", "AND EACH ONE", "IS STUCK", "FOR A DIFFERENT REASON."],
     ["SO FIND THE ONE", "THAT SOUNDS", "+MOST LIKE YOU.+"]],
    [["AND STAY FOR", "THE LAST ONE,", "BECAUSE THE", "*HARDEST TYPE*", "TO FIX IS THE ONE", "WHO LOOKS",
      "^PERFECT ON PAPER.^"]],
]

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT_PATH, size)
    return _fonts[size]


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def plain(chunk):
    return re.sub(r"[*+^]", "", chunk)


# ---------- timing ----------

def speech_segments(audio):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", audio, "-af", "silencedetect=noise=-40dB:d=0.25",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                               capture_output=True, text=True).stdout)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    segs, cur = [], 0.0
    for s, e in zip(starts, ends):
        if s > cur + 0.3:
            segs.append((cur, s))
        cur = e
    if dur > cur + 0.3:
        segs.append((cur, dur))
    return segs, dur


def build_timeline(audio):
    segs, dur = speech_segments(audio)
    if len(segs) != len(GROUPS):  # fall back to spreading every group across the whole clip
        total = sum(len(plain(c)) for g in GROUPS for s in g for c in s)
        segs, t = [], 0.0
        for g in GROUPS:
            n = sum(len(plain(c)) for s in g for c in s)
            segs.append((t, t + dur * n / total))
            t += dur * n / total
    chunks, sentence_starts = [], []
    for (a, b), group in zip(segs, GROUPS):
        total = sum(len(plain(c)) + 2 for s in group for c in s)
        t = a
        for sentence in group:
            sentence_starts.append(t)
            for c in sentence:
                d = (b - a) * (len(plain(c)) + 2) / total
                chunks.append({"text": c, "start": t, "end": t + d})
                t += d
    for i in range(len(chunks) - 1):  # hold each caption until the next one appears
        chunks[i]["end"] = chunks[i + 1]["start"]
    chunks[-1]["end"] = dur + 0.6
    return chunks, sentence_starts, dur


def chunk_time(chunks, word):
    return next(c["start"] for c in chunks if word in c["text"])


# ---------- drawing pieces ----------

def caption_image(chunk):
    tokens = re.findall(r"([*+^])(.+?)\1|([^*+^]+)", chunk)
    parts = [(t[1], COLORS[t[0]]) if t[0] else (t[2], INK) for t in tokens]
    f = font(56)
    widths = [f.getlength(p[0]) for p in parts]
    pad_x, pad_y = 34, 20
    w, h = int(sum(widths)) + 2 * pad_x, 56 + 2 * pad_y + 10
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 6, w + 6, h + 6), radius=24, fill=WHITE, outline=INK, width=6)
    x = 6 + pad_x
    for (text, color), tw in zip(parts, widths):
        d.text((x, 6 + pad_y - 6), text, font=f, fill=color)
        x += tw
    return img


def stamp_image(text, color, size=72, angle=-9):
    f = font(size)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 70, size + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((6, 6, tw + 64, size + 54), radius=14, outline=color, width=10)
    d.text((35, 22), text, font=f, fill=color)
    return img.rotate(angle, resample=Image.BICUBIC, expand=True)


def resume_image(kind):
    img = Image.new("RGBA", (330, 430), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((5, 5, 325, 425), radius=18, fill=WHITE, outline=INK, width=6)
    d.rounded_rectangle((35, 40, 210, 62), radius=8, fill=INK)
    lines = [(35, 95, 290), (35, 125, 230)] if kind == "empty" else \
        [(35, 95, 290), (35, 125, 250), (35, 175, 290), (35, 205, 270), (35, 255, 290), (35, 285, 240), (35, 335, 280)]
    for x, y, x2 in lines:
        d.rounded_rectangle((x, y, x2, y + 12), radius=6, fill=(205, 212, 222))
    if kind == "wrong":  # a coffee cup: the old job showing through
        d.rounded_rectangle((235, 30, 285, 80), radius=8, fill=BROWN)
        d.arc((272, 40, 300, 68), start=270, end=90, fill=BROWN, width=7)
    return img


def card_image(n, outline=None, show_q=True, ghost=None):
    img = Image.new("RGBA", (260, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4, 4, 256, 316), radius=22, fill=INK, outline=outline or INK, width=10 if outline else 4)
    d.text((22, 16), str(n), font=font(34), fill=GOLD)
    if ghost is not None:
        img.alpha_composite(ghost, ((260 - ghost.width) // 2, 316 - ghost.height - 10))
    if show_q:
        f = font(150)
        d.text((130, 165), "?", font=f, fill=WHITE, anchor="mm")
    return img


def silhouette(cutout, height, alpha):
    c = cutout.resize((round(cutout.width * height / cutout.height), height), Image.LANCZOS)
    a = c.getchannel("A").point(lambda v: int(v * alpha))
    sil = Image.new("RGBA", c.size, (238, 242, 246, 0))
    sil.putalpha(a)
    return sil


def banner_image(text):
    f = font(40)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 80, 78), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, tw + 80, 78), radius=16, fill=INK)
    d.text((40, 14), text, font=f, fill=GOLD)
    return img


def scaled(img, s):
    if abs(s - 1) < 0.01:
        return img
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)


def put(canvas, img, cx, cy, s=1.0, alpha=1.0):
    im = scaled(img, s)
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def put_feet(canvas, img, cx, feet_y):
    canvas.alpha_composite(img, (int(cx - img.width / 2), int(feet_y - img.height)))


# ---------- the scene ----------

def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice")
    ap.add_argument("out")
    ap.add_argument("--stills", default=None)
    args = ap.parse_args()

    chunks, S, dur = build_timeline(args.voice)
    t_empty, t_wrong = chunk_time(chunks, "EMPTY"), chunk_time(chunks, "WRONG JOB")
    t_hard, t_paper = chunk_time(chunks, "HARDEST"), chunk_time(chunks, "PERFECT ON PAPER")
    print("sentence starts:", [round(s, 2) for s in S], "duration:", round(dur, 2))

    bg = Image.open(ROOT / "brand/assets/grid-studio-1920x1080.png").convert("RGBA")
    char_h, feet = 700, 905

    def load(name):
        c = Image.open(CUTOUTS / f"hiro_{name}_v1_cutout.png").convert("RGBA")
        return c.resize((round(c.width * char_h / c.height), char_h), Image.LANCZOS)

    grad, switcher = load("newgrad"), load("switcher")
    perfect_raw = Image.open(CUTOUTS / "hiro_perfect_v1_cutout.png").convert("RGBA")
    res_empty, res_wrong = resume_image("empty"), resume_image("wrong")
    st_empty, st_wrong, st_hard = stamp_image("EMPTY", RED), stamp_image("WRONG JOB", RED), stamp_image("HARDEST", RED, 46, angle=-12)
    st_empty_s, st_wrong_s = stamp_image("EMPTY", RED, 44), stamp_image("WRONG JOB", RED, 44)
    banner = banner_image("CHOOSE YOUR TYPE")
    cards = [card_image(i + 1) for i in range(6)]
    cards_hi = [card_image(i + 1, outline=GREEN) for i in range(6)]
    card6_red = card_image(6, outline=RED)
    card6_red_noq = card_image(6, outline=RED, show_q=False)
    caps = {c["text"]: caption_image(c["text"]) for c in chunks}
    card_pos = [(530 + 130 + (i % 3) * 300, 150 + 160 + (i // 3) * 360) for i in range(6)]

    def frame(t):
        f = bg.copy()
        # Scenes 1-3: the two forms (before the pause into the card grid)
        if t < S[3]:
            if t < S[1]:  # 1. new grad + empty resume
                x = -300 + 900 * ease(t / 0.45)
                put_feet(f, grad, x, feet)
                put(f, res_empty, 1180, 520 + 40 * (1 - ease((t - 0.25) / 0.35)), alpha=ease((t - 0.25) / 0.3))
                if t >= t_empty:
                    k = ease((t - t_empty) / 0.12)
                    put(f, st_empty, 1180, 500, s=1.8 - 0.8 * k, alpha=k)
            elif t < S[2]:  # 2. whip to the switcher + wrong-job resume
                k = ease((t - S[1]) / 0.25)
                off = -1920 * k
                put_feet(f, grad, 600 + off, feet)
                put(f, res_empty, 1180 + off, 520)
                put(f, st_empty, 1180 + off, 500)
                put_feet(f, switcher, 600 + off + 1920, feet)
                put(f, res_wrong, 1180 + off + 1920, 520)
                if t >= t_wrong:
                    k2 = ease((t - t_wrong) / 0.12)
                    put(f, st_wrong, 1180, 500, s=1.8 - 0.8 * k2, alpha=k2)
            else:  # 3. both side by side
                k = ease((t - S[2]) / 0.35)
                out_k = ease((t - (S[3] - 0.3)) / 0.3)  # slide down into the pause
                drop = 900 * out_k
                put_feet(f, switcher, 600 + 760 * k, feet + drop)
                put_feet(f, grad, -300 + 860 * k, feet + drop)
                put(f, st_empty_s, -300 + 860 * k, 160 + drop, alpha=k)
                put(f, st_wrong_s, 600 + 760 * k, 160 + drop, alpha=k)
        # Scenes 4-6: character select
        grid_in = S[3] - 0.25
        if t >= grid_in:
            put(f, banner, 960, 80 - 120 * (1 - ease((t - grid_in) / 0.3)))
            step = (S[5] - S[4]) / 5 if S[5] > S[4] else 1
            for i, (cx, cy) in enumerate(card_pos):
                k = ease((t - grid_in - i * 0.12) / 0.25)
                if k <= 0:
                    continue
                img = cards[i]
                if S[4] <= t < S[5] and int((t - S[4]) / step) == i:
                    img = cards_hi[i]
                if t >= S[5]:
                    if i == 5:
                        flick = t < S[5] + 0.6 and int((t - S[5]) * 10) % 2 == 1
                        g = ease((t - t_paper) / 0.6)
                        if g > 0:
                            img = card_image(6, outline=RED, show_q=False, ghost=silhouette(perfect_raw, 280, 0.55 * g))
                        else:
                            img = card6_red_noq if flick else card6_red
                    else:
                        put(f, img, cx, cy, s=0.6 + 0.4 * k)
                        dim = Image.new("RGBA", (260, 320), (238, 242, 246, 150))
                        put(f, dim, cx, cy)
                        continue
                put(f, img, cx, cy, s=0.6 + 0.4 * k)
            if t >= t_hard:
                k = ease((t - t_hard) / 0.12)
                cx, cy = card_pos[5]
                put(f, st_hard, cx, cy + 95, s=1.8 - 0.8 * k, alpha=k)  # stamped onto card 6 itself
        # Captions
        for c in chunks:
            if c["start"] <= t < c["end"]:
                k = ease((t - c["start"]) / 0.08)
                put(f, caps[c["text"]], 960, 985, s=0.9 + 0.1 * k)
                break
        return f.convert("RGB")

    n = math.ceil((dur + 0.6) * FPS)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", args.voice, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", args.out],
                          stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close()
    ff.wait()
    print(f"wrote {args.out} ({n} frames)")

    if args.stills:
        d = Path(args.stills)
        d.mkdir(parents=True, exist_ok=True)
        moments = {"1_empty": t_empty + 0.3, "2_wrong": t_wrong + 0.3, "3_both": S[2] + 0.8,
                   "4_cards": S[3] + 1.5, "5_cursor": S[4] + 0.6, "6_hardest": t_paper + 0.7}
        for name, t in moments.items():
            frame(min(t, dur)).save(d / f"{name}.png")
        print(f"stills in {d}")


if __name__ == "__main__":
    main()
