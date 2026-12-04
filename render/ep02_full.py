"""Episode 2, "Beat the 7-Second Scan (Boss Fight #1)": the whole episode from script.md's directions.

Same machinery as ep01_full.py (one Scene per section, timed by word timestamps, a sound cue on every
graphic entrance, sections rendered in parallel then muxed with sound.py's mix), plus the Episode 2 kit:
arena mode (the studio at night), the boss (The Scan) with its HP bar, hit combos (beam, flash, shake,
impact, damage number, HP chip), the move tracker, the resume that levels up move by move, and four
ElevenLabs (Seedance) video clips for the big beats.

usage:
    python render/ep02_full.py                         # whole episode → export/ep02_v1.mp4
    python render/ep02_full.py --sections 03,04        # just these sections (each muxed with its sound)
    python render/ep02_full.py --stills DIR            # key-frame PNGs of every section, no video
    python render/ep02_full.py --platform instagram    # adds the "Comment LANDED" prompt
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F401,F403
import sound  # noqa: E402

EP = ROOT / "episodes/02-beat-the-7-second-scan"
AUDIO, BUILD, VID = EP / "audio", EP / "build", EP / "video"
CLIPS = {"v1": "v1_boss.mp4", "v2": "v2_hiro.mp4", "v3": "v3_finisher.mp4", "v4": "v4_shatter.mp4"}
SIL = "brand/assets/silhouettes/"
WAITLIST = "JOIN THE WAITLIST · LANDEDBY.COM"
COMMENT_CTA = "COMMENT “LANDED” · WE'LL DM YOU THE LINK"

# the resume after each move (kit.fight_resume flags)
R0 = dict()
R1 = dict(bold=2)
R2 = dict(cols=1, decor=False, gap=6, bold=3)
R3 = dict(R2, headers=1)
R4 = dict(R3, bullets=True, star=True)
R5 = dict(R4, headline=len(HEADLINE), top_line_gold=True)

HIRO_X, BOSS_XY, BOSS_H = 400, (1450, 430), 500
BOSS_AWAY = (1690, 300, 280)          # where the boss hovers while a move is being taught
RES_XY, RES_S = (1150, 560), 0.86


def instagram():
    return os.environ.get("EP_PLATFORM") == "instagram"


def probe_duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], capture_output=True, text=True).stdout)


@lru_cache(None)
def clip(name):
    return VideoClip(VID / CLIPS[name], BUILD / "clips" / name)


@lru_cache(None)
def res_img(**kw):
    return fight_resume_img(**kw)


def res_key(d, **extra):
    return tuple(sorted(dict(d, **extra).items()))


@lru_cache(None)
def res_from_key(key):
    return fight_resume(**dict(key))


def resume(d, **extra):
    return res_from_key(res_key(d, **extra))


def res_point(x, y, cx=RES_XY[0], cy=RES_XY[1], s=RES_S):
    """A point in resume coordinates → screen, for a resume put() at (cx, cy) with scale s."""
    return cx + (x - (RES_W + 16) / 2) * s, cy + (y - (RES_H + 16) / 2) * s


@lru_cache(None)
def strike_tip():
    """The pointing fingertip of the strike pose, relative to its feet anchor (dx, dy)."""
    c = character("strike-blue")
    a = c.getchannel("A")
    w, h = c.size
    px = a.load()
    best = (0, 0)
    for y in range(0, int(h * 0.45)):
        for x in range(w - 1, 0, -1):
            if px[x, y] > 128:
                if x > best[0]:
                    best = (x, y)
                break
    return best[0] - w / 2, best[1] - h


@lru_cache(None)
def intel_card(k2018, k2012):
    """BOSS INTEL: the first look, 2012 vs 2018 (Ladders), bars grown to k/10."""
    w, h = 640, 330
    img = Image.new("RGBA", (w + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 10, w + 8, h + 10), radius=24, fill=(0, 0, 0, 70))
    d.rounded_rectangle((0, 0, w, h), radius=24, fill=WHITE, outline=INK, width=6)
    d.rounded_rectangle((0, 0, w, 84), radius=24, fill=RED, outline=INK, width=6)
    d.rectangle((3, 60, w - 3, 84), fill=WHITE)
    d.line((3, 84, w - 3, 84), fill=INK, width=6)
    d.text((30, 42), "BOSS INTEL · FIRST LOOK", font=font(32), fill=WHITE, anchor="lm")
    full = w - 330
    for i, (year, sec, k) in enumerate((("2012", 6.0, k2012), ("2018", 7.4, k2018))):
        y = 140 + i * 100
        d.text((30, y + 22), year, font=font(40), fill=INK, anchor="lm")
        d.rounded_rectangle((150, y, 150 + full, y + 44), radius=12, fill=PAPER)
        if k:
            d.rounded_rectangle((150, y, 150 + full * sec / 7.4 * k / 10, y + 44), radius=12, fill=RED if i else GRAY)
        if k >= 10:
            d.text((150 + full * sec / 7.4 + 16, y + 22), f"{sec:g} S", font=font(36), fill=INK, anchor="lm")
    return img


@lru_cache(None)
def pill_x(text, color=RED):
    """A pill with a red cross over it (a wrong label)."""
    p = tag_pill(text, color, 34).copy()
    d = ImageDraw.Draw(p)
    x_mark(d, p.width - 34, p.height / 2, 26, WHITE, 7)
    return p


@lru_cache(None)
def mini_boss(state):
    """A small boss for the 'every posting is a new fight' grid: 0 alive, 1 cleared (dimmed, green tick)."""
    b = boss(120, 6, False).copy()
    img = Image.new("RGBA", (b.width, b.height + 30), (0, 0, 0, 0))
    img.alpha_composite(b, (0, 0))
    d = ImageDraw.Draw(img)
    cx = img.width / 2
    d.rounded_rectangle((cx - 60, b.height + 4, cx + 60, b.height + 20), radius=6, fill=INK)
    if state == 0:
        d.rounded_rectangle((cx - 56, b.height + 7, cx + 56, b.height + 17), radius=5, fill=RED)
        return img
    img = faded(img, 0.35)
    d = ImageDraw.Draw(img)
    d.ellipse((cx - 40, 30, cx + 40, 110), fill=GREEN, outline=WHITE, width=5)
    check_mark(d, cx, 70, 44, WHITE, 9)
    return img


@lru_cache(None)
def gold_flood():
    """A warm gold glow for the victory (alpha-composited over the arena)."""
    import numpy as np
    r = np.clip(1 - np.hypot(*np.meshgrid((np.arange(W) - W / 2) / 900, (np.arange(H) - 480) / 700)), 0, 1) ** 1.3
    a = np.zeros((H, W, 4), np.uint8)
    a[..., 0], a[..., 1], a[..., 2] = 255, 200, 80
    a[..., 3] = (r * 170).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


@lru_cache(None)
def loot_img():
    """The reward: the finished resume, glowing gold."""
    return outer_glow(scaled(resume(R5)[0], 0.5), GOLD, 30, 1.0)


@lru_cache(None)
def boss2_teaser(h=520):
    """Boss 2's silhouette: an interviewer's chair, its back turned, two red eyes glowing over it."""
    w = int(h * 0.8)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w / 2
    d.rounded_rectangle((cx - w * 0.36, h * 0.05, cx + w * 0.36, h * 0.58), radius=int(w * 0.16), fill=(10, 13, 24))
    d.rounded_rectangle((cx - w * 0.42, h * 0.56, cx + w * 0.42, h * 0.66), radius=18, fill=(10, 13, 24))
    d.rectangle((cx - 12, h * 0.66, cx + 12, h * 0.85), fill=(10, 13, 24))
    for k in range(5):
        a = math.pi * (0.15 + 0.175 * k)
        d.line((cx, h * 0.86, cx + w * 0.4 * math.cos(a), h * 0.86 + h * 0.08 * math.sin(a)), fill=(10, 13, 24), width=18)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for ex in (-1, 1):
        g.polygon([(cx + ex * w * 0.05, h * 0.22), (cx + ex * w * 0.24, h * 0.16), (cx + ex * w * 0.2, h * 0.27),
                   (cx + ex * w * 0.06, h * 0.28)], fill=RED + (255,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(9)))
    img.alpha_composite(glow)
    return outer_glow(img, RED, 30, 0.7)


# ---------- the scene base ----------

class Scene:
    clip = ""
    gap = 0.6
    whip_in = True
    whip_out = True
    highlights = ()
    subs = ()
    arena_keys = ((0.0, 1.0),)    # (time, level): the arena fades to each level over 0.5 s
    hp0 = None                    # the boss's HP when the section starts (None: no HP bar)
    done0 = ()                    # moves already landed
    move = None                   # the move being taught (tracker highlight)
    tracker = True

    def __init__(self):
        self.w = Words(AUDIO / f"{self.clip}.words.json")
        self.dur = probe_duration(AUDIO / f"{self.clip}.mp3")
        self.span = self.dur + self.gap
        self.cues, self.sources, self.hits, self.ticks, self.videos = [], [], [], [], []
        self.hp_override = []     # (t0, t1, hp): show this HP instead (a fresh boss)
        self.tracker_in = None    # pop the tracker in at this time (None: always shown in the arena)
        self.captions = build_captions(self.w, self.highlights, self.subs)
        self.setup()

    # helpers
    def t(self, phrase, after=0.0):
        return self.w.t(phrase, after)

    def end(self, phrase, after=0.0):
        return self.w.end(phrase, after)

    def cue(self, t, kind, gain=1.0):
        self.cues.append((round(t, 3), kind, gain))
        return t

    def source(self, text, t0, t1):
        self.sources.append((text, t0, t1))

    def hit(self, t, dmg, color, xy=BOSS_XY, fx=True, beam=True):
        """A landed move at t: the beam from Hiro's hand, white flash, shake, impact, -dmg, the HP chip."""
        self.hits.append(dict(t=t, dmg=dmg, color=color, xy=xy, fx=fx, beam=beam))
        if beam:
            self.cue(t - 0.45, "charge", 0.8)
            self.cue(t - 0.2, "slash")
        self.cue(t, "hit")
        self.cue(t + 0.05, "glitch", 0.7)

    def tick(self, t, n):
        self.ticks.append((t, n))
        self.cue(t, "ding")

    def video(self, name, t0, t1, start=0.0, speed=1.0):
        self.videos.append((t0, t1, name, start, speed))

    def setup(self):
        pass

    def draw(self, f, t):
        pass

    def stills(self):
        return []

    # state
    def arena_level(self, t):
        lv = self.arena_keys[0][1]
        for tk, v in self.arena_keys[1:]:
            if t >= tk:
                lv = lv + (v - lv) * ease_io(prog(t, tk, 0.5))
        return lv

    def bg(self, t):
        return studio_arena(int(round(self.arena_level(t) * 20)))

    def hp(self, t):
        """(hp, chip) at t."""
        for t0, t1, v in self.hp_override:
            if t0 <= t < t1:
                return v, v
        hp = self.hp0 or 0
        chip = None
        for h in self.hits:
            if t >= h["t"]:
                hp -= h["dmg"]
                age = t - h["t"]
                if age < 1.0:
                    chip = hp + h["dmg"] * (1 - ease_io(prog(age, 0.3, 0.6)))
        return max(0, hp), (None if chip is None else int(chip))

    def done(self, t):
        return tuple(self.done0) + tuple(n for tt, n in self.ticks if t >= tt)

    def draw_hiro(self, f, t, name, x=HIRO_X, land=None, alpha=1.0, feet=FEET_Y):
        lit = self.arena_level(t) > 0.5
        put_char(f, f"{name}-blue" if name in ("stance", "strike", "exhausted", "victory", "shocked", "showing") else name,
                 x, t, feet_y=feet, lit=lit, land_t=land, alpha=alpha)

    def draw_boss(self, f, t, x, y, h=BOSS_H, alpha=1.0):
        bob = 14 * math.sin(t * 2.2)
        hurt = any(0 <= t - hh["t"] < 0.14 for hh in self.hits)
        kb = 0
        for hh in self.hits:
            age = t - hh["t"]
            if 0 <= age < 0.6:
                kb = 60 * (1 - ease(age / 0.6))
        dx = 0
        hp, _ = self.hp(t)
        if 0 < hp <= 20 and int(t * 15) % 9 == 0:
            dx = 16
        put(f, boss(int(h // 10 * 10), 10, hurt), x + kb + dx, y + bob, alpha=alpha)

    def boss_at(self, t, t_away, t_back, xy=BOSS_XY, h=BOSS_H, away=BOSS_AWAY):
        """Boss position easing from the fight spot to the corner (t_away) and back (t_back)."""
        k = ease_io(prog(t, t_away, 0.5)) * (1 - ease_io(prog(t, t_back, 0.5))) if t_away is not None else 0
        return lerp(xy[0], away[0], k), lerp(xy[1], away[1], k), lerp(h, away[2], k)

    # the frame
    def draw_fx(self, f, t):
        for h in self.hits:
            if not h["fx"]:
                continue
            age = t - h["t"]
            bx, by = h["xy"]
            if h["beam"] and -0.2 <= age < 0.08:  # the beam from Hiro's fingertip
                dx, dy = strike_tip()
                hx, hy = self.hiro_x_at(t) + dx, FEET_Y + dy
                k = ease(prog(age, -0.2, 0.18))
                ex, ey = lerp(hx, bx, k), lerp(hy, by, k)
                d = ImageDraw.Draw(f)
                for wdt, col in ((44, h["color"] + (90,)), (24, h["color"] + (220,)), (9, (255, 255, 255, 255))):
                    d.line((hx, hy, ex, ey), fill=col, width=wdt)
                d.ellipse((ex - 30, ey - 30, ex + 30, ey + 30), fill=(255, 255, 255, 230))
            if 0 <= age < 0.55:
                put(f, impact(h["color"], int(age / 0.55 * 20), 320, seed=int(h["t"] * 10) % 7), bx, by)
            if 0 <= age < 1.2:
                k = ease(prog(age, 0, 0.35))
                put(f, dmg_text(f"-{h['dmg']}", h["color"] if h["color"] != GOLD else GOLD_TEXT, 120), bx + 170,
                    by - 40 - 110 * ease(age / 1.2), s=1.6 - 0.6 * k, alpha=1 - prog(age, 0.85, 0.35))
        if any(-0.25 <= t - h["t"] < 0.3 and h["fx"] for h in self.hits):
            f.alpha_composite(focus_lines(int(t * 30) % 6, alpha=70))

    def hiro_x_at(self, t):
        return HIRO_X

    def hud(self, f, t):
        arena = self.arena_level(t) > 0.5 or self.in_video(t)
        if self.tracker and arena:
            k = 1.0 if self.tracker_in is None else ease_back(prog(t, self.tracker_in, 0.35))
            if k > 0.01 and (self.tracker_in is None or t >= self.tracker_in):
                cur = self.move if self.move not in self.done(t) else None
                img = move_tracker(self.done(t), cur, 5 not in self.done(t))
                if self.tracker_in is not None and t < self.tracker_in + 0.8:  # slots pop one by one
                    n = max(0, int((t - self.tracker_in) / 0.1))
                    img = img.crop((0, 0, min(img.width, 150 + n * 76), img.height))
                put_tl(f, img, 28, 24 - 140 * (1 - min(k, 1)))
        hp_shown = self.hp0 is not None and arena
        if hp_shown:
            hp, chip = self.hp(t)
            fl = any(0 <= t - h["t"] < 0.12 for h in self.hits) or self.hp_flash(t)
            put_tl(f, hp_bar(int(hp), chip, flash=fl), 860, 14)
        for text, t0, t1 in self.sources:
            if t0 <= t < t1:
                tag = source_tag(text)
                a = min(prog(t, t0, 0.25), 1 - prog(t, t1 - 0.25, 0.25))
                put_tl(f, tag, W - tag.width - 28, 160 if hp_shown else 30, alpha=a)
        for c in self.captions:
            if c["start"] <= t < c["end"]:
                k = ease(prog(t, c["start"], 0.08))
                put(f, caption_image(c["parts"]), 960, CAPTION_Y, s=0.9 + 0.1 * k)
                break

    def hp_flash(self, t):
        return False

    def in_video(self, t):
        return any(t0 <= t < t1 for t0, t1, *_ in self.videos)

    def frame(self, t):
        vid = next((v for v in self.videos if v[0] <= t < v[1]), None)
        if vid:
            t0, t1, name, start, speed = vid
            f = clip(name).frame(start + (t - t0), speed)
            self.draw_over_video(f, t, name)
        else:
            f = self.bg(t).copy()
            self.draw(f, t)
            self.draw_fx(f, t)
        dx, blur = 0, 0.0
        if self.whip_out and t > self.span - 0.28:
            k = ease_in(prog(t, self.span - 0.28, 0.28))
            dx, blur = -1920 * k, k
        elif self.whip_in and t < 0.25:
            k = 1 - ease(prog(t, 0, 0.25))
            dx, blur = 1920 * k, k
        if dx:
            moved = self.bg(t).copy()
            moved.alpha_composite(whip_blur(f, blur), (int(dx), 0))
            f = moved
        # hits: shake and flash (the HUD stays steady)
        for h in self.hits:
            sx, sy = shake(t, h["t"], 30 if h["fx"] else 18)
            if sx or sy:
                f = offset_frame(f, sx, sy, ARENA_FLOOR)
            age = t - h["t"]
            if 0 <= age < 0.14:
                f = flash(f, 0.75 * (1 - age / 0.14))
        f = self.post(f, t)
        self.hud(f, t)
        return f

    def draw_over_video(self, f, t, name):
        pass

    def post(self, f, t):
        return f


def stamp_at(f, t, t0, text, color, x, y, size=72, angle=-9):
    if t >= t0:
        k = ease(prog(t, t0, 0.12))
        put(f, stamp_image(text, color, size, angle), x, y, s=1.8 - 0.8 * k, alpha=k)


def pop(f, t, t0, img, x, y, dur=0.3, out_t=None, out_dy=0, out_dx=0):
    """Pop img in at t0 (ease_back); slide it away at out_t."""
    if t < t0 or img is None:
        return
    k = ease_back(prog(t, t0, dur))
    o = ease_in(prog(t, out_t, 0.35)) if out_t is not None else 0
    if o >= 1:
        return
    put(f, img, x + out_dx * o, y + out_dy * o, s=max(0.01, k), alpha=1 - o * 0.3)


def title_in(f, t, t0, label, title, t_out, x=1150, y=240, gold=False):
    """A move title card slammed in with focus lines, leaving at t_out."""
    if not (t0 <= t < t_out + 0.4):
        return
    if t < t0 + 0.5:
        f.alpha_composite(focus_lines(int(t * 30) % 6, GOLD if gold else (255, 255, 255), 90))
    k = ease(prog(t, t0, 0.18))
    o = ease_in(prog(t, t_out, 0.35))
    put(f, title_card(label, title), x, y - 420 * o, s=1.7 - 0.7 * k, alpha=k)


# ---------- 1. Hook ----------

class S01Hook(Scene):
    clip = "01_hook"
    whip_in = False
    gap = 0.7
    hp0 = 100
    highlights = (("seven seconds", "*"), ("first look", "^"), ("not a read", "~"), ("a scan", "*"),
                  ("first boss", "*"), ("seven-second scan", "*"), ("we beat it", "+"), ("five moves", "^"),
                  ("health bar", "*"), ("finishing move", "^"), ("one line", "^"), ("top of your page", "^"))
    subs = (("seven seconds", ("7", "SECONDS")), ("seven-second scan", ("7-SECOND", "SCAN")), ("five moves", ("5", "MOVES")))

    def setup(self):
        self.t_in = self.t("in one")
        self.t_look = self.t("first look")
        self.t_res = self.t("resume")
        self.t_read = self.t("that's not")
        self.t_scan = self.t("scan", after=self.t("it's a"))
        self.t_v1 = self.t("this is the first")
        self.t_bossw = self.t("boss")
        self.t_name = self.t("seven-second scan")
        self.t_v2 = self.t("and today")
        self.t_five = self.t("five moves")
        self.t_code = self.t("takes a chunk")
        self.t_bar = self.t("health bar")
        self.t_fin = self.t("finishing move")
        self.t_line = self.t("one line")
        self.t_top = self.t("top of your page")
        self.video("v1", self.t_v1 - 0.1, self.t_v2 - 0.05)
        self.video("v2", self.t_v2 - 0.05, self.t_code)
        self.tracker_in = self.t_five
        self.hp_override = [(0, self.t_name, 0)]
        self.source("Ladders eye-tracking study, 2018", self.t_in, self.t_v1 - 0.2)
        self.cue(0.0, "boss")
        self.cue(0.0, "hit", 0.8)
        for k in range(1, 8):
            self.cue(k * 1.0, "tick", 0.8)
        self.cue(self.t_in, "whoosh")
        self.cue(self.t_look - 0.3, "whoosh")
        self.cue(self.t_read, "rise", 0.6)
        self.cue(self.t_scan, "stamp")
        self.cue(self.t_v1, "boss")
        self.cue(self.t_bossw, "stamp")
        self.cue(self.t_name, "rise")
        self.cue(self.t_v2, "whoosh")
        for i in range(5):
            self.cue(self.t_five + 0.1 * i, "pop", 0.6)
        self.cue(self.t_code, "whoosh")
        self.cue(self.t_bar, "glitch")
        self.cue(self.t_fin, "levelup", 0.7)
        self.cue(self.t_line, "whoosh")
        self.cue(self.t_top, "rise", 0.6)

    def draw_over_video(self, f, t, name):
        if name == "v1":
            if t >= self.t_bossw:
                k = ease(prog(t, self.t_bossw, 0.16))
                put(f, title_card("BOSS 1", "THE 7-SECOND SCAN"), 960, 800, s=1.7 - 0.7 * k, alpha=k)

    def hp(self, t):
        if t < self.t_name:
            return 0, None
        if t < self.t_name + 1.0:
            return int(100 * ease(prog(t, self.t_name, 1.0))), None
        return 100, None

    def hud(self, f, t):
        if t < self.t_v1 - 0.1:  # no HP bar or tracker during the countdown
            saved = self.hp0
            self.hp0 = None
            super().hud(f, t)
            self.hp0 = saved
            return
        if self.t_v1 - 0.1 <= t < self.t_v2 - 0.05:  # the HP bar fills under the boss reveal
            saved = self.tracker
            self.tracker = False
            super().hud(f, t)
            self.tracker = saved
            return
        super().hud(f, t)

    def hp_flash(self, t):
        return self.t_bar <= t < self.t_bar + 0.8 and int(t * 8) % 2 == 0

    def draw(self, f, t):
        # the countdown ring: 7 → 0 over the first seven seconds
        if t < self.t_look + 0.3:
            n = max(0, 7 - int(t))
            mv = ease_io(prog(t, self.t_in, 0.6))
            cx, cy, s = lerp(960, 1360, mv), lerp(470, 470, mv), lerp(1.0, 0.75, mv)
            out = ease_in(prog(t, self.t_look - 0.2, 0.4))
            d = ImageDraw.Draw(f)
            r = 230 * s
            frac = clamp(t / 7)
            cy2 = cy - 900 * out
            d.ellipse((cx - r, cy2 - r, cx + r, cy2 + r), outline=(60, 74, 110), width=int(26 * s))
            if frac < 1:
                d.arc((cx - r, cy2 - r, cx + r, cy2 + r), -90 + 360 * frac, 270, fill=RED, width=int(26 * s))
            sl = ease(prog(t % 1.0 if t < 7 else 1, 0, 0.15))
            put(f, big_text(str(n), 300, WHITE, INK, 12), cx, cy2, s=s * (1.35 - 0.35 * sl))
            if t < 0.12:
                f.alpha_composite(focus_lines(int(t * 30), RED, 120))
        if self.t_in <= t < self.t_v1:
            self.draw_hiro(f, t, "shocked", x=lerp(-300, 520, ease(prog(t, self.t_in, 0.4))), land=self.t_in + 0.4)
        if self.t_look - 0.3 <= t < self.t_v1:
            k = ease(prog(t, self.t_look - 0.3, 0.45))
            res = resume(R0)[0]
            put(f, res, lerp(2300, 1250, k), 540, s=0.82, rot=lerp(-12, 0, k))
            p = prog(t, self.t_read + 0.2, 0.7)
            p2 = prog(t, self.t_read + 0.95, 0.5)
            if t >= self.t_read + 0.2 and p2 < 1:  # the scan line sweeps the page (twice)
                y = 540 - 330 + 660 * (p if p < 1 else p2)
                d = ImageDraw.Draw(f)
                d.rectangle((1250 - 250, y - 6, 1250 + 250, y + 6), fill=RED + (230,))
                d.rectangle((1250 - 250, y - 40, 1250 + 250, y + 40), fill=RED + (50,))
            stamp_at(f, t, self.t_scan, "SCANNED", RED, 1250, 520, 96, -10)
        if t >= self.t_code:
            self.draw_hiro(f, t, "stance", land=self.t_code + 0.05)
            bx = lerp(2200, BOSS_XY[0], ease(prog(t, self.t_code, 0.5)))
            out = ease_io(prog(t, self.t_line - 0.1, 0.5))
            self.draw_boss(f, t, bx + 700 * out, BOSS_XY[1])
            if self.t_fin <= t < self.t_line:
                k = ease_back(prog(t, self.t_fin, 0.35))
                put(f, title_card("MOVE 5", "FINISHER ?"), 1050, 300, s=k)
                sparkles(f, t, 1050, 300, 330)
            if t >= self.t_line - 0.1:
                k = ease(prog(t, self.t_line - 0.1, 0.45))
                pulse = int(t * 3) % 2 == 0
                res = resume(R0, glow_top=pulse)[0]
                put(f, res, lerp(2300, RES_XY[0], k), RES_XY[1], s=RES_S)

    def post(self, f, t):
        if t >= self.t_top:  # zoom toward the top of the page
            z = 1 + 0.7 * ease_io(prog(t, self.t_top, 0.9))
            return camera(f, z, RES_XY[0], RES_XY[1] - 300)
        return f

    def stills(self):
        return [0.3, 3.0, self.t_scan + 0.3, self.t_bossw + 0.5, self.t_name + 0.9, self.t_five + 0.9, self.t_fin + 0.6,
                self.t_line + 0.6, self.span - 0.4]


# ---------- 2. Know your enemy ----------

class S02Enemy(Scene):
    clip = "02_know-your-enemy"
    hp0 = 100
    highlights = (("know your enemy", "*"), ("seven point four seconds", "*"), ("about six", "~"), ("real lesson", "^"),
                  ("held their attention", "^"), ("simple layouts", "+"), ("clear sections", "+"), ("bold titles", "+"),
                  ("bulleted wins", "+"), ("did well", "+"), ("cluttered layouts", "*"), ("no white space", "*"),
                  ("multiple columns", "*"), ("long sentences", "*"), ("didn't", "*"), ("isn't reading", "~"),
                  ("skimming", "*"), ("easier to skim", "+"))
    subs = (("seven point four seconds", ("7.4", "", "", "SECONDS")), ("twenty eighteen", ("2018", "")),
            ("twenty twelve", ("2012", "")), ("about six", ("ABOUT", "6")))

    def setup(self):
        self.t_lad = self.t("ladders ran")
        self.t_74 = self.t("seven point four")
        self.t_6 = self.t("six")
        self.t_but = self.t("but the time")
        self.T_w = [self.t(p) for p in ("simple layouts", "clear sections", "bold titles", "bulleted wins")]
        self.t_w0 = self.t("resumes with simple") - 0.2
        self.t_r0 = self.t("resumes with cluttered") - 0.2
        self.T_r = [self.t(p) for p in ("cluttered layouts", "no white space", "multiple columns", "long sentences")]
        self.t_skim0 = self.t("so the boss")
        self.t_skim = self.t("skimming")
        self.t_every = self.t("and every move")
        self.source("Ladders eye-tracking study, 2018 (via HR Dive)", self.t_lad, self.t_skim0)
        self.cue(0.05, "whoosh")
        self.cue(0.9, "alarm", 0.6)
        self.cue(self.t_lad - 0.2, "pop")
        self.cue(self.t_74, "tick")
        self.cue(self.t_6, "tick")
        self.cue(self.t_but, "whoosh", 0.6)
        self.cue(self.t_w0, "pop")
        self.cue(self.t_r0, "pop")
        for tt in self.T_w:
            self.cue(tt, "ding", 0.5)
        for tt in self.T_r:
            self.cue(tt, "error", 0.6)
        self.cue(self.t_skim0 - 0.2, "whoosh")
        self.cue(self.t_skim0 + 0.3, "rise", 0.6)
        self.cue(self.t_skim, "stamp")
        self.cue(self.t_every, "pop")

    def draw(self, f, t):
        name = "shocked" if t < self.t_every else "stance"
        self.draw_hiro(f, t, name, x=lerp(-300, 360, ease(prog(t, 0.05, 0.4))), land=self.t_every if name == "stance" else 0.45)
        bx, by, bh = BOSS_AWAY
        self.draw_boss(f, t, bx, by, bh)
        if t >= self.t_lad - 0.2 and t < self.t_but + 0.5:
            card = intel_card(int(10 * ease(prog(t, self.t_74, 0.5))), int(10 * ease(prog(t, self.t_6, 0.5))))
            pop(f, t, self.t_lad - 0.2, card, 1040, 520, out_t=self.t_but, out_dy=900)
        if self.t_w0 <= t < self.t_skim0:
            o = ease_in(prog(t, self.t_skim0 - 0.4, 0.35))
            nw = sum(1 for tt in self.T_w if t >= tt)
            lines = ("+SIMPLE LAYOUT+", "+CLEAR SECTIONS+", "+BOLD TITLES+", "+BULLETED WINS+")[:max(nw, 0)] or (" ",)
            card = text_card(lines, 34, header="IT'S WEAK TO", header_color=GREEN_TEXT, min_w=380)
            k = ease_back(prog(t, self.t_w0, 0.3))
            put_tl(f, scaled(card, max(0.01, k)), 640, 300 + 900 * o)
            if t >= self.t_r0:
                nr = sum(1 for tt in self.T_r if t >= tt)
                lines = ("*CLUTTER*", "*NO WHITE SPACE*", "*COLUMNS*", "*LONG SENTENCES*")[:max(nr, 0)] or (" ",)
                card = text_card(lines, 34, header="IT RESISTS", header_color=RED, min_w=380)
                k = ease_back(prog(t, self.t_r0, 0.3))
                put_tl(f, scaled(card, max(0.01, k)), 1060, 300 + 900 * o)
        if t >= self.t_skim0 - 0.2:
            k = ease(prog(t, self.t_skim0 - 0.2, 0.45))
            cx = lerp(2300, 1060, k)
            res = resume(R0)[0]
            put(f, res, cx, RES_XY[1], s=RES_S)
            p = prog(t, self.t_skim0 + 0.3, 4.5)
            if p > 0:
                heat = heat_overlay(int(20 * p))
                put(f, heat, cx, RES_XY[1], s=RES_S, alpha=0.85)
                path = scan_path()
                i = min(len(path) - 1, int(len(path) * p))
                px, py = res_point(*path[i], cx=cx)
                d = ImageDraw.Draw(f)
                ex, ey = bx - 40, by - 10
                d.polygon([(ex, ey - 8), (ex, ey + 8), (px, py + 22), (px, py - 22)], fill=RED + (70,))
                d.ellipse((px - 18, py - 18, px + 18, py + 18), fill=RED, outline=WHITE, width=4)
            put(f, tag_pill("ILLUSTRATION", MUTED, 24), cx - 200, 150, alpha=k)
            stamp_at(f, t, self.t_skim, "SKIMMING", RED, cx + 270, 780, 70, -8)

    def stills(self):
        return [self.t_6 + 0.8, self.T_w[-1] + 0.5, self.T_r[-1] + 0.5, self.t_skim + 0.6, self.span - 0.5]


# ---------- move sections ----------

class MoveScene(Scene):
    """A move: title card, the teaching beats with the boss in the corner, then the hit."""
    hit_color = GREEN

    def setup_move(self, label, title, t_title_out, t_back, t_hit, dmg=20, t_away=None, t_title=0.0):
        self.t_title_out = t_title_out
        self.label, self.title = label, title
        self.t_away = t_title_out if t_away is None else t_away
        self.t_back, self.t_hit = t_back, t_hit
        self.cue(t_title, "charge", 0.6)
        self.cue(t_title + 0.05, "stamp")
        self.cue(self.t_away, "whoosh", 0.6)
        self.cue(t_back, "whoosh")
        self.cue(t_back + 0.1, "boss", 0.5)
        self.hit(t_hit, dmg, self.hit_color)
        self.tick(t_hit + 0.35, self.move)

    def hiro_x_at(self, t):
        a = ease(prog(t, self.t_hit - 0.45, 0.25))
        b = ease_io(prog(t, self.t_hit + 0.6, 0.5))
        return HIRO_X + 240 * a * (1 - b)

    def draw_fight(self, f, t, hiro_before="stance"):
        name = "strike" if self.t_hit - 0.45 <= t < self.t_hit + 0.9 else hiro_before
        self.draw_hiro(f, t, name, x=self.hiro_x_at(t), land=self.t_hit - 0.2 if name == "strike" else None)
        x, y, h = self.boss_at(t, self.t_away, self.t_back)
        self.draw_boss(f, t, x, y, h)

    def draw_title(self, f, t, gold=False):
        title_in(f, t, 0.0, self.label, self.title, self.t_title_out, gold=gold)


class S03Titles(MoveScene):
    clip = "03_move1-title-strike"
    hp0, done0, move = 100, (), 1
    gap = 1.3
    hit_color = GREEN
    highlights = (("title strike", "+"), ("job titles", "^"), ("impossible to miss", "+"), ("own line", "+"),
                  ("in bold", "+"), ("plain title", "+"), ("customer happiness ninja", "*"),
                  ("customer support specialist", "+"), ("bold every title", "+"), ("first hit", "+"))

    def setup(self):
        self.t_study = self.t("in that study")
        self.t_titles = self.t("job titles")
        self.t_bold = self.t("in bold")
        self.t_above = self.t("above the company")
        self.t_plain = self.t("plain title")
        self.t_ninja0 = self.t("if your company")
        self.t_ninja = self.t("ninja")
        self.t_write = self.t("write")
        self.t_spec = self.t("specialist")
        self.t_every = self.t("bold every title")
        self.setup_move("MOVE 1", "TITLE STRIKE", self.t_study, self.t_every + 0.2, self.t("hit", after=self.t_every))
        self.cue(self.t_study, "whoosh")
        self.cue(self.t_titles, "tick")
        self.cue(self.t_bold, "pop")
        self.cue(self.t_bold + 0.5, "pop")
        self.cue(self.t_ninja0, "whoosh")
        self.cue(self.t_ninja0 + 0.15, "pop")
        self.cue(self.t_ninja + 0.3, "stamp")
        self.cue(self.t_write, "pop")
        self.cue(self.t_spec + 0.3, "stamp")

    def draw(self, f, t):
        self.draw_fight(f, t)
        self.draw_title(f, t)
        if self.t_study <= t < self.t_ninja0 + 0.4:
            k = ease(prog(t, self.t_study, 0.45))
            o = ease_in(prog(t, self.t_ninja0, 0.4))
            bold = 0 if t < self.t_bold else 1 if t < self.t_bold + 0.5 else 2
            res, lay = resume(R0, bold=bold)
            cx = lerp(2300, RES_XY[0], k) - 1500 * o
            put(f, res, cx, RES_XY[1], s=RES_S)
            if self.t_titles <= t < self.t_bold + 1.2:  # where the eyes go: the title rows
                d = ImageDraw.Draw(f)
                for j in range(2):
                    yb = lay[f"job{j}"]
                    x0, y0 = res_point(230, yb - (50 if j < bold else 26), cx=cx)
                    x1, y1 = res_point(RES_W - 30, yb + 2, cx=cx)
                    pulse = 4 * math.sin(t * 10)
                    d.rounded_rectangle((x0 - 8 - pulse, y0 - 6 - pulse, x1 + 8 + pulse, y1 + 6 + pulse), radius=10,
                                        outline=GOLD, width=6)
        if self.t_ninja0 <= t < self.t_every + 0.3:
            o = ease_in(prog(t, self.t_every, 0.3))
            a = text_card(("*CUSTOMER HAPPINESS NINJA*",), 46, header="YOUR COMPANY CALLED IT", header_color=RED)
            pop(f, t, self.t_ninja0 + 0.15, a, 1100, 380, out_t=self.t_every, out_dy=900)
            stamp_at(f, t, self.t_ninja + 0.3, "NOBODY SEARCHES THIS", RED, 1150, 505, 40, -4) if o < 1 else None
            b = text_card(("+CUSTOMER SUPPORT SPECIALIST+",), 46, header="WRITE WHAT PEOPLE SEARCH", header_color=GREEN_TEXT)
            pop(f, t, self.t_write, b, 1100, 640, out_t=self.t_every, out_dy=900)
            if t >= self.t_spec + 0.3 and o < 1:
                k = ease_back(prog(t, self.t_spec + 0.3, 0.3))
                d = ImageDraw.Draw(f)
                cxk, cyk = 1100 + b.width / 2 - 10, 600
                d.ellipse((cxk - 40 * k, cyk - 40 * k, cxk + 40 * k, cyk + 40 * k), fill=GREEN, outline=WHITE, width=5)
                if k > 0.5:
                    check_mark(d, cxk, cyk, 44, WHITE, 9)

    def stills(self):
        return [0.25, self.t_titles + 0.5, self.t_bold + 0.8, self.t_ninja + 0.6, self.t_spec + 0.6, self.t_hit - 0.1,
                self.t_hit + 0.05, self.t_hit + 0.4, self.span - 0.5]


class S04Clutter(MoveScene):
    clip = "04_move2-clear-the-clutter"
    hp0, done0, move = 80, (1,), 2
    gap = 1.3
    hit_color = BLUE
    highlights = (("clear the clutter", "+"), ("cluttered layouts", "*"), ("multiple columns", "*"), ("did worse", "*"),
                  ("one column", "+"), ("skill bars", "*"), ("the icons", "*"), ("decorations", "*"),
                  ("leave space", "+"), ("clear path", "+"), ("look great", "^"), ("lose the scan", "*"), ("hit two", "+"))

    def setup(self):
        self.t_clut = self.t("cluttered layouts")
        self.t_one = self.t("one column")
        self.t_bars = self.t("skill bars")
        self.t_icons = self.t("icons")
        self.t_dec = self.t("decorations")
        self.t_space = self.t("leave space")
        self.t_path = self.t("clear path")
        self.t_fancy = self.t("a fancy template")
        self.t_great = self.t("great")
        self.t_lose = self.t("lose the scan")
        self.t_hitw = self.t("hit two")
        self.setup_move("MOVE 2", "CLEAR THE CLUTTER", self.t_clut - 0.2, self.t_hitw - 0.7, self.t("two", after=self.t_hitw))
        self.cue(self.t_clut, "alarm", 0.6)
        self.cue(self.t_clut + 0.6, "stamp")
        for tt in (self.t_bars, self.t_icons, self.t_dec):
            self.cue(tt, "burst")
        self.cue(self.t_dec + 0.7, "whoosh")
        self.cue(self.t_space, "rise", 0.5)
        self.cue(self.t_fancy, "pop")
        self.cue(self.t_great, "stamp")
        self.cue(self.t_lose, "stamp")
        import random
        rnd = random.Random(4)
        self.debris = []
        for kind, t0 in (("bar", self.t_bars), ("icon", self.t_icons), ("star", self.t_dec)):
            for i in range(10 if kind != "icon" else 6):
                x, y = res_point(rnd.uniform(30, 200), rnd.uniform(260, 700) if kind != "icon" else 760)
                self.debris.append((kind, t0 + rnd.uniform(0, 0.25), x, y, rnd.uniform(-700, -200), rnd.uniform(-900, -400),
                                    rnd.uniform(-400, 400), i))

    def state(self, t):
        if t < self.t_bars:
            return dict(R1)
        if t < self.t_dec + 0.7:
            return dict(R1, decor=False)
        gap = int(6 * ease_io(prog(t, self.t_space, 0.9)))
        return dict(R1, cols=1, decor=False, gap=gap, bold=3)

    def draw(self, f, t):
        self.draw_fight(f, t)
        self.draw_title(f, t)
        if self.t_clut - 0.4 <= t < self.t_fancy + 0.4:
            k = ease(prog(t, self.t_clut - 0.4, 0.45))
            o = ease_in(prog(t, self.t_fancy, 0.4))
            st = self.state(t)
            res, lay = resume(R0, **st)
            cx = lerp(2300, RES_XY[0], k) - 1500 * o
            # the crossfade into one column
            if self.t_dec + 0.7 <= t < self.t_dec + 1.0:
                prev = resume(R1, decor=False)[0]
                a = prog(t, self.t_dec + 0.7, 0.3)
                put(f, prev, cx, RES_XY[1], s=RES_S, alpha=1 - a)
                put(f, res, cx, RES_XY[1], s=RES_S, alpha=a)
            else:
                put(f, res, cx, RES_XY[1], s=RES_S)
            if self.t_clut <= t < self.t_bars and "sidebar" in lay:
                x0, y0 = res_point(*lay["sidebar"][:2], cx=cx)
                x1, y1 = res_point(*lay["sidebar"][2:], cx=cx)
                pulse = 5 * math.sin(t * 9)
                ImageDraw.Draw(f).rounded_rectangle((x0 - pulse, y0 - pulse, x1 + pulse, y1 + pulse), radius=12,
                                                    outline=RED, width=7)
            if self.t_clut + 0.6 <= t < self.t_bars:
                stamp_at(f, t, self.t_clut + 0.6, "CLUTTER", RED, cx - 120, 330, 76)
            if self.t_space <= t < self.t_path + 1.0:
                put(f, tag_pill("WHITE SPACE = A PATH FOR THE EYE", GREEN, 30), cx, 880, s=ease_back(prog(t, self.t_space, 0.3)))
        # the decorations fly off
        d = ImageDraw.Draw(f)
        for kind, t0, x, y, vx, vy, vr, i in self.debris:
            age = t - t0
            if not (0 <= age < 1.4):
                continue
            px, py = x + vx * age, y + vy * age + 1400 * age * age
            rot = vr * age
            if kind == "bar":
                pts = [(-60, -8), (60, -8), (60, 8), (-60, 8)]
                col = BLUE
            elif kind == "icon":
                r = 20
                d.ellipse((px - r, py - r, px + r, py + r), fill=[BLUE, GREEN, RED, PURPLE][i % 4], outline=INK, width=3)
                continue
            else:
                pts = [((16 if k % 2 == 0 else 7) * math.cos(-math.pi / 2 + k * math.pi / 5),
                        (16 if k % 2 == 0 else 7) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
                col = GOLD
            ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            d.polygon([(px + a * ca - b * sa, py + a * sa + b * ca) for a, b in pts], fill=col, outline=INK)
        if self.t_fancy <= t < self.t_back + 0.3:
            o = ease_in(prog(t, self.t_back - 0.2, 0.35))
            k = ease_back(prog(t, self.t_fancy, 0.35))
            put(f, resume(R0)[0], 1150, 540 + 900 * o, s=0.55 * k, rot=4)
            if o < 1:
                stamp_at(f, t, self.t_great, "LOOKS GREAT", GOLD_TEXT, 1150, 330, 64, -8)
                stamp_at(f, t, self.t_lose, "LOSES THE SCAN", RED, 1150, 720, 64, -6)

    def stills(self):
        return [self.t_clut + 0.8, self.t_bars + 0.3, self.t_dec + 0.4, self.t_path + 0.3, self.t_lose + 0.4,
                self.t_hit + 0.08, self.span - 0.5]


class S05Signposts(MoveScene):
    clip = "05_move3-signposts"
    hp0, done0, move = 60, (1, 2), 3
    gap = 1.0
    hit_color = GOLD
    highlights = (("signposts", "^"), ("section headers", "*"), ("experience", "+"), ("education", "+"), ("skills", "+"),
                  ("my journey", "*"), ("what i bring", "*"), ("new grad", "^"), ("land on it instantly", "+"),
                  ("hit three", "+"), ("forty percent", "*"))
    subs = (("forty percent", ("40%", "")),)

    def setup(self):
        self.t_lack = self.t("a lack of")
        self.T_h = [self.t("experience"), self.t("education"), self.t("skills")]
        self.t_j = self.t("my journey")
        self.t_b = self.t("what i bring")
        self.t_order = self.t("keep the order")
        self.t_grad = self.t("new grad")
        self.t_edu = self.t("education can lead")
        self.t_when = self.t("when the scan")
        self.t_land = self.t("land on it")
        self.t_hitw = self.t("hit three")
        self.t_forty = self.t("forty percent")
        self.setup_move("MOVE 3", "SIGNPOSTS", self.t_lack - 0.2, self.t_hitw - 0.7, self.t("three", after=self.t_hitw))
        self.cue(self.t_lack, "alarm", 0.5)
        for tt in self.T_h:
            self.cue(tt, "pop")
        self.cue(self.t_j + 0.2, "error")
        self.cue(self.t_b + 0.2, "error")
        self.cue(self.t_grad, "pop")
        self.cue(self.t_edu, "whoosh")
        self.cue(self.t_edu + 1.6, "whoosh", 0.5)
        self.cue(self.t_when, "rise", 0.5)
        self.cue(self.t_land, "ding")
        self.cue(self.t_forty, "stamp")

    def state(self, t):
        st = dict(R2, headers=1 if t >= self.T_h[2] + 0.5 else 0)
        if self.t_edu <= t < self.t_edu + 1.6:
            st["edu_first"] = True
        return st

    def draw(self, f, t):
        self.draw_fight(f, t)
        self.draw_title(f, t)
        if self.t_lack - 0.4 <= t < self.t_back + 0.4:
            k = ease(prog(t, self.t_lack - 0.4, 0.45))
            o = ease_in(prog(t, self.t_back - 0.3, 0.4))
            res, lay = resume(R0, **self.state(t))
            cx = lerp(2300, RES_XY[0], k) - 1500 * o
            put(f, res, cx, RES_XY[1], s=RES_S)
            d = ImageDraw.Draw(f)
            if self.t_lack <= t < self.T_h[0]:
                for key in ("EXPERIENCE", "EDUCATION", "SKILLS"):
                    x0, y0 = res_point(26, lay[key] - 16, cx=cx)
                    x1, y1 = res_point(300, lay[key] + 16, cx=cx)
                    d.rounded_rectangle((x0, y0, x1, y1), radius=8, outline=RED, width=5)
            for key, tt in zip(("EXPERIENCE", "EDUCATION", "SKILLS"), self.T_h):  # gold signposts
                if tt <= t < self.T_h[2] + 0.9:
                    kk = ease_back(prog(t, tt, 0.3))
                    x, y = res_point(10, lay[key], cx=cx)
                    tab = banner_image(key, 30, INK, GOLD)
                    put(f, tab, x - tab.width / 2 + 40, y, s=kk)
            if self.t_when <= t < self.t_land + 1.2:  # the scan locks onto EXPERIENCE
                key = "EXPERIENCE"
                px, py = res_point(120, lay[key], cx=cx)
                p = ease_io(prog(t, self.t_when, self.t_land - self.t_when))
                bx, by, _ = self.boss_at(t, self.t_away, self.t_back)
                dx_, dy_ = lerp(cx, px, p), lerp(RES_XY[1] + 300, py, p)
                d.polygon([(bx - 40, by - 8), (bx - 40, by + 8), (dx_, dy_ + 20), (dx_, dy_ - 20)], fill=RED + (70,))
                d.ellipse((dx_ - 16, dy_ - 16, dx_ + 16, dy_ + 16), fill=RED, outline=WHITE, width=4)
                if t >= self.t_land:
                    kk = ease_back(prog(t, self.t_land, 0.3))
                    r = 70 * kk
                    d.ellipse((px - r, py - r * 0.6, px + r, py + r * 0.6), outline=GREEN, width=8)
                    put(f, tag_pill("FOUND IT", GREEN, 32), px + 150, py - 60, s=kk)
        pop(f, t, self.t_j + 0.2, pill_x("MY JOURNEY"), 1640, 520, out_t=self.t_order)
        pop(f, t, self.t_b + 0.2, pill_x("WHAT I BRING"), 1640, 620, out_t=self.t_order)
        if self.t_grad <= t < self.t_when:
            pop(f, t, self.t_grad, card_image(1, outline=GOLD, face="newgrad"), 1660, 560, out_t=self.t_when - 0.4, out_dx=600)
        if t >= self.t_forty:
            k = ease_back(prog(t, self.t_forty, 0.3))
            put(f, dmg_text("40% LEFT", RED, 90), 1380, 210, s=k, alpha=1 - prog(t, self.t_forty + 1.4, 0.4))

    def hp_flash(self, t):
        return self.t_forty <= t < self.t_forty + 0.9 and int(t * 8) % 2 == 0

    def stills(self):
        return [self.t_lack + 0.5, self.T_h[2] + 0.3, self.t_b + 0.5, self.t_edu + 0.5, self.t_land + 0.4, self.t_hit + 0.05,
                self.t_forty + 0.4]


# ---------- 6. Product plug ----------

class S06Plug(Scene):
    clip = "06_product-plug"
    hp0, done0 = 40, (1, 2, 3)
    gap = 0.6
    whip_out = True
    highlights = (("the catch", "*"), ("do once", "+"), ("every job", "*"), ("skills lead", "^"), ("go first", "^"),
                  ("match the posting", "^"), ("every single day", "*"), ("the grind", "*"), ("landed by", "+"),
                  ("finds jobs that fit you", "+"), ("tailors your resume", "+"), ("applies for you", "+"),
                  ("learn the moves", "^"), ("does the grind", "+"), ("join the waitlist", "+"), ("in our bio", "+"))
    subs = (("landed by", ("LANDEDBY", "")),)

    def setup(self):
        self.t_once = self.t("you do once")
        self.t_every = self.t("every job")
        self.T_which = [self.t("which skills"), self.t("which wins"), self.t("which words")]
        self.t_doing = self.t("doing that")
        self.t_grind = self.t("the grind")
        self.t_build = self.t("so we're building")
        self.t_lb = self.t("landed by")
        self.T_steps = [self.t("finds jobs"), self.t("tailors"), self.t("applies")]
        self.t_learn = self.t("you learn")
        self.t_open = self.t("it's not open")
        self.t_wait = self.t("join the waitlist")
        self.t_link = self.t("the link is in")
        self.arena_keys = ((0.0, 1.0), (self.t_build, 0.0))
        self.hp_override = [(self.t_every, 99, 100)]
        self.grid = [(1180 + 150 * (i % 4), 470 + 140 * (i // 4)) for i in range(12)]
        self.cue(0.1, "whoosh", 0.5)
        self.cue(self.t_once, "ding")
        self.cue(self.t_every, "boss")
        self.cue(self.t_every + 0.1, "rise")
        for tt in self.T_which:
            self.cue(tt, "pop")
        for i in range(12):
            self.cue(self.t_doing + i * 0.18, "pop", 0.45)
        self.cue(self.t_grind, "stamp")
        self.cue(self.t_build, "whoosh")
        self.cue(self.t_lb, "click")
        self.cue(self.t_lb + 0.05, "levelup", 0.8)
        for tt in self.T_steps:
            self.cue(tt, "ding")
        for i in range(12):
            self.cue(self.clear_t(i), "tick", 0.5)
        self.cue(self.t_wait, "pop")

    def clear_t(self, i):
        return lerp(self.T_steps[0] + 0.3, self.T_steps[2] + 0.6, i / 11)

    def draw(self, f, t):
        studio = t >= self.t_build + 0.3
        name = "exhausted" if self.t_grind - 0.3 <= t < self.t_learn else "stance"
        hx = lerp(HIRO_X, 300, ease_io(prog(t, self.t_build, 0.5)))
        self.draw_hiro(f, t, name, x=hx, land=self.t_learn if name == "stance" and t > self.t_learn else None)
        # the one boss becomes a fresh one, then twelve
        if t < self.t_doing:
            self.draw_boss(f, t, BOSS_XY[0], BOSS_XY[1])
            if t >= self.t_every:
                put(f, banner_image("NEW POSTING = NEW FIGHT", 40, WHITE, RED), BOSS_XY[0], 760,
                    s=ease_back(prog(t, self.t_every, 0.3)))
            for i, tt in enumerate(self.T_which):
                pop(f, t, tt, tag_pill(("WHICH SKILLS LEAD", "WHICH WINS GO FIRST", "WHICH WORDS MATCH")[i], GOLD, 32),
                    880, 300 + 90 * i, out_t=self.t_doing - 0.3, out_dx=-1400)
            pop(f, t, self.t_once, tag_pill("MOVES 1–3: DO ONCE", GREEN, 34), 880, 200, out_t=self.t_every)
        else:
            for i, (x, y) in enumerate(self.grid):
                t0 = self.t_doing + i * 0.18
                if t < t0:
                    continue
                state = 1 if t >= self.clear_t(i) else 0
                put(f, mini_boss(state), x, y + (3 * math.sin(t * 3 + i) if not state else 0), s=ease_back(prog(t, t0, 0.25)))
            if t < self.t_build + 0.3:
                put(f, counter_image(sum(1 for i in range(12) if t >= self.t_doing + i * 0.18), None, "POSTINGS TODAY", RED),
                    1410, 230, s=0.7)
            stamp_at(f, t, self.t_grind, "THE GRIND", RED, 1410, 600, 96, -10) if t < self.t_build + 0.3 else None
        if studio:
            put(f, toggle_image(t >= self.t_lb, "AUTO-TAILOR"), 1400, 250, s=ease_back(prog(t, self.t_build + 0.3, 0.35)))
            if self.t_lb <= t < self.t_lb + 0.5:
                put(f, burst(260), 1400, 250, alpha=1 - prog(t, self.t_lb + 0.2, 0.3), s=0.8 + 0.6 * prog(t, self.t_lb, 0.5))
            for i, (txt, tt) in enumerate(zip(("FIND JOBS THAT FIT", "TAILOR RESUME + COVER LETTER", "APPLY FOR YOU"), self.T_steps)):
                pop(f, t, tt, step_pill(txt, t >= tt + 0.4), 820, 420 + 110 * i)
            if t >= self.t_wait - 0.1:
                text = COMMENT_CTA if instagram() and t >= self.t_link else WAITLIST
                put(f, banner_image(text, 46 if text == WAITLIST else 40), 1150, 860,
                    s=ease_back(prog(t, self.t_wait - 0.1, 0.3)))

    def stills(self):
        return [self.t_once + 0.4, self.T_which[2] + 0.5, self.t_grind + 0.5, self.t_lb + 0.6, self.T_steps[2] + 0.8,
                self.t_wait + 0.6]


class S07Bullets(MoveScene):
    clip = "07_move4-bullets-that-land"
    hp0, done0, move = 40, (1, 2, 3), 4
    gap = 0.9
    hit_color = PURPLE
    highlights = (("back to the fight", "*"), ("bullets that land", "+"), ("long sentences", "*"),
                  ("bulleted accomplishments", "+"), ("one or two lines", "+"), ("what you did", "^"),
                  ("what changed", "+"), ("responsible for social media", "~"), ("two thousand to nine thousand", "+"),
                  ("real numbers", "+"), ("strongest bullet first", "^"), ("top one", "^"), ("hit four", "+"),
                  ("one move left", "*"))
    subs = (("two thousand to nine thousand", ("2,000", "", "TO", "9,000", "")),)

    def setup(self):
        self.arena_keys = ((0.0, 0.0), (0.05, 1.0))
        self.t_move = self.t("move four")
        self.t_long = self.t("long sentences")
        self.t_break = self.t("so break")
        self.t_bul = self.t("bullets", after=self.t_break)
        self.t_start = self.t("start each")
        self.t_resp = self.t("responsible")
        self.t_grew = self.t("grew")
        self.t_num = self.t("use real numbers")
        self.T_n = [self.t("people"), self.t("money"), self.t("time saved")]
        self.t_put = self.t("and put your")
        self.t_first = self.t("first", after=self.t_put)
        self.t_hitw = self.t("hit four")
        self.t_left = self.t("one move left")
        self.t_title0 = self.t_move
        self.setup_move("MOVE 4", "BULLETS THAT LAND", self.t_long - 0.2, self.t_hitw - 0.7, self.t("four", after=self.t_hitw),
                        t_title=self.t_move)
        self.cue(0.1, "boss", 0.6)
        self.cue(self.t_bul, "burst")
        self.cue(self.t_resp - 0.2, "pop")
        self.cue(self.t_resp + 0.6, "error")
        self.cue(self.t_grew, "pop")
        self.cue(self.t("nine thousand"), "levelup", 0.5)
        for tt in self.T_n:
            self.cue(tt, "pop", 0.7)
        self.cue(self.t_put, "whoosh")
        self.cue(self.t_first, "ding")
        self.cue(self.t_left, "alarm", 0.6)

    def draw_title(self, f, t, gold=False):
        title_in(f, t, self.t_title0, self.label, self.title, self.t_title_out, gold=gold)

    def draw(self, f, t):
        self.draw_fight(f, t)
        self.draw_title(f, t)
        if self.t_long - 0.4 <= t < self.t_resp:
            k = ease(prog(t, self.t_long - 0.4, 0.45))
            o = ease_in(prog(t, self.t_resp - 0.4, 0.4))
            res = resume(R3, bullets=t >= self.t_bul)[0]
            cx = lerp(2300, RES_XY[0], k) - 1500 * o
            put(f, res, cx, RES_XY[1], s=RES_S)
            if self.t_bul <= t < self.t_bul + 0.5:
                put(f, impact(PURPLE, int(prog(t, self.t_bul, 0.5) * 20), 200), cx, RES_XY[1] - 60)
        if self.t_resp - 0.2 <= t < self.t_put:
            o = self.t_put - 0.35
            a = text_card(("~RESPONSIBLE FOR~", "~SOCIAL MEDIA~"), 36, header="BEFORE", header_color=RED, min_w=400)
            pop(f, t, self.t_resp - 0.2, a, 810, 480, out_t=o, out_dy=900)
            if self.t_resp + 0.6 <= t < o + 0.3:
                k = ease_back(prog(t, self.t_resp + 0.6, 0.25))
                x_mark(ImageDraw.Draw(f), 810 + a.width / 2 - 40, 480 - a.height / 2 + 30, 40 * k, WHITE, 12)
            b = text_card(("GREW OUR INSTAGRAM", "+2K → 9K+ IN A YEAR"), 36, header="AFTER", header_color=GREEN_TEXT, min_w=440)
            pop(f, t, self.t_grew, b, 1380, 480, out_t=o, out_dy=900)
            pop(f, t, self.t_grew + 0.3, tag_pill("EXAMPLE", MUTED, 26), 1380, 640, out_t=o, out_dy=900)
            for i, (txt, tt) in enumerate(zip(("PEOPLE", "MONEY", "TIME SAVED"), self.T_n)):
                pop(f, t, tt, tag_pill(txt, GREEN, 40), 830 + 280 * i + (40 if i == 2 else 0), 690, out_t=o, out_dy=900)
        if self.t_put <= t < self.t_back + 0.4:
            k = ease(prog(t, self.t_put, 0.45))
            o = ease_in(prog(t, self.t_back - 0.3, 0.4))
            res, lay = resume(R4, star=t >= self.t_first)
            cx = lerp(2300, RES_XY[0], k) - 1500 * o
            put(f, res, cx, RES_XY[1], s=RES_S)
            if t >= self.t_first:
                x, y = res_point(50, lay["job0"] + 7, cx=cx)
                sparkles(f, t, x, y, 90, 10)
        if t >= self.t_left:
            k = ease_back(prog(t, self.t_left, 0.3))
            put(f, title_card("MOVE 5", "FINISHER ?"), 1050, 770, s=0.6 * k, alpha=1 - prog(t, self.span - 0.6, 0.3))

    def stills(self):
        return [0.4, self.t_move + 0.3, self.t_bul + 0.4, self.t_grew + 0.8, self.T_n[2] + 0.4, self.t_first + 0.4,
                self.t_hit + 0.06, self.t_left + 0.5]


# ---------- 8. The finisher ----------

class S08Finisher(Scene):
    clip = "08_move5-the-finisher"
    hp0, done0, move = 20, (1, 2, 3, 4), 5
    gap = 10.9
    whip_out = True
    highlights = (("finishing move", "^"), ("one line", "^"), ("under your name", "+"), ("headline", "^"),
                  ("the job you're going for", "+"), ("strongest skills", "+"), ("account manager", "^"),
                  ("software renewals", "^"), ("client onboarding", "^"), ("top of the page", "^"),
                  ("scan begins", "*"), ("who you are", "+"), ("thirty seconds", "+"))
    subs = (("thirty seconds", ("30", "SECONDS")),)

    def setup(self):
        self.t_rem = self.t("remember")
        self.t_under = self.t("right under")
        self.t_head = self.t("headline")
        self.t_type0 = self.t("account manager")
        self.t_type1 = self.end("onboarding")
        self.t_top = self.t("that's the top")
        self.t_begins = self.t("begins")
        self.t_know = self.t("already know")
        self.t_thirty = self.t("thirty seconds")
        e = self.dur + 0.15
        self.t_v3, self.t_v4, self.t_win = e, e + 2.7, e + 6.2
        self.video("v3", self.t_v3, self.t_v4, 0.0)
        self.video("v4", self.t_v4, self.t_win, 1.0)   # the clip's burst lands ~3.45 s in
        self.t_boom = self.t_v4 + 2.45
        self.t_impact = self.t_v3 + 1.4
        self.hit(self.t_impact, 20, GOLD, fx=False, beam=False)
        self.tick(self.t_win + 0.4, 5)
        self.cue(0.0, "charge")
        self.cue(0.05, "levelup", 0.7)
        self.cue(self.t_rem, "whoosh")
        self.cue(self.t_head, "pop")
        n = len(HEADLINE)
        for i in range(0, n, 3):
            self.cue(lerp(self.t_type0, self.t_type1, i / n), "type", 0.5)
        self.cue(self.t_top, "rise", 0.6)
        self.cue(self.t_begins, "ding")
        self.cue(self.t_know, "stamp")
        self.cue(self.t_thirty, "pop")
        self.cue(self.t_v3, "charge")
        self.cue(self.t_v3 + 0.6, "rise")
        self.cue(self.t_impact + 0.05, "burst")
        self.cue(self.t_v4 + 0.2, "glitch")
        self.cue(self.t_boom, "shatter")
        self.cue(self.t_boom + 0.05, "boss", 0.6)
        self.cue(self.t_win, "victory")
        self.cue(self.t_win + 0.1, "stamp")
        self.cue(self.t_win + 0.9, "levelup")
        self.cue(self.t_win + 1.6, "pop")

    def state(self, t):
        n = int(len(HEADLINE) * prog(t, self.t_type0, self.t_type1 - self.t_type0))
        return dict(R4, headline=n, glow_top=(t < self.t_type0 and int(t * 3) % 2 == 0) or t >= self.t_begins,
                    top_line_gold=t >= self.t_begins)

    def draw(self, f, t):
        if t >= self.t_win:
            self.draw_victory(f, t)
            return
        self.draw_hiro(f, t, "stance")
        bx, by, bh = BOSS_AWAY
        self.draw_boss(f, t, bx, by, bh)
        if 0 <= t < 0.6:
            put(f, burst(320), 1150, 270, alpha=1 - prog(t, 0.3, 0.3), s=0.6 + prog(t, 0, 0.6))
        title_in(f, t, 0.0, "FINISHER", "THE HEADLINE", self.t_rem - 0.1, x=1150, y=270, gold=True)
        if t >= self.t_rem - 0.2:
            k = ease(prog(t, self.t_rem - 0.2, 0.45))
            res, lay = resume(R0, **self.state(t))
            cx = lerp(2300, RES_XY[0], k)
            put(f, res, cx, RES_XY[1], s=RES_S)
            hx, hy = res_point(RES_W / 2, 88, cx=cx)
            if self.t_head <= t < self.t_type0:
                put(f, tag_pill("HEADLINE GOES HERE", GOLD, 30), hx, hy - 90, s=ease_back(prog(t, self.t_head, 0.3)))
            if self.t_type0 <= t < self.t_top:
                put(f, tag_pill("EXAMPLE", MUTED, 24), hx + 180, hy - 70)
            if self.t_top <= t < self.t_know + 0.5:  # the scan starts at the top and locks on
                d = ImageDraw.Draw(f)
                p = ease_io(prog(t, self.t_top, self.t_begins - self.t_top))
                px, py = lerp(res_point(40, 88, cx=cx)[0], hx, p), hy
                d.polygon([(bx - 40, by - 8), (bx - 40, by + 8), (px, py + 22), (px, py - 22)], fill=RED + (70,))
                d.ellipse((px - 16, py - 16, px + 16, py + 16), fill=RED, outline=WHITE, width=4)
                if t >= self.t_begins:
                    put(f, tag_pill("LOCKED ON", GREEN, 32), hx, hy - 80, s=ease_back(prog(t, self.t_begins, 0.3)))
            stamp_at(f, t, self.t_know, "WHO + WHAT, INSTANTLY", GREEN_TEXT, cx, 760, 52, -6)
            if t >= self.t_thirty:
                put(f, dmg_text("0:30", GOLD, 120), 1620, 640, s=ease_back(prog(t, self.t_thirty, 0.3)))

    def draw_over_video(self, f, t, name):
        if name == "v4" and t >= self.t_boom - 0.1:
            f.alpha_composite(faded(gold_flood(), 0.5 * prog(t, self.t_boom - 0.1, 0.8)))

    def draw_victory(self, f, t):
        tv = t - self.t_win
        f.alpha_composite(faded(gold_flood(), 0.8 - 0.3 * prog(tv, 1.5, 2.0)))
        sparkles(f, t, 960, 450, 700, 40)
        put_char(f, "victory-blue", 520, t, lit=False, land_t=self.t_win)
        k = ease(prog(tv, 0, 0.16))
        put(f, big_text("BOSS DEFEATED", 130, GOLD, INK, 12), 1150, 170, s=1.8 - 0.8 * k, alpha=k)
        confetti(f, t, self.t_win, burst_xy=(1150, 260))
        if tv >= 0.9:
            kk = ease(prog(tv, 0.9, 0.4))
            put(f, dmg_text("+500 XP", GREEN, 90), 1500, 380 - 60 * kk, alpha=kk)
        if tv >= 1.6:
            kk = ease_back(prog(tv, 1.6, 0.4))
            put(f, loot_img(), 1250, 640, s=kk, rot=-6)
            put(f, banner_image("NEW ITEM: A RESUME THAT SURVIVES THE SCAN", 34), 1250, 905, s=kk)

    def hud(self, f, t):
        if t >= self.t_win:  # the victory screen drops the HP bar
            saved = self.hp0
            self.hp0 = None
            super().hud(f, t)
            self.hp0 = saved
            return
        super().hud(f, t)

    def stills(self):
        return [0.3, self.t_head + 0.3, self.t_type1 + 0.2, self.t_begins + 0.4, self.t_thirty + 0.4, self.t_v3 + 1.0,
                self.t_v4 + 1.2, self.t_win + 0.5, self.t_win + 2.6, self.span - 0.4]


# ---------- 9. Bonus: the seven-second test ----------

class S09Test(Scene):
    clip = "09_bonus-seven-second-test"
    arena_keys = ((0.0, 0.0),)
    tracker = False
    highlights = (("one more check", "^"), ("a friend", "+"), ("seven seconds", "*"), ("take it away", "*"),
                  ("two questions", "^"), ("what job do i do", "+"), ("best win", "+"), ("answer both", "+"),
                  ("beat the scan", "+"), ("can't", "*"), ("moves one and five", "^"))
    subs = (("seven seconds", ("7", "SECONDS")), ("moves one and five", ("MOVES", "1", "+", "5")))

    def setup(self):
        self.t_friend = self.t("hand your")
        self.t_seven = self.t("seven seconds")
        self.t_away = self.t("take it away")
        self.t_q1 = self.t("what job")
        self.t_q2 = self.t("what's my")
        self.t_both = self.t("answer both")
        self.t_beat = self.t("beat the scan")
        self.t_cant = self.t("if they can't")
        self.t_moves = self.t("moves one")
        self.cue(0.05, "whoosh")
        self.cue(self.t_friend, "whoosh")
        self.cue(self.t_friend + 0.3, "pop")
        for k in range(8):
            self.cue(self.t_seven + k * 0.2, "tick", 0.6)
        self.cue(self.t_away, "whoosh")
        self.cue(self.t_q1, "pop")
        self.cue(self.t_q2, "pop")
        self.cue(self.t_both, "ding")
        self.cue(self.t_beat, "stamp")
        self.cue(self.t_moves, "stamp")

    def draw(self, f, t):
        put_char(f, "showing-blue", lerp(-300, 520, ease(prog(t, 0.05, 0.45))), t, land_t=0.5)
        if t >= self.t_friend:
            sil = tinted(SIL + "friend_v1.png", 640, INK)
            put_feet(f, sil, lerp(2300, 1560, ease(prog(t, self.t_friend, 0.45))))
        if self.t_friend + 0.3 <= t < self.t_away + 0.5:
            o = ease_in(prog(t, self.t_away, 0.4))
            k = ease_back(prog(t, self.t_friend + 0.3, 0.3))
            put(f, resume(R5)[0], 1390, 470 - 900 * o, s=0.3 * k, rot=-4 + 40 * o)
        if self.t_seven <= t < self.t_q1:
            tenths = int(70 * prog(t, self.t_seven, 1.5))
            put(f, stopwatch(tenths), 1000, 240, s=0.75 * ease_back(prog(t, self.t_seven - 0.1, 0.3)))
        for txt, tt, y in (("WHAT JOB DO I DO?", self.t_q1, 300), ("WHAT'S MY BEST WIN?", self.t_q2, 450)):
            if t >= tt:
                put(f, speech_bubble(txt, 44, tail="right"), 1130, y, s=ease_back(prog(t, tt, 0.3)))
                if t >= self.t_both:
                    kk = ease_back(prog(t, self.t_both + (0 if y == 300 else 0.15), 0.25))
                    d = ImageDraw.Draw(f)
                    cx = 1130 + 330
                    d.ellipse((cx - 34 * kk, y - 34 * kk, cx + 34 * kk, y + 34 * kk), fill=GREEN, outline=WHITE, width=4)
                    if kk > 0.5:
                        check_mark(d, cx, y, 36, WHITE, 8)
        stamp_at(f, t, self.t_beat, "PASS", GREEN_TEXT, 960, 640, 96, -8)
        stamp_at(f, t, self.t_moves, "RETRY: MOVES 1 & 5", RED, 960, 800, 56, -5)

    def stills(self):
        return [self.t_friend + 0.6, self.t_seven + 0.8, self.t_q2 + 0.5, self.t_beat + 0.4, self.t_moves + 0.5]


# ---------- 10. A week you can copy ----------

WEEK_PLAN = (("TITLES", "+ HEADLINE"), ("CLUTTER", "+ HEADERS"), ("BULLETS",), ("7-SEC", "TEST"), ("SEND", "IT"),
             ("REST",), ("REST",))
WEEK_COLORS = (GOLD, BLUE, PURPLE, GREEN, GREEN, LIGHT, LIGHT)


class S10Week(Scene):
    clip = "10_a-week-you-can-copy"
    arena_keys = ((0.0, 0.0),)
    tracker = False
    highlights = (("week you can copy", "^"), ("monday", "^"), ("tuesday", "^"), ("wednesday", "^"), ("thursday", "^"),
                  ("friday", "^"), ("busy week", "*"), ("ten minutes", "+"))
    subs = (("seven-second", ("7-SECOND",)), ("ten minutes", ("10", "MINUTES")))

    def setup(self):
        self.T_d = [self.t(d) for d in ("monday", "tuesday", "wednesday", "thursday", "friday")]
        self.t_busy = self.t("busy week")
        self.t_min = self.t("ten minutes")
        self.cue(0.1, "pop")
        for tt in self.T_d:
            self.cue(tt, "flip")
        self.cue(self.t_busy, "pop")
        self.cue(self.t_min, "ding")

    def draw(self, f, t):
        filled = sum(1 for td in self.T_d if t >= td)
        shrink = ease_io(prog(t, self.t_busy - 0.2, 0.4))
        put(f, calendar_image(filled, WEEK_PLAN, WEEK_COLORS), 960, lerp(450, 360, shrink),
            s=ease_back(prog(t, 0.1, 0.4)) * lerp(1, 0.85, shrink))
        if t >= self.t_busy:
            put(f, text_card(("^BUSY WEEK?^ JUST TITLES & HEADLINE",), 40), 680, 730, s=ease_back(prog(t, self.t_busy, 0.3)))
        if t >= self.t_min:
            put(f, tag_pill("≈ 10 MINUTES", GREEN, 46), 1560, 730, s=ease_back(prog(t, self.t_min, 0.3)))

    def stills(self):
        return [self.T_d[4] + 0.5, self.t_min + 0.6]


# ---------- 11. Expectations ----------

class S11Expect(Scene):
    clip = "11_expectations"
    arena_keys = ((0.0, 0.0),)
    tracker = False
    gap = 0.5
    highlights = (("be realistic", "^"), ("easy to scan", "+"), ("fair seven seconds", "+"), ("guarantee a callback", "*"),
                  ("check your numbers", "^"), ("adjust", "+"))
    subs = (("fair seven seconds", ("FAIR", "7", "SECONDS")),)

    def setup(self):
        self.t_fair = self.t("fair")
        self.t_guar = self.t("guarantee")
        self.t_check = self.t("check your numbers")
        self.cue(0.05, "pop")
        self.cue(self.t_fair, "stamp")
        self.cue(self.t_guar, "pop")
        self.cue(self.t_check, "whoosh")

    def draw(self, f, t):
        put_char(f, "determined-blue", lerp(960, 560, ease_io(prog(t, 1.0, 0.6))), t, land_t=0.3,
                 feet_y=lerp(1700, FEET_Y, ease_back(prog(t, 0.05, 0.4))))
        stamp_at(f, t, self.t_fair, "A FAIR 7 SECONDS", GREEN_TEXT, 1300, 330, 76, -8)
        if t >= self.t_guar:
            put(f, tag_pill("NOT A GUARANTEE", MUTED, 40), 1300, 490, s=ease_back(prog(t, self.t_guar, 0.3)))
        if t >= self.t_check:
            put(f, funnel_image(4), 1300, 700, s=0.62 * ease_back(prog(t, self.t_check, 0.35)))

    def stills(self):
        return [self.t_guar + 0.5, self.t_check + 0.6]


# ---------- 12. CTA ----------

class S12CTA(Scene):
    clip = "12_cta"
    gap = 3.4
    whip_out = False
    tracker = False
    highlights = (("bold your titles", "+"), ("write your headline", "+"), ("on auto", "+"), ("landed by", "+"),
                  ("waitlist", "+"), ("comment your new headline", "^"), ("follow", "^"), ("boss number two", "*"),
                  ("tell me about yourself", "*"), ("your arc continues", "+"))
    subs = (("landed by", ("LANDEDBY", "")), ("boss number two", ("BOSS", "#", "2")))

    def setup(self):
        self.t_auto = self.t("on auto")
        self.t_wait = self.t("waitlist")
        self.t_comm = self.t("comment your")
        self.t_where = self.t("where we take")
        self.t_two = self.t("boss number two")
        self.t_tell = self.t("tell me")
        self.t_arc = self.t("your arc")
        self.arena_keys = ((0.0, 0.0), (self.t_where - 0.2, 1.0), (self.t_arc, 0.0))
        self.cue(0.05, "whoosh")
        self.cue(self.end("headline") - 0.1, "ding")
        self.cue(self.t("and if you") - 0.1, "pop")
        self.cue(self.t_auto, "click")
        self.cue(self.t_wait, "pop")
        self.cue(self.t_comm, "pop")
        self.cue(self.t_where - 0.2, "whoosh")
        self.cue(self.t_two, "boss")
        self.cue(self.t_tell, "rise")
        self.cue(self.t_arc, "whoosh")
        self.cue(self.t_arc + 0.3, "pop")
        self.cue(self.t_arc + 0.7, "pop")

    def draw(self, f, t):
        if t < self.t_where - 0.2:
            put_char(f, "stance-blue", lerp(-300, 480, ease(prog(t, 0.05, 0.45))), t, land_t=0.5)
            o = self.t_comm - 0.1
            pop(f, t, 0.15, quest_banner("TONIGHT: TITLES + HEADLINE", t >= self.end("headline") - 0.1), 1180, 300,
                out_t=o, out_dy=-500)
            pop(f, t, self.t("and if you") - 0.1, toggle_image(t >= self.t_auto, "AUTO-TAILOR"), 1180, 480)
            if t >= self.t_wait:
                put(f, banner_image(WAITLIST, 42), 1180, 640, s=ease_back(prog(t, self.t_wait, 0.3)))
                if instagram():
                    put(f, banner_image(COMMENT_CTA, 36, WHITE, RED), 1180, 730, s=ease_back(prog(t, self.t_wait + 0.4, 0.3)))
            if t >= self.t_comm:
                put(f, speech_bubble("COMMENT YOUR HEADLINE", 60, tail="left"), 1180, 300,
                    s=ease_back(prog(t, self.t_comm, 0.3)))
        elif t < self.t_arc:  # boss 2 teaser
            self.draw_hiro(f, t, "stance", x=420)
            k = ease(prog(t, self.t_where - 0.2, 0.6))
            put(f, boss2_teaser(), 1380, lerp(1300, 470, k) + 10 * math.sin(t * 2))
            if t >= self.t_two:
                fill = int(100 * ease(prog(t, self.t_tell, 0.9)))
                put_tl(f, hp_bar(fill, None, "BOSS 2 · TELL ME ABOUT YOURSELF"), 860, 14)
                put(f, title_card("NEXT EPISODE", "BOSS 2"), 1380, 880, s=ease_back(prog(t, self.t_two, 0.3)))
        else:
            put_char(f, "stance-blue", lerp(2300, 1480, ease(prog(t, self.t_arc, 0.45))), t, land_t=self.t_arc + 0.45)
            put(f, speech_bubble("COMMENT YOUR HEADLINE", 64, tail="right"), 760, 380, s=ease_back(prog(t, self.t_arc + 0.3, 0.35)))
            put(f, banner_image(WAITLIST, 40), 760, 600, s=ease_back(prog(t, self.t_arc + 0.7, 0.35)))
            if instagram():
                put(f, banner_image(COMMENT_CTA, 34, WHITE, RED), 760, 690, s=ease_back(prog(t, self.t_arc + 1.1, 0.35)))

    def stills(self):
        return [2.6, self.t_wait + 0.6, self.t_comm + 0.5, self.t_tell + 0.8, self.span - 1.0]


SCENES = [S01Hook, S02Enemy, S03Titles, S04Clutter, S05Signposts, S06Plug, S07Bullets, S08Finisher, S09Test, S10Week,
          S11Expect, S12CTA]


def timeline():
    scenes, t = [], 0.0
    for cls in SCENES:
        sc = cls()
        sc.start = t
        scenes.append(sc)
        t += sc.span
    return scenes, t


def section_id(sc):
    return sc.clip.split("_")[0]


def battle_spans(scenes):
    """Where the battle music plays: arena time, sampled every 0.25 s."""
    spans = []
    for sc in scenes:
        t = 0.0
        while t < sc.span:
            on = sc.arena_level(t) > 0.5 or sc.in_video(t)
            if on:
                if spans and abs(spans[-1][1] - (sc.start + t)) < 0.3:
                    spans[-1] = (spans[-1][0], sc.start + t + 0.25)
                else:
                    spans.append((sc.start + t, sc.start + t + 0.25))
            t += 0.25
    return spans


def render_section(args):
    idx, out = args
    scenes, _ = timeline()
    sc = scenes[idx]
    f0 = round(sc.start * FPS)
    f1 = round((sc.start + sc.span) * FPS)
    enc = Encoder(out)
    for fi in range(f0, f1):
        enc.write(sc.frame(fi / FPS - sc.start))
    enc.close()
    return section_id(sc), f1 - f0


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sections", help="comma-separated section ids (01,02,…,12); default all")
    ap.add_argument("--stills", help="save key-frame PNGs here instead of rendering video")
    ap.add_argument("--out", default=None)
    ap.add_argument("--platform", choices=["all", "instagram"], default="all")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--audio-only", action="store_true", help="rebuild the soundtrack and re-mux build/video.mp4")
    args = ap.parse_args()
    os.environ["EP_PLATFORM"] = args.platform
    args.out = args.out or str(EP / ("export/ep02_v1_instagram.mp4" if args.platform == "instagram" else "export/ep02_v1.mp4"))
    global BUILD
    if args.platform == "instagram":
        BUILD = BUILD / "instagram"

    scenes, total = timeline()
    for name in CLIPS:  # decode the video clips once, before the workers start
        if (VID / CLIPS[name]).exists():
            clip(name)
    want = set(args.sections.split(",")) if args.sections else None
    pick = [i for i, sc in enumerate(scenes) if not want or section_id(sc) in want]
    print(f"episode: {len(scenes)} sections, {total:.1f} s ({int(total // 60)}:{total % 60:04.1f})")

    if args.stills:
        d = Path(args.stills)
        d.mkdir(parents=True, exist_ok=True)
        for i in pick:
            sc = scenes[i]
            for j, t in enumerate(sc.stills()):
                sc.frame(min(t, sc.span - 0.01)).convert("RGB").save(d / f"{section_id(sc)}_{j + 1}.png")
        print(f"stills in {d}")
        return

    BUILD.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    jobs = [(i, BUILD / f"sec_{section_id(scenes[i])}.mp4") for i in pick]
    if not args.audio_only:
        with ProcessPoolExecutor(min(args.jobs, len(jobs))) as ex:
            for sid, n in ex.map(render_section, jobs):
                print(f"  section {sid}: {n} frames")
        print(f"video sections rendered in {time.time() - t0:.0f} s")

    cues = [(sc.start + t, kind, gain) for sc in scenes for t, kind, gain in sc.cues]
    voice = [(sc.start, AUDIO / f"{sc.clip}.mp3") for sc in scenes]
    spans = battle_spans(scenes)
    (BUILD / "cues.json").write_text(json.dumps({"total": total, "voice": [(s, str(p)) for s, p in voice],
                                                 "cues": cues, "battle": spans}, indent=1), encoding="utf-8")
    mix = sound.build_mix(voice, cues, total, BUILD / "mix.wav", battle_spans=spans, limit_db=-3.0)
    if want:
        for i, out in jobs:
            sc = scenes[i]
            final = BUILD / f"sec_{section_id(sc)}_av.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-ss", f"{sc.start:.3f}", "-t", f"{sc.span:.3f}",
                            "-i", str(mix), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", str(final)],
                           check=True)
            print(f"  {final}")
        return

    listing = BUILD / "sections.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for _, p in jobs), encoding="utf-8")
    video = BUILD / "video.mp4"
    if not args.audio_only:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                        str(video)], check=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(mix), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart",
                    "-shortest", str(out)], check=True)
    lufs, peak = sound.measure(out)
    print(f"wrote {out} in {time.time() - t0:.0f} s: {total:.1f} s, {lufs} LUFS, true peak {peak} dBFS")


if __name__ == "__main__":
    main()
