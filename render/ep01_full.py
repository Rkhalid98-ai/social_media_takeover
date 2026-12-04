"""Episode 1, "Every Type of Job Seeker": the whole episode, every section from script.md's directions.

With the LandedBy waitlist plug (clip 06) and its CTA line (12b), decision 33.

Each section is a Scene: it reads its clip's word timestamps (<clip>.words.json), places every
graphic on the words the script ties it to, and registers a sound cue on every graphic entrance.
Sections render in parallel to separate files, then join; render/sound.py builds the soundtrack
(voice + music + effects) from the same cue list, and the two are muxed into the final mp4.

usage:
    python render/ep01_full.py                         # whole episode → export/ep01_v1.mp4
    python render/ep01_full.py --sections 03,04        # just these sections (to check them)
    python render/ep01_full.py --stills DIR            # key-frame PNGs of every section, no video
    python render/ep01_full.py --stills DIR --sections 05
Needs Pillow, numpy and ffmpeg on PATH.
"""
import argparse
import os
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F401,F403
import sound  # noqa: E402

EP = ROOT / "episodes/01-every-type-of-job-seeker"
AUDIO = EP / "audio"
BUILD = EP / "build"
SIL = "brand/assets/silhouettes/"

CARD_POS = [(660 + (i % 3) * 300, 310 + (i // 3) * 360) for i in range(6)]
FACES = ("newgrad", "switcher", "laidoff", "returner", "overqualified", "perfect")
TRACK_X, TRACK_Y = 28, 24


def probe_duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], capture_output=True, text=True).stdout)


def tracker_slot(n):
    """Center of tracker slot n on screen."""
    return TRACK_X + 140 + (n - 1) * 68 + 28, TRACK_Y + 42


# ---------- the scene base ----------

class Scene:
    clip = ""            # audio file stem
    gap = 0.6            # seconds held after the voice before the next section
    whip_in = True
    whip_out = True
    highlights = ()
    subs = ()
    type_n = None        # 1-6 for the type sections: shows the quest tracker
    done_before = ()     # tracker slots already ticked when this section starts

    def __init__(self):
        self.w = Words(AUDIO / f"{self.clip}.words.json")
        self.dur = probe_duration(AUDIO / f"{self.clip}.mp3")
        self.span = self.dur + self.gap
        self.cues = []
        self.sources = []    # (text, t0, t1)
        self.t_done = None   # when this section's quest gets ticked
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

    def setup(self):
        pass

    def draw(self, f, t):
        pass

    def stills(self):
        """Key moments to review (local times)."""
        return []

    # HUD: tracker, sources, captions
    grind = False        # show the crawling APPLICATIONS SENT counter (sections 3-5)
    grind_t0 = 0.0       # global time the counter starts (set by timeline())

    def grind_count(self, t):
        return 1 + int((self.start + t - Scene.grind_t0) / 8)

    def hud(self, f, t):
        if self.grind:
            k = ease_back(prog(self.start + t - Scene.grind_t0, 1.5, 0.4)) if self.type_n == 1 else 1.0
            put(f, counter_image(self.grind_count(t), None, "APPLICATIONS SENT", RED), W - 150, 970, s=0.5 * k)
        if self.type_n:
            done = tuple(self.done_before) + ((self.type_n,) if self.t_done is not None and t >= self.t_done else ())
            k = 1.0 if self.type_n > 1 or t > 1.5 else ease(prog(t, 1.2, 0.3))
            put_tl(f, tracker_image(self.type_n, done), TRACK_X, TRACK_Y - 120 * (1 - k))
        for text, t0, t1 in self.sources:
            if t0 <= t < t1:
                tag = source_tag(text)
                a = min(prog(t, t0, 0.25), 1 - prog(t, t1 - 0.25, 0.25))
                put_tl(f, tag, W - tag.width - 28, 30, alpha=a)
        for c in self.captions:
            if c["start"] <= t < c["end"]:
                k = ease(prog(t, c["start"], 0.08))
                put(f, caption_image(c["parts"]), 960, CAPTION_Y, s=0.9 + 0.1 * k)
                break

    def frame(self, t):
        f = background().copy()
        self.draw(f, t)
        # whip pans between sections: the scene slides out left / in from the right with motion blur
        dx, blur = 0, 0.0
        if self.whip_out and t > self.span - 0.28:
            k = ease_in(prog(t, self.span - 0.28, 0.28))
            dx, blur = -1920 * k, k
        elif self.whip_in and t < 0.25:
            k = 1 - ease(prog(t, 0, 0.25))
            dx, blur = 1920 * k, k
        if dx:
            moved = background().copy()
            moved.alpha_composite(whip_blur(f, blur), (int(dx), 0))
            f = moved
        self.hud(f, t)
        return f


class TypeScene(Scene):
    """A type section: card flip into the tracker, quest title card, the form of Hiro, the quest banner."""
    title = ""
    face = ""
    char_x = 420
    t_intro = 0.0

    def setup_intro(self, t0, title_out):
        self.t_intro = t0
        self.t_title_out = title_out
        self.cue(t0, "pop")
        self.cue(t0 + 0.35, "flip")
        self.cue(t0 + 1.0, "whoosh")
        self.card_q = card_image(self.type_n, outline=GOLD)
        self.card_face = card_image(self.type_n, outline=GOLD, face=self.face)
        self.tcard = title_card(f"TYPE {self.type_n}", self.title)

    def draw_intro(self, f, t):
        t0 = self.t_intro
        if t0 <= t < t0 + 1.55:
            pop = ease_back(prog(t, t0, 0.25))
            k = prog(t, t0 + 0.35, 0.35)
            img = self.card_q if k < 0.5 else self.card_face
            sx = abs(math.cos(math.pi * k))
            m = ease_io(prog(t, t0 + 1.05, 0.45))
            tx, ty = tracker_slot(self.type_n)
            x, y = lerp(960, tx, m), lerp(480, ty, m)
            s = lerp(1.35, 0.2, m) * pop
            im = scaled(img, s, fast=True)
            if sx < 0.999:
                im = im.resize((max(1, int(im.width * max(sx, 0.02))), im.height), Image.BILINEAR)
            put(f, im, x, y, alpha=1 - prog(t, t0 + 1.4, 0.15))
        # title card
        if t >= t0 + 1.0 and t < self.t_title_out + 0.4:
            k = ease(prog(t, t0 + 1.0, 0.4))
            out = ease_in(prog(t, self.t_title_out, 0.35))
            put(f, self.tcard, lerp(-700, 660 + self.tcard.width / 2, k), 220 - 420 * out)

    def char_in_x(self, t, t_in=None):
        t_in = self.t_intro + 1.1 if t_in is None else t_in
        return lerp(-320, self.char_x, ease(prog(t, t_in, 0.45)))

    def quest(self, t0, text, t_tick):
        self.t_quest, self.quest_text, self.t_done = t0, text, t_tick
        self.cue(t0, "whoosh")
        self.cue(t_tick, "ding")

    def draw_quest(self, f, t, y=300):
        if t >= self.t_quest:
            k = ease_back(prog(t, self.t_quest, 0.4))
            img = quest_banner(self.quest_text, t >= self.t_done)
            put(f, img, 1180, lerp(-150, y, k))


def grid(f, t, t_in, faces=(), ticks=(), red=None, flicker_t=None, dim=(), banner=None, cursor=None, scale=1.0):
    """The character-select grid. faces: which card numbers show their face."""
    if banner:
        put(f, banner_image(banner), 960, 80 - 140 * (1 - ease(prog(t, t_in, 0.3))))
    for i, (cx, cy) in enumerate(CARD_POS):
        n = i + 1
        k = ease_back(prog(t, t_in + i * 0.08, 0.25))
        if k <= 0:
            continue
        if n == red:
            show_q = not (flicker_t is not None and flicker_t <= t < flicker_t + 0.6 and int((t - flicker_t) * 10) % 2)
            img = card_image(n, outline=RED, show_q=show_q)
        else:
            img = card_image(n, face=FACES[i] if n in faces else None, tick=n in ticks, dim=n in dim)
        put(f, img, cx, cy, s=(0.6 + 0.4 * k) * scale)
    if cursor:
        put(f, cursor_image(), cursor[0], cursor[1])


# ---------- 1. Hook ----------

class S01Hook(Scene):
    clip = "01_hook"
    whip_in = False
    gap = 0.6
    highlights = (("empty", "*"), ("the wrong job", "*"), ("opposite problems", "^"), ("six types", "+"),
                  ("most like you", "+"), ("hardest type", "*"), ("perfect on paper", "^"))
    subs = (("six types", ("6", "TYPES")),)

    def setup(self):
        S = [0.0, self.t("a career switcher's"), self.t("same job hunt"), self.t("there are six"),
             self.t("so find the one"), self.t("and stay for")]
        self.S = S
        self.t_empty, self.t_wrong = self.t("empty"), self.t("wrong job")
        self.t_hard, self.t_paper = self.t("hardest type"), self.t("perfect on paper")
        self.grad, self.switcher = character("newgrad"), character("switcher")
        for t, k in [(0, "whoosh"), (0.25, "pop"), (self.t_empty, "stamp"), (S[1], "whoosh"), (S[1] + 0.25, "pop"),
                     (self.t_wrong, "stamp"), (S[2], "whoosh"), (S[3] - 0.25, "whoosh"), (self.t_hard, "stamp"),
                     (S[5], "alarm"), (self.t_paper, "pop")]:
            self.cue(t, k)
        for i in range(6):
            self.cue(S[3] - 0.25 + 0.08 * i, "pop", 0.45)
        step = (S[5] - S[4]) / 6
        for i in range(6):
            self.cue(S[4] + step * i + 0.1, "tick", 0.5)

    def draw(self, f, t):
        S = self.S
        res_empty, res_wrong = resume_image("empty"), resume_image("wrong")
        st_empty, st_wrong = stamp_image("EMPTY", RED), stamp_image("WRONG JOB", RED)
        if t < S[3]:
            if t < S[1]:
                put_feet(f, self.grad, -300 + 900 * ease(t / 0.45))
                put(f, res_empty, 1180, 520 + 40 * (1 - ease(prog(t, 0.25, 0.35))), alpha=ease(prog(t, 0.25, 0.3)))
                if t >= self.t_empty:
                    k = ease(prog(t, self.t_empty, 0.12))
                    put(f, st_empty, 1180, 500, s=1.8 - 0.8 * k, alpha=k)
            elif t < S[2]:
                off = -1920 * ease(prog(t, S[1], 0.25))
                put_feet(f, self.grad, 600 + off)
                put(f, res_empty, 1180 + off, 520)
                put(f, st_empty, 1180 + off, 500)
                put_feet(f, self.switcher, 600 + off + 1920)
                put(f, res_wrong, 1180 + off + 1920, 520)
                if t >= self.t_wrong:
                    k = ease(prog(t, self.t_wrong, 0.12))
                    put(f, st_wrong, 1180, 500, s=1.8 - 0.8 * k, alpha=k)
            else:
                k = ease(prog(t, S[2], 0.35))
                drop = 900 * ease(prog(t, S[3] - 0.3, 0.3))
                put_feet(f, self.switcher, 600 + 760 * k, FEET_Y + drop)
                put_feet(f, self.grad, -300 + 860 * k, FEET_Y + drop)
                put(f, stamp_image("EMPTY", RED, 44), -300 + 860 * k, 160 + drop, alpha=k)
                put(f, stamp_image("WRONG JOB", RED, 44), 600 + 760 * k, 160 + drop, alpha=k)
        grid_in = S[3] - 0.25
        if t >= grid_in:
            put(f, banner_image("CHOOSE YOUR TYPE"), 960, 80 - 140 * (1 - ease(prog(t, grid_in, 0.3))))
            step = (S[5] - S[4]) / 6
            hover = int((t - S[4]) / step) if S[4] <= t < S[5] else None
            for i, (cx, cy) in enumerate(CARD_POS):
                k = ease_back(prog(t, grid_in + i * 0.08, 0.25))
                if k <= 0:
                    continue
                if t >= S[5]:
                    if i == 5:
                        flick = t < S[5] + 0.6 and int((t - S[5]) * 10) % 2 == 1
                        g = int(10 * ease(prog(t, self.t_paper, 0.6)))
                        img = card_image(6, outline=RED, show_q=False, ghost=("perfect", 280, round(0.055 * g, 3))) if g else \
                            card_image(6, outline=RED, show_q=not flick)
                    else:
                        img = card_image(i + 1, dim=True)
                else:
                    img = card_image(i + 1, outline=GREEN if hover == i else None)
                put(f, img, cx, cy, s=0.6 + 0.4 * k)
            if hover is not None:
                cx, cy = CARD_POS[hover]
                px, py = CARD_POS[max(hover - 1, 0)]
                m = ease(prog(t, S[4] + hover * step, 0.2))
                put(f, cursor_image(), lerp(px, cx, m) + 70, lerp(py, cy, m) + 90)
            if t >= self.t_hard:
                k = ease(prog(t, self.t_hard, 0.12))
                cx, cy = CARD_POS[5]
                put(f, stamp_image("HARDEST", RED, 46, -12), cx, cy + 95, s=1.8 - 0.8 * k, alpha=k)

    def stills(self):
        S = self.S
        return [self.t_empty + 0.3, self.t_wrong + 0.3, S[2] + 0.8, S[3] + 1.2, S[4] + 0.8, self.t_paper + 0.8]


# ---------- 2. The seven-second problem ----------

class S02Seven(Scene):
    clip = "02_the-seven-second-problem"
    gap = 0.6
    highlights = (("about seven seconds", "*"), ("job titles", "^"), ("seven seconds to make sense", "*"))
    subs = (("about seven seconds", ("ABOUT", "7", "SECONDS")), ("has seven seconds", ("HAS", "7", "SECONDS")))

    def setup(self):
        self.t_study = self.t("in one eye-tracking")
        self.t_sec = self.t("seven seconds")
        self.t_glow = self.t("looked hardest")
        self.t_shock = self.t("so whatever")
        self.t_stamp = self.t("seven seconds", after=self.t_shock)
        self.cue(0.05, "whoosh")
        self.cue(self.t_study - 0.2, "pop")
        self.cue(self.t_sec - 0.25, "pop")
        for k in range(7):
            self.cue(self.t_sec + k * 0.24, "tick", 0.55)
        self.cue(self.t_glow, "whoosh", 0.6)
        self.cue(self.t_shock, "pop")
        self.cue(self.t_stamp, "stamp")
        self.source("Ladders eye-tracking study, 2018", self.t_study, self.span - 0.3)

    def draw(self, f, t):
        x = lerp(-320, 400, ease(prog(t, 0.05, 0.45)))
        if t < self.t_shock:
            put_feet(f, character("hands-in-pockets"), x)
        else:
            hop = math.sin(math.pi * prog(t, self.t_shock, 0.3)) * 30
            put_feet(f, character("shocked"), x, FEET_Y - hop)
        if t >= self.t_study - 0.2:
            k = ease_back(prog(t, self.t_study - 0.2, 0.3))
            glow = int(10 * ease(prog(t, self.t_glow, 0.6)))
            put(f, heatmap_resume(glow), 1050, 470, s=0.4 + 0.6 * k)
        if t >= self.t_sec - 0.25:
            k = ease_back(prog(t, self.t_sec - 0.25, 0.3))
            tenths = int(70 * prog(t, self.t_sec, 1.7))
            put(f, stopwatch(tenths), 1560, 360, s=k)
        if t >= self.t_stamp:
            k = ease(prog(t, self.t_stamp, 0.12))
            put(f, stamp_image("7 SECONDS", RED, 64), 1300, 720, s=1.8 - 0.8 * k, alpha=k)

    def stills(self):
        return [self.t_study + 0.8, self.t_glow + 1.0, self.t_stamp + 0.6]


# ---------- 3. Type 1: The New Grad ----------

class S03NewGrad(TypeScene):
    grind = True
    clip = "03_type1-the-new-grad"
    gap = 0.15
    whip_out = False
    type_n, title, face = 1, "THE NEW GRAD", "newgrad"
    highlights = (("empty", "*"), ("listing your classes", "*"), ("what changed", "+"), ("internships count the most", "+"),
                  ("more interview requests", "+"), ("apply anyway", "+"), ("ends with a result", "^"),
                  ("too little", "*"), ("plenty", "+"), ("the wrong way", "*"))
    subs = (("top three bullet points", ("TOP", "3", "BULLET", "POINTS")), ("one or two years", ("1", "OR", "2", "YEARS")))

    def setup(self):
        self.setup_intro(0.0, self.t("you've got a degree") + 1.0)
        self.t_empty = self.t("resume that feels")
        self.t_mistake = self.t("the mistake")
        self.t_rej = self.t("experience.")
        self.t_instead = self.t("instead")
        self.t_changed = self.t("what changed")
        self.t_intern = self.t("internships count")
        self.t_exp = self.t("in one resume experiment")
        self.t_more = self.t("got more interview requests")
        self.t_skip = self.t("and don't skip")
        self.t_match = self.t("if you match")
        self.t_apply = self.t("apply anyway")
        self.quest(self.t("your quest this week"), "3 BULLETS → 3 RESULTS", self.end("result.") + 0.15)
        self.t_next = self.t("the next type")
        self.t_off = self.t_next - 0.7
        for t, k in [(self.t_empty, "pop"), (self.t_mistake, "pop"), (self.t_rej, "stamp"), (self.t_instead, "flip"),
                     (self.t_changed + 0.2, "ding"), (self.t_intern, "whoosh"), (self.t_intern + 0.4, "pop"),
                     (self.t_skip, "pop"), (self.t_apply, "pop"), (self.t_apply + 0.35, "click"),
                     (self.t_off, "whoosh"), (self.t_next, "whoosh")]:
            self.cue(t, k)
        for i in range(7):
            self.cue(self.t_more + 0.18 * i, "pop", 0.4)
        for i in range(4):
            self.cue(self.t_match + 0.22 * i, "tick", 0.6)
        self.source("Nunley et al., 2016", self.t_exp, self.t_skip)

    def draw(self, f, t):
        self.draw_intro(f, t)
        # Hiro: walks in, swaps to the APPLY pose, walks off left; the Switcher (back view) walks in
        x = self.char_in_x(t)
        walk = lerp(0, -900, ease_in(prog(t, self.t_off, 1.0)))
        bob = abs(math.sin((t - self.t_off) * 9)) * 10 if self.t_off <= t < self.t_off + 1.0 else 0
        pose = "newgrad-apply" if self.t_apply <= t < self.t_quest else "newgrad"
        put_feet(f, character(pose), x + walk, FEET_Y - bob)
        if t >= self.t_next:
            xs = lerp(2200, 420, ease(prog(t, self.t_next, 1.4)))
            bob2 = abs(math.sin((t - self.t_next) * 9)) * 10 if t < self.t_next + 1.4 else 0
            put_feet(f, character("switcher-back"), xs, FEET_Y - bob2)
        # the resume: empty → classes (REJECTED) → results
        if self.t_empty <= t < self.t_intern + 0.3:
            out = ease_in(prog(t, self.t_intern, 0.3))
            if t < self.t_mistake:
                img = resume_image("empty")
                put(f, img, 1180, 480 + 900 * out, s=ease_back(prog(t, self.t_empty, 0.3)))
            else:
                k = prog(t, self.t_instead, 0.3)
                img = resume_text(("~INTRO TO MARKETING (A-)~", "~STATS 101 (B+)~", "~ECON 200 (A)~"), w=760, size=40) \
                    if k < 0.5 else resume_text(("+RAN A CLUB CAMPAIGN+", "+→ 40 SIGN-UPS+", "LED A 4-PERSON PROJECT"),
                                                w=760, size=40)
                sx = abs(math.cos(math.pi * k))
                im = img.resize((max(1, int(img.width * max(sx, 0.02))), img.height), Image.BILINEAR) if 0 < k < 1 else img
                put(f, im, 1180, 470 + 900 * out, s=ease_back(prog(t, self.t_mistake, 0.3)))
                if self.t_rej <= t < self.t_instead:
                    kk = ease(prog(t, self.t_rej, 0.12))
                    put(f, stamp_image("REJECTED", RED, 60), 1400, 650, s=1.8 - 0.8 * kk, alpha=kk)
                if t >= self.t_changed + 0.2:
                    kk = ease_back(prog(t, self.t_changed + 0.2, 0.3))
                    put(f, tag_pill("RESULT ADDED", GREEN, 34), 1440, 290 + 900 * out, s=kk)
                if t >= self.t_instead + 0.3:
                    put(f, tag_pill("EXAMPLE", MUTED, 26), 1180, 690 + 900 * out, alpha=prog(t, self.t_instead + 0.3, 0.3))
        # two identical resumes, one with an internship; interview requests fly in
        if self.t_intern <= t < self.t_skip + 0.3:
            out = ease_in(prog(t, self.t_skip, 0.3))
            k = ease(prog(t, self.t_intern + 0.1, 0.4))
            for j, cx in enumerate((960, 1480)):
                put(f, resume_image("full"), cx, lerp(1300, 520, k) + 900 * out, s=0.9)
            if t >= self.t_intern + 0.4:
                put(f, tag_pill("INTERNSHIP", GREEN, 32), 960, 270 + 900 * out, s=ease_back(prog(t, self.t_intern + 0.4, 0.3)))
            spots = [(840, 600), (960, 600), (1080, 600), (900, 680), (1020, 680), (1420, 600), (1540, 600)]
            for i, (ex, ey) in enumerate(spots):
                if t < self.t_more + 0.18 * i:
                    continue
                m = ease(prog(t, self.t_more + 0.18 * i, 0.35))
                put(f, envelope(), lerp(ex + 300, ex, m), lerp(-80, ey, m) + 900 * out, alpha=m)
        # the posting: 4 of 5 ticked; APPLY anyway
        if self.t_skip <= t < self.t_quest + 0.3:
            out = ease_in(prog(t, self.t_quest, 0.3))
            ticks = tuple(1 if (i != 1 and t >= self.t_match + 0.22 * [0, 0, 1, 2, 3][i]) else 0 for i in range(5))
            card = checklist_card(("BACHELOR'S DEGREE", "1–2 YEARS EXPERIENCE", "EXCEL", "TEAM PROJECTS",
                                   "COMMUNICATION"), ticks)
            put(f, card, 1250, 400 - 900 * out, s=ease_back(prog(t, self.t_skip, 0.3)))
            if t >= self.t_apply:
                pressed = self.t_apply + 0.35 <= t < self.t_apply + 0.6
                put(f, apply_button(pressed), 1250, 790 + 400 * out, s=ease_back(prog(t, self.t_apply, 0.3)))
        if self.t_quest <= t < self.t_off + 0.3:
            self.draw_quest(f, t, 330)

    def stills(self):
        return [0.7, 2.0, self.t_rej + 0.4, self.t_changed + 0.8, self.t_more + 1.2, self.t_apply + 0.5,
                self.t_done + 0.5, self.t_next + 1.6]


# ---------- 4. Type 2: The Career Switcher ----------

class S04Switcher(TypeScene):
    grind = True
    clip = "04_type2-the-career-switcher"
    whip_in = False
    gap = 1.1
    type_n, title, face = 2, "THE CAREER SWITCHER", "switcher"
    done_before = (1,)
    highlights = (("job title and keywords", "^"), ("never shows up", "*"), ("for the job you want", "+"),
                  ("not the job you had", "*"), ("trained and assessed thirty people every week", "+"),
                  ("referred candidates", "+"), ("more likely to be hired", "+"), ("vouching", "+"))
    subs = (("thirty students", ("30", "STUDENTS")), ("thirty people", ("30", "PEOPLE")),
            ("message three people", ("MESSAGE", "3", "PEOPLE")))

    def setup(self):
        self.setup_intro(0.35, self.t("the problem is") - 0.1)
        self.t_problem = self.t("the problem is")
        self.t_search = self.t("search by job title")
        self.t_resume = self.t("so a resume full")
        self.t_never = self.t("never shows up")
        self.t_headline = self.t("rewrite your headline")
        self.t_want = self.t("for the job you want")
        self.t_teacher = self.t("a teacher who")
        self.t_trained = self.t("trained and assessed")
        self.t_lean = self.t("then lean on people")
        self.t_fed = self.t("when new york fed")
        self.t_referred = self.t("referred candidates")
        self.t_tap = self.t("vouching")
        self.quest(self.t("your quest this week"), "3 MESSAGES", self.end("want.", after=40) + 0.15)
        self.t_msgs = self.t("message three people")
        for t, k in [(0.0, "flip"), (self.t_problem, "whoosh"), (self.t_problem + 0.2, "pop"), (self.t_search, "type"),
                     (self.t_never, "whoosh"), (self.t_headline, "pop"), (self.t_want, "flip"), (self.t_teacher, "pop"),
                     (self.t_trained, "pop"), (self.t_lean, "whoosh"), (self.t_fed, "pop"), (self.t_fed + 0.15, "pop"),
                     (self.t_referred, "ding"), (self.t_tap, "tap")]:
            self.cue(t, k)
        for i in range(3):
            self.cue(self.t_resume + 0.15 * i, "pop", 0.4)
            self.cue(self.t_msgs + 0.3 * i, "pop", 0.7)
        self.source("Brown, Setren & Topa, NY Fed", self.t_fed, self.t("for a switcher"))

    def draw(self, f, t):
        self.draw_intro(f, t)
        # the turn from the back view (end of section 3), then the Switcher; a friend taps his shoulder
        k = prog(t, 0.0, 0.3)
        tap = math.sin(math.pi * prog(t, self.t_tap, 0.35)) * 14
        if k < 0.5:
            put_feet(f, character("switcher-back"), 420, sx=max(math.cos(math.pi * k), 0.02))
        else:
            put_feet(f, character("switcher"), 420 + tap * 0.5, FEET_Y - tap, sx=max(abs(math.cos(math.pi * k)), 0.02))
        if t >= self.t_lean:
            fx = lerp(-300, 150, ease(prog(t, self.t_lean, 0.6)))
            reach = math.sin(math.pi * prog(t, self.t_tap - 0.1, 0.4)) * 25
            put_feet(f, tinted(SIL + "friend_v1.png", 690, NAVY), fx + reach, FEET_Y + 4, alpha=0.92)
        # recruiter search: the old field's resume slides past unseen
        if self.t_problem <= t < self.t_headline + 0.3:
            out = ease_in(prog(t, self.t_headline, 0.3))
            rx = lerp(2200, 1690, ease(prog(t, self.t_problem, 0.5)))
            put_feet(f, tinted(SIL + "recruiter_v1.png", 430, INK), rx + 700 * out)
            n = len("data analyst")
            typed = "data analyst"[:int(n * prog(t, self.t_search, 0.8))]
            put(f, search_bar(typed, caret=int(t * 3) % 2 == 0), 1120, 200 - 400 * out,
                s=ease_back(prog(t, self.t_problem + 0.2, 0.3)))
            for i in range(3):
                if t >= self.t_resume + 0.15 * i:
                    put(f, result_row(i), 1080, 330 + i * 108 - 600 * out, s=ease_back(prog(t, self.t_resume + 0.15 * i, 0.25)))
            if t >= self.t_never:
                m = prog(t, self.t_never, 2.2)
                card = text_card(("~BARISTA~", "~LATTE ART~", "~CASH REGISTER~"), 34, header="YOUR RESUME", header_color=BROWN)
                put(f, card, lerp(640, 2300, ease_io(m)), 790, alpha=0.75 - 0.75 * out, s=0.8)
                put(f, tag_pill("NOT IN RESULTS", RED, 30), lerp(640, 2300, ease_io(m)), 660, alpha=1 - out)
        # headline rewrite (a card flip)
        if self.t_headline <= t < self.t_teacher + 0.3:
            out = ease_in(prog(t, self.t_teacher, 0.3))
            k = prog(t, self.t_want, 0.3)
            img = text_card(("~BARISTA AT A CAFÉ~",), 46, header="HEADLINE", min_w=760) if k < 0.5 else \
                text_card(("+DATA ANALYST+", "SQL · EXCEL · DASHBOARDS"), 46, header="HEADLINE", min_w=760)
            sx = abs(math.cos(math.pi * k))
            if 0 < k < 1:
                img = img.resize((max(1, int(img.width * max(sx, 0.02))), img.height), Image.BILINEAR)
            put(f, img, 1180, 400 - 700 * out, s=ease_back(prog(t, self.t_headline, 0.3)))
        # the teacher's before → after
        if self.t_teacher <= t < self.t_lean + 0.3:
            out = ease_in(prog(t, self.t_lean, 0.3))
            b = text_card(("~BEFORE~", "MANAGED", "30 STUDENTS"), 42, min_w=470)
            a = text_card(("+AFTER+", "TRAINED & ASSESSED", "30 PEOPLE EVERY WEEK"), 42, min_w=470)
            put(f, b, 930, 440 - 900 * out, s=ease_back(prog(t, self.t_teacher, 0.3)))
            if t >= self.t_trained:
                put(f, text_img("→", 90, INK), 1215, 440 - 900 * out, alpha=prog(t, self.t_trained, 0.2))
                put(f, a, 1540, 440 - 900 * out, s=ease_back(prog(t, self.t_trained, 0.3)))
        # two doors
        if self.t_fed <= t < self.t_quest + 0.3:
            out = ease_in(prog(t, self.t_quest, 0.3))
            glow = t >= self.t_referred
            put(f, door_image("APPLIED"), 1050, 500 + 900 * out, s=ease_back(prog(t, self.t_fed, 0.3)))
            put(f, door_image("REFERRED", True, glow), 1500, 500 + 900 * out, s=ease_back(prog(t, self.t_fed + 0.15, 0.3)))
        if t >= self.t_quest:
            self.draw_quest(f, t, 300)
            for i in range(3):
                if t >= self.t_msgs + 0.3 * i:
                    put(f, chat_bubble(i), 1000 + i * 330, 560, s=ease_back(prog(t, self.t_msgs + 0.3 * i, 0.3)))

    def stills(self):
        return [0.15, 1.9, self.t_search + 1.0, self.t_never + 1.0, self.t_want + 0.8, self.t_trained + 0.8,
                self.t_referred + 0.8, self.t_tap + 0.1, self.t_done + 0.4]


# ---------- 5. Type 3: The Laid-Off Pro ----------

class S05LaidOff(TypeScene):
    grind = True
    clip = "05_type3-the-laid-off-pro"
    gap = 1.1
    type_n, title, face = 3, "THE LAID-OFF PRO", "laidoff"
    done_before = (1, 2)
    highlights = (("speed", "^"), ("fewer callbacks", "*"), ("first eight months", "*"), ("start now", "+"),
                  ("one calm sentence", "+"), ("ten people", "^"))
    subs = (("twelve thousand", ("12,000", "")), ("first eight months", ("FIRST", "8", "MONTHS")),
            ("ten people", ("10", "PEOPLE")), ("last two jobs", ("LAST", "2", "JOBS")))

    def setup(self):
        self.setup_intro(0.2, self.t("the big thing") - 0.1)
        self.t_speed = self.t("speed.")
        self.t_res = self.t("researchers sent")
        self.t_12k = self.t("twelve thousand")
        self.t_longer = self.t("and the longer")
        self.t_eight = self.t("first eight months")
        self.t_start = self.t("so start now")
        self.t_tell = self.t("tell your old coworkers")
        self.t_explain = self.t("and explain the layoff")
        self.t_note = self.t("my team was cut")
        self.quest(self.t("your quest this week"), "10 MESSAGES", self.end("jobs.") + 0.15)
        self.t_ten = self.t("ten people")
        for t, k in [(self.t_speed, "stamp"), (self.t_res, "pop"), (self.t_longer - 0.2, "whoosh"), (self.t_eight, "pop"),
                     (self.t_start, "pop"), (self.t_tell, "type"), (self.t_explain, "pop"), (self.t_note, "type")]:
            self.cue(t, k)
        for i in range(8):
            self.cue(self.t_12k + 0.1 * i, "tick", 0.4)
        for i in range(10):
            self.cue(self.t_ten + 0.12 * i, "tick", 0.5)
        self.source("Kroft, Lange & Notowidigdo, 2013", self.t_res, self.t_start)
        self.note_words = self.w.words[self.w.find("my team was cut")[0]:self.w.find("before that")[1] + 1]

    def draw(self, f, t):
        self.draw_intro(f, t)
        x = self.char_in_x(t)
        if t < self.t_start:
            put_feet(f, character("laidoff"), x)
        else:
            sq = 1 - 0.06 * math.sin(math.pi * prog(t, self.t_start, 0.3))
            put_feet(f, character("laidoff-phone"), x + 60, FEET_Y, sx=sq)
        if self.t_speed <= t < self.t_res + 0.3:
            k = ease(prog(t, self.t_speed, 0.12))
            out = prog(t, self.t_res, 0.3)
            put(f, stamp_image("SPEED", GOLD_TEXT, 110), 1200, 420, s=1.8 - 0.8 * k, alpha=k * (1 - out))
        if self.t_res <= t < self.t_longer:
            n = int(12000 * ease(prog(t, self.t_12k, 0.8)) / 100) * 100
            out = ease_in(prog(t, self.t_longer - 0.25, 0.25))
            put(f, counter_image(f"{n:,}", None, "FAKE RESUMES SENT"), 1200, 420 - 700 * out,
                s=ease_back(prog(t, self.t_res, 0.3)))
        if self.t_longer - 0.2 <= t < self.t_start + 0.3:
            out = ease_in(prog(t, self.t_start, 0.3))
            p = int(100 * prog(t, self.t_longer, self.end("months.") - self.t_longer))
            put(f, line_chart(p, t >= self.t_eight), 1230, 420 + 900 * out, s=ease_back(prog(t, self.t_longer - 0.2, 0.35)))
        if self.t_explain <= t < self.t_quest + 0.3:
            out = ease_in(prog(t, self.t_quest, 0.3))
            said = sum(1 for w in self.note_words if t >= w["start"])
            words = [w["text"].upper() for w in self.note_words]
            line1 = " ".join(words[:7][:said])
            line2 = " ".join(words[7:][:max(0, said - 7)])
            card = text_card((line1 or " ", line2 or " "), 40, header="ONE CALM SENTENCE", header_color=GOLD_TEXT,
                             fill=NOTE, min_w=900)
            put(f, card, 1220, 430 - 900 * out, s=ease_back(prog(t, self.t_explain, 0.3)), rot=1.5)
        if t >= self.t_quest:
            self.draw_quest(f, t, 300)
            if t >= self.t_ten:
                n = min(10, int(prog(t, self.t_ten, 1.25) * 10 + 0.0001))
                put(f, counter_image(n, 10, "MESSAGES SENT", GREEN_TEXT if n == 10 else INK), 1200, 560,
                    s=ease_back(prog(t, self.t_ten, 0.3)))

    def stills(self):
        return [1.9, self.t_speed + 0.4, self.t_12k + 1.0, self.t_eight + 0.8, self.t_tell + 0.5, self.end("before that") + 0.1,
                self.t_done + 0.4]


# ---------- 6. The plug: LandedBy ----------

WAITLIST = "JOIN THE WAITLIST · LANDEDBY.COM"
COMMENT_CTA = "COMMENT “LANDED” · WE'LL DM YOU THE LINK"


def instagram():
    """The Instagram cut adds a comment-to-DM prompt (an auto-DM tool answers "LANDED" with the link)."""
    return os.environ.get("EP_PLATFORM") == "instagram"


class S06Plug(Scene):
    clip = "06_product-plug"
    gap = 0.8
    highlights = (("again", "*"), ("and again", "*"), ("the grind", "*"), ("burns people out", "*"),
                  ("landed by", "^"), ("applies for you", "+"), ("you do the quests", "+"), ("it does the grind", "+"),
                  ("join the waitlist now", "+"))
    subs = (("landed by", ("LANDEDBY", "")),)

    def setup(self):
        self.t_find = self.t("find new jobs")
        self.t_rewrite = self.t("rewrite your resume")
        self.t_hit = self.t("hit apply")
        self.t_again = [self.t("again."), self.t("and again")]
        self.t_grind = self.t("that's the grind")
        self.t_build = self.t("so we're building")
        self.t_on = self.end("landed by") - 0.05
        self.t_steps = [self.t("it finds jobs"), self.t("tailors your resume"), self.t("and applies for you")]
        self.t_quests = self.t("you do the quests")
        self.t_wait = self.t("it's not open yet")
        self.n0 = None
        for t, k in [(0.0, "whoosh"), (self.t_find, "pop"), (self.t_rewrite, "pop"), (self.t_hit, "click"),
                     (self.t_again[0], "stamp"), (self.t_again[1], "stamp"), (self.t_grind, "error"),
                     (self.t_build - 0.1, "whoosh"), (self.t_build + 0.2, "pop"), (self.t_on, "levelup"),
                     (self.t_quests, "whoosh"), (self.t_wait, "pop"), (self.t("join the waitlist"), "ding")]:
            self.cue(t, k)
        for i, ts in enumerate(self.t_steps):
            self.cue(ts, "pop")
            self.cue(ts + 0.45, "tick", 0.7)
        for i in range(10):
            self.cue(self.t_on + 0.25 + 0.12 * i, "tick", 0.35)

    def count(self, t):
        base = self.grind_count(0)
        if t < self.t_on:
            return base + int(t / 4)
        return base + int(self.t_on / 4) + int(min(t - self.t_on, 6) ** 1.6 * 25)

    def draw(self, f, t):
        # Hiro: worn out by the grind, then back on his quests
        if t < self.t_quests:
            put_feet(f, character("shocked" if t >= self.t_grind else "thinking"), lerp(-320, 380, ease(prog(t, 0, 0.45))))
        else:
            put_feet(f, character("hands-in-pockets"), 380, FEET_Y - math.sin(math.pi * prog(t, self.t_quests, 0.3)) * 20)
        # the counter: from the corner to center stage
        k = ease_io(prog(t, 0.0, 0.5))
        cx, cy, sc = lerp(W - 150, 1250, k), lerp(970, 230, k), lerp(0.5, 1.0, k)
        if t >= self.t_on:
            sc *= 1 + 0.06 * math.sin(min(t - self.t_on, 6) * 12) * (1 - prog(t, self.t_on + 5, 1))
        racing = t >= self.t_on
        put(f, counter_image(self.count(t), None, "APPLICATIONS SENT", GREEN_TEXT if racing else RED), cx, cy, s=sc)
        # the grind: the steps you repeat by hand, again and again
        if t < self.t_build:
            out = ease_in(prog(t, self.t_build - 0.25, 0.25))
            for i, (ts, txt) in enumerate(zip((self.t_find, self.t_rewrite, self.t_hit),
                                              ("FIND JOBS", "REWRITE RESUME + COVER LETTER", "HIT APPLY"))):
                if t >= ts:
                    put(f, step_pill(txt, False), 1250, 430 + i * 110 + 900 * out, s=ease_back(prog(t, ts, 0.3)))
            spin = int(((t * 3) % 7) * 10)
            put(f, stopwatch(spin), 760, 300 + 900 * out, s=0.5)
            for j, (ta, txt) in enumerate(zip(self.t_again, ("AGAIN.", "AND AGAIN."))):
                if t >= ta:
                    kk = ease(prog(t, ta, 0.12))
                    put(f, stamp_image(txt, RED, 64, [-8, 7][j]), 1700, [420, 560][j] + 900 * out,
                        s=1.8 - 0.8 * kk, alpha=kk)
            if t >= self.t_grind:
                kk = ease(prog(t, self.t_grind, 0.12))
                put(f, stamp_image("THE GRIND", RED, 90, -6), 1250, 790 + 900 * out, s=1.8 - 0.8 * kk, alpha=kk)
        # LandedBy: the AUTO-APPLY toggle flips on, the three steps tick themselves
        if t >= self.t_build:
            kin = ease_back(prog(t, self.t_build + 0.2, 0.35))
            put(f, tag_pill("LANDEDBY", GOLD, 40, INK), 1250, 350, s=kin)
            put(f, toggle_image(t >= self.t_on), 1250, 455, s=kin)
            for i, (ts, txt) in enumerate(zip(self.t_steps, ("FIND JOBS THAT FIT", "TAILOR RESUME + COVER LETTER",
                                                             "APPLY FOR YOU"))):
                if t >= ts:
                    put(f, step_pill(txt, t >= ts + 0.45), 1250, 590 + i * 82, s=ease_back(prog(t, ts, 0.3)) * 0.85)
        if t >= self.t_wait:
            k2 = ease_back(prog(t, self.t_wait, 0.35))
            text = COMMENT_CTA if instagram() and t >= self.t("the link is in") else WAITLIST
            put(f, banner_image(text, 46 if text == WAITLIST else 40), 1250, 870 - 60 * (1 - k2))

    def hud(self, f, t):  # the steps sit where the corner counter would; captions as usual
        Scene.hud(self, f, t)

    def stills(self):
        return [self.t_rewrite + 0.6, self.t_grind + 0.5, self.t_on + 0.6, self.t_steps[2] + 0.8, self.t_wait + 1.0,
                self.span - 0.4]


class S12bWaitlist(Scene):
    clip = "12b_cta-service-line"
    gap = 0.4
    highlights = (("grind on auto", "+"), ("landed by", "^"), ("waitlist", "+"))
    subs = (("landed by", ("LANDEDBY", "")),)

    def setup(self):
        self.cue(0.0, "pop")
        self.cue(0.35, "levelup", 0.6)
        self.cue(self.t("waitlist"), "pop")

    def draw(self, f, t):
        put_feet(f, character("determined-blue"), 520)
        put(f, toggle_image(t >= 0.35), 1250, 380, s=ease_back(prog(t, 0.0, 0.3)))
        put(f, banner_image(WAITLIST, 46), 1250, 600, s=ease_back(prog(t, self.t("waitlist"), 0.3)))
        if instagram():
            put(f, banner_image(COMMENT_CTA, 38, WHITE, RED), 1250, 700, s=ease_back(prog(t, self.t("waitlist") + 0.4, 0.3)))

    def stills(self):
        return [1.0, self.span - 0.3]


# ---------- 7. Type 4: The Gap Returner ----------

class S07Returner(TypeScene):
    clip = "07_type4-the-gap-returner"
    gap = 1.1
    type_n, title, face = 4, "THE GAP RETURNER", "returner"
    done_before = (1, 2, 3)
    highlights = (("hole in your resume", "*"), ("it's normal", "+"), ("sixty-two percent", "+"), ("don't hide the gap", "+"),
                  ("one honest line", "+"), ("something new", "^"))
    subs = (("sixty-two percent", ("62%", "")),)

    def setup(self):
        self.t_type = self.t("type four")
        self.setup_intro(self.t_type, self.t("you stepped away") + 1.6)
        self.t_hole = self.t("now there's a hole")
        self.t_normal = self.t("normal.")
        self.t_survey = self.t("when linkedin surveyed")
        self.t_62 = self.t("sixty-two percent")
        self.t_section = self.t("and linkedin now has")
        self.t_justfor = self.t("just for it")
        self.t_hide = self.t("so don't hide")
        self.t_name = self.t("name it in one")
        self.t_refresh = self.t("and then refresh")
        self.quest(self.t("your quest this week"), "1 HONEST SENTENCE", self.end("sentence.") + 0.15)
        for t, k in [(0.0, "pop"), (self.t("you stepped away"), "whoosh"), (self.t_hole, "pop"), (self.t_normal, "stamp"),
                     (self.t_survey, "whoosh"),
                     (self.t_62 + 0.2, "pop"), (self.t_section, "pop"), (self.t_justfor, "ding"), (self.t_hide, "whoosh"),
                     (self.t_name, "pop"), (self.t_refresh + 0.3, "ding")]:
            self.cue(t, k)
        for i in range(8):
            self.cue(self.t_62 + 0.12 * i, "tick", 0.35)
        self.source("LinkedIn, 2022", self.t_survey, self.t_hide)

    def draw(self, f, t):
        if t < self.t_type + 0.3:  # "okay, back to the types": the grid, three done
            out = ease_in(prog(t, self.t_type, 0.3))
            if out < 1:
                grid(f, t, 0.0, faces=(1, 2, 3), ticks=(1, 2, 3), scale=1 - 0.4 * out)
        self.draw_intro(f, t)
        put_feet(f, character("returner"), self.char_in_x(t, self.t("you stepped away")))
        if self.t_hole <= t < self.t_survey + 0.3:
            out = ease_in(prog(t, self.t_survey, 0.3))
            pulse = 1 + 0.02 * math.sin(t * 7)
            put(f, timeline_image(0), 1250, 470 + 900 * out, s=ease_back(prog(t, self.t_hole, 0.3)) * pulse)
            if t >= self.t_normal:
                k = ease(prog(t, self.t_normal, 0.12))
                put(f, stamp_image("NORMAL", GREEN_TEXT, 90), 1300, 260 - 700 * out, s=1.8 - 0.8 * k, alpha=k)
        if self.t_survey <= t < self.t_hide + 0.3:
            out = ease_in(prog(t, self.t_hide, 0.3))
            slide = ease_io(prog(t, self.t_section, 0.4))
            lit = int(31 * ease(prog(t, self.t_62, 1.0)))
            put(f, crowd(lit), lerp(1050, 820, slide), 450 + 900 * out, s=ease_back(prog(t, self.t_survey, 0.35)) * lerp(1, 0.75, slide))
            if t >= self.t_62 + 0.2:
                put(f, text_img("62%", 170, GREEN_TEXT), lerp(1620, 820, slide), lerp(450, 160, slide) + 900 * out,
                    s=ease_back(prog(t, self.t_62 + 0.2, 0.3)) * lerp(1, 0.55, slide))
            if t >= self.t_section:
                put(f, profile_card(t >= self.t_justfor), 1430, 450 + 900 * out, s=ease_back(prog(t, self.t_section, 0.3)))
        if self.t_hide <= t < self.t_quest + 0.3:
            out = ease_in(prog(t, self.t_quest, 0.3))
            state = 2 if t >= self.t_refresh + 0.3 else 1 if t >= self.t_name else 0
            put(f, timeline_image(state), 1250, 520 + 900 * out, s=ease_back(prog(t, self.t_hide, 0.3)))
        if t >= self.t_quest:
            self.draw_quest(f, t, 330)

    def stills(self):
        return [0.8, self.t_type + 0.6, self.t_type + 2.0, self.t_normal + 0.5, self.t_62 + 1.4, self.t_justfor + 0.4,
                self.t_refresh + 0.8, self.t_done + 0.4]


# ---------- 8. Type 5: The Overqualified ----------

class S08Overqualified(TypeScene):
    clip = "08_type5-the-overqualified"
    gap = 1.1
    type_n, title, face = 5, "THE OVERQUALIFIED", "overqualified"
    done_before = (1, 2, 3, 4)
    highlights = (("we went with someone else", "*"), ("bored", "*"), ("expensive", "*"), ("gone in six months", "*"),
                  ("answer that before they ask", "+"), ("trim your resume", "+"), ("this level", "^"))
    subs = (("six months", ("6", "MONTHS")), ("two sentences", ("2", "SENTENCES")))

    def setup(self):
        self.setup_intro(0.2, self.t("you've done more") + 0.6)
        self.t_else = self.t("we went with")
        self.t_worry = self.t("hiring managers often")
        self.t_b = [self.t("bored"), self.t("expensive"), self.t("gone in six")]
        self.t_answer = self.t("so answer that")
        self.t_a = [self.t("company,"), self.t("mission,"), self.t("better balance")]
        self.t_trim = self.t("then trim")
        self.t_need = self.t("you don't need")
        self.t_prove = self.t("just the ones")
        self.quest(self.t("your quest this week"), "2 SENTENCES", self.end("application.") + 0.15)
        for t, k in [(self.t_else, "pop"), (self.t_worry, "whoosh"), (self.t_trim, "whoosh"), (self.t_need, "whoosh"),
                     (self.t_prove, "ding")]:
            self.cue(t, k)
        for tb in self.t_b:
            self.cue(tb, "pop")
        for ta in self.t_a:
            self.cue(ta, "burst")

    def draw(self, f, t):
        self.draw_intro(f, t)
        put_feet(f, character("overqualified"), self.char_in_x(t))
        if self.t_else <= t < self.t_worry + 0.3:
            out = ease_in(prog(t, self.t_worry, 0.3))
            card = text_card(("*WE WENT WITH*", "*SOMEONE ELSE.*"), 50, header="RE: YOUR APPLICATION", header_color=RED)
            put(f, card, 1250, 430 - 800 * out, s=ease_back(prog(t, self.t_else, 0.3)))
        if self.t_worry <= t < self.t_trim + 0.3:
            out = ease_in(prog(t, self.t_trim, 0.4))
            mx = lerp(2200, 1700, ease(prog(t, self.t_worry, 0.5))) + 700 * out
            put_feet(f, tinted(SIL + "hiring-manager_v1.png", 690, INK), mx)
            for i, (kind, (bx, by)) in enumerate(zip(("bored", "money", "leave"), ((1010, 360), (1220, 220), (1430, 360)))):
                if t < self.t_b[i]:
                    continue
                if t < self.t_a[i]:
                    put(f, thought_bubble(kind), bx + 700 * out, by, s=ease_back(prog(t, self.t_b[i], 0.3)))
                else:
                    k = prog(t, self.t_a[i], 0.25)
                    if k < 1:
                        put(f, thought_bubble(kind), bx, by, s=1 + 0.5 * k, alpha=1 - k)
                        put(f, burst(120), bx, by, s=0.5 + k, alpha=1 - k)
        if self.t_trim <= t < self.t_quest + 0.3:
            out = ease_in(prog(t, self.t_quest, 0.3))
            k_in = ease_back(prog(t, self.t_trim, 0.35))
            trim = ease_io(prog(t, self.t_need, 0.6))
            settle = ease(prog(t, self.t_prove, 0.4))
            for i in range(8):
                keep = i in (0, 3, 6)
                y = 820 - i * 78 * k_in
                x = 1250 + (i % 2) * 14
                if keep:
                    j = (0, 3, 6).index(i)
                    y = lerp(y, 700 - j * 130, settle)
                    put(f, certificate(i, 420, 116), x, y + 900 * out)
                    if t >= self.t_prove:
                        put(f, check_badge(), x + 230, y + 900 * out, s=ease_back(prog(t, self.t_prove + 0.1 * j, 0.3)))
                else:
                    put(f, certificate(i, 420, 116), x + 1100 * trim * (1 if i % 2 else -0.4), y - 300 * trim + 900 * out,
                        alpha=1 - trim, rot=25 * trim * (1 if i % 2 else -1))
        if t >= self.t_quest:
            self.draw_quest(f, t, 300)

    def stills(self):
        return [1.9, self.t_else + 0.6, self.t_b[2] + 0.5, self.t_a[1] + 0.1, self.t_need + 0.3, self.t_prove + 0.8,
                self.t_done + 0.4]


@lru_cache(None)
def check_badge(s=64):
    img = Image.new("RGBA", (s + 8, s + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, s + 4, s + 4), fill=GREEN, outline=INK, width=5)
    check_mark(d, s / 2 + 4, s / 2 + 4, s * 0.6, WHITE)
    return img


# ---------- 9. Type 6: The Perfect-on-Paper (and the level-up) ----------

class S09Perfect(TypeScene):
    clip = "09_type6-the-perfect-on-paper"
    gap = 3.6
    type_n, title, face = 6, "THE PERFECT-ON-PAPER", "perfect"
    done_before = (1, 2, 3, 4, 5)
    highlights = (("hardest type", "*"), ("perfect on paper", "^"), ("almost no callbacks", "*"), ("invisible", "*"),
                  ("account manager", "+"), ("never show up", "*"), ("about ten times the interview rate", "+"),
                  ("not a guarantee", "^"), ("mirror the title", "+"), ("true for you", "^"))
    subs = (("about ten times", ("ABOUT", "10×", "")),)

    def setup(self):
        self.t_type = self.t("type six")
        self.setup_intro(self.t_type, self.t("great experience") - 0.1)
        self.t_great = self.t("great experience")
        self.t_rows = [self.t_great, self.t("clean resume"), self.t("the right skills"), self.t("almost no callbacks")]
        self.t_invis = self.t("invisible.")
        self.t_says = self.t("your resume says")
        self.t_acct = self.t("account manager")
        self.t_never = self.t("so you never show up")
        self.t_jobscan = self.t("jobscan")
        self.t_ten = self.t("got about ten times")
        self.t_link = self.t("that's a link")
        self.t_mirror = self.t("so mirror the title")
        self.t_snap = self.t_mirror + 0.9
        self.quest(self.t("your quest this week"), "MATCH THE TITLE", self.end("resume.", after=44) + 0.15)
        self.t_level = self.dur + 1.0
        for t, k in [(0.0, "alarm"), (self.t_rows[0] - 0.2, "pop"), (self.t_rows[3], "error"), (self.t_invis, "ghost"),
                     (self.t_says, "pop"), (self.t_acct, "pop"), (self.t_never, "whoosh"), (self.t_never + 0.3, "type"),
                     (self.t_jobscan, "whoosh"), (self.t_ten, "rise"), (self.t_link, "pop"), (self.t_mirror, "pop"),
                     (self.t_mirror + 0.4, "flip"), (self.t_snap, "ding"), (self.t_level, "pop"),
                     (self.t_level + 0.55, "levelup")]:
            self.cue(t, k)
        for tr in self.t_rows[:3]:
            self.cue(tr + 0.1, "tick", 0.6)
        self.cue(self.t_invis, "stamp", 0.7)
        for i in range(6):
            self.cue(0.08 * i, "pop", 0.35)
        self.source("Jobscan, State of the Job Search", self.t_jobscan, self.t_mirror)

    def draw(self, f, t):
        if t < self.t_type + 0.3:  # "remember how I said…": the grid, card 6 still glowing red
            out = ease_in(prog(t, self.t_type, 0.3))
            if out < 1:
                grid(f, t, 0.0, faces=(1, 2, 3, 4, 5), ticks=(1, 2, 3, 4, 5), red=6, flicker_t=self.t("this is it"),
                     scale=1 - 0.4 * out)
        self.draw_intro(f, t)
        # Hiro: fades to a ghost on "invisible", snaps back on "mirror the title"; levels up after the quest
        alpha = 1.0
        if self.t_invis <= t < self.t_snap:
            alpha = 1 - 0.7 * ease(prog(t, self.t_invis, 0.5))
        x = self.char_in_x(t)
        if t >= self.t_level + 0.55:
            put_feet(f, character("determined-blue"), x)
        else:
            put_feet(f, character("perfect"), x, alpha=alpha)
        if self.t_snap <= t < self.t_snap + 0.5:
            k = prog(t, self.t_snap, 0.5)
            ring = Image.new("RGBA", (500, 820), (0, 0, 0, 0))
            ImageDraw.Draw(ring).ellipse((10, 10, 490, 810), outline=GREEN + (255,), width=18)
            put(f, ring, x, FEET_Y - 360, s=0.8 + 0.4 * k, alpha=1 - k)
        # on paper: everything ticked except callbacks
        if self.t_rows[0] - 0.2 <= t < self.t_says + 0.3:
            out = ease_in(prog(t, self.t_says, 0.3))
            ticks = tuple((2 if i == 3 else 1) if t >= self.t_rows[i] + 0.1 else 0 for i in range(4))
            card = checklist_card(("EXPERIENCE", "CLEAN RESUME", "THE RIGHT SKILLS", "CALLBACKS"), ticks, "ON PAPER")
            put(f, card, 1250, 440 - 900 * out, s=ease_back(prog(t, self.t_rows[0] - 0.2, 0.3)))
            if t >= self.t_invis:
                k = ease(prog(t, self.t_invis, 0.12))
                put(f, stamp_image("INVISIBLE", RED, 80), 1260, 760 - 900 * out, s=1.8 - 0.8 * k, alpha=k)
        # resume title vs posting title
        if self.t_says <= t < self.t_never + 0.3:
            out = ease_in(prog(t, self.t_never, 0.3))
            put(f, text_card(("CLIENT SUCCESS LEAD",), 48, header="YOUR RESUME", min_w=700), 1200, 300 - 900 * out,
                s=ease_back(prog(t, self.t_says, 0.3)))
            if t >= self.t_acct:
                put(f, text_img("≠", 110, RED), 1200, 470 - 900 * out, s=ease_back(prog(t, self.t_acct, 0.3)))
                put(f, text_card(("ACCOUNT MANAGER",), 48, header="EVERY POSTING", header_color=BLUE, min_w=700),
                    1200, 640 - 900 * out, s=ease_back(prog(t, self.t_acct, 0.3)))
        # the recruiter's search scrolls past him
        if self.t_never <= t < self.t_jobscan + 0.3:
            out = ease_in(prog(t, self.t_jobscan, 0.3))
            typed = "account manager"[:int(15 * prog(t, self.t_never + 0.3, 0.7))]
            put(f, search_bar(typed, caret=int(t * 3) % 2 == 0), 1180, 190 - 400 * out)
            scroll = (t - self.t_never) * 260
            for i in range(8):
                y = 900 + i * 110 - scroll
                if 260 < y < 900:
                    put(f, result_row(i), 1180, y, alpha=min(1.0, (y - 260) / 80, (900 - y) / 80) * (1 - out))
        # Jobscan bars
        if self.t_jobscan <= t < self.t_mirror + 0.3:
            out = ease_in(prog(t, self.t_mirror, 0.3))
            p = int(100 * ease(prog(t, self.t_ten, 0.9)))
            put(f, bars_image(p), 1220, 420 + 900 * out, s=ease_back(prog(t, self.t_jobscan, 0.35)))
            if t >= self.t_link:
                put(f, tag_pill("A LINK, NOT A GUARANTEE", GOLD, 32, INK), 1220, 790 + 900 * out,
                    s=ease_back(prog(t, self.t_link, 0.3)))
        # mirror the title (a card flip)
        if self.t_mirror <= t < self.t_quest + 0.3:
            out = ease_in(prog(t, self.t_quest, 0.3))
            k = prog(t, self.t_mirror + 0.4, 0.3)
            img = text_card(("~CLIENT SUCCESS LEAD~",), 52, header="YOUR RESUME", min_w=760) if k < 0.5 else \
                text_card(("+ACCOUNT MANAGER+",), 52, header="YOUR RESUME", min_w=760)
            if 0 < k < 1:
                img = img.resize((max(1, int(img.width * max(abs(math.cos(math.pi * k)), 0.02))), img.height), Image.BILINEAR)
            put(f, img, 1220, 460 + 900 * out, s=ease_back(prog(t, self.t_mirror, 0.3)))
        if self.t_quest <= t < self.t_level + 0.2:
            out = ease_in(prog(t, self.t_level - 0.1, 0.3))
            if out < 1:
                put(f, quest_banner(self.quest_text, t >= self.t_done), 1180,
                    lerp(-150, 330, ease_back(prog(t, self.t_quest, 0.4))) - 500 * out)
        # level-up: gray badge pops, flips to blue with a gold burst
        if t >= self.t_level:
            k = ease_back(prog(t, self.t_level, 0.35))
            flip = prog(t, self.t_level + 0.4, 0.3)
            b = badge_card(0) if flip < 0.5 else badge_card(1)
            sx = abs(math.cos(math.pi * flip))
            bimg = scaled(b, 0.54 * k, fast=True)
            if 0 < flip < 1:
                bimg = bimg.resize((max(1, int(bimg.width * max(sx, 0.02))), bimg.height), Image.BILINEAR)
            if flip >= 0.5:
                g = prog(t, self.t_level + 0.55, 0.8)
                put(f, burst(300), 1250, 540, s=0.6 + 0.6 * ease(g), alpha=1 - 0.5 * g, rot=-40 * (t - self.t_level))
            put(f, bimg, 1250, 540)
            if flip >= 0.5:
                put(f, banner_image("LEVEL UP!", 60), 1250, 150, s=ease_back(prog(t, self.t_level + 0.55, 0.3)))

    def stills(self):
        return [1.0, self.t_type + 0.6, self.t_rows[3] + 0.4, self.t_invis + 0.7, self.t_acct + 0.6, self.t_never + 1.2,
                self.t_link + 0.6, self.t_snap + 0.1, self.t_done + 0.4, self.t_level + 1.4]


# ---------- 10. Bonus: track your numbers ----------

class S10Numbers(Scene):
    clip = "10_bonus-track-your-numbers"
    highlights = (("track your numbers", "+"), ("no callbacks", "*"), ("no offers", "*"), ("which type you really are", "^"))

    def setup(self):
        self.t_track = self.t("track your numbers")
        self.t_lit = [self.t("applications sent"), self.t("callbacks,"), self.t("interviews.")]
        self.t_nocb = self.t("no callbacks")
        self.t_nooff = self.t("interviews but no offers")
        for t, k in [(0.1, "whoosh"), (self.t_track, "whoosh"), (self.t_nocb, "drop"), (self.t_nooff, "whoosh")]:
            self.cue(t, k)
        for tl in self.t_lit:
            self.cue(tl, "pop", 0.8)

    def draw(self, f, t):
        put_feet(f, character("thinking"), lerp(-320, 330, ease(prog(t, 0.1, 0.45))))
        if t >= self.t_track:
            lit = sum(1 for tl in self.t_lit if t >= tl)
            marker, label = (None, None)
            if t >= self.t_nooff:
                marker, label = 2, "INTERVIEW SKILLS"
            elif t >= self.t_nocb:
                marker, label = 1, "RESUME / TARGETING"
            put(f, funnel_image(lit, marker, label), 1250, 470, s=0.8 * ease_back(prog(t, self.t_track, 0.35)))

    def stills(self):
        return [self.t_lit[2] + 0.4, self.t_nocb + 0.8, self.t_nooff + 0.8]


# ---------- 11. A week you can copy ----------

class S11Week(Scene):
    clip = "11_a-week-you-can-copy"
    highlights = (("monday", "^"), ("tuesday to thursday", "^"), ("friday", "^"), ("twenty minutes a day", "+"))
    subs = (("two messages a day", ("2", "MESSAGES", "A", "DAY")), ("twenty minutes", ("20", "MINUTES")))

    def setup(self):
        tue = self.t("tuesday to thursday")
        self.t_days = [self.t("monday"), tue, tue + 0.25, tue + 0.5, self.t("friday"), self.end("adjust.") + 0.1,
                       self.end("adjust.") + 0.25]
        self.t_busy = self.t("busy week")
        self.t_min = self.t("that's about twenty")
        self.cue(0.1, "whoosh")
        for td in self.t_days:
            self.cue(td, "pop", 0.7)
        self.cue(self.t_busy, "pop")
        self.cue(self.t_min, "ding")

    def draw(self, f, t):
        filled = sum(1 for td in self.t_days if t >= td)
        shrink = ease_io(prog(t, self.t_busy - 0.2, 0.4))
        put(f, calendar_image(filled), 960, lerp(450, 360, shrink), s=ease_back(prog(t, 0.1, 0.4)) * lerp(1, 0.85, shrink))
        if t >= self.t_busy:
            put(f, text_card(("^BUSY WEEK?^ THE QUEST AND 2 MESSAGES A DAY",), 40), 650, 730, s=ease_back(prog(t, self.t_busy, 0.3)))
        if t >= self.t_min:
            put(f, tag_pill("≈ 20 MIN A DAY", GREEN, 46), 1570, 730, s=ease_back(prog(t, self.t_min, 0.3)))

    def stills(self):
        return [self.t_days[4] + 0.5, self.t_min + 0.6]


# ---------- 12a. Expectations ----------

class S12aExpect(Scene):
    clip = "12a_expectations"
    gap = 0.5
    highlights = (("few weeks", "^"), ("weeks, not days", "^"), ("start its quest", "+"))

    def setup(self):
        self.t_weeks = self.t("not days")
        self.t_tonight = self.t("so tonight")
        self.cue(0.05, "pop")
        self.cue(1.2, "whoosh", 0.5)
        self.cue(self.t_weeks, "stamp")

    def draw(self, f, t):
        nod = math.sin(math.pi * prog(t, self.t("judge it"), 0.4)) * 12
        put_feet(f, character("determined-blue"), lerp(960, 560, ease_io(prog(t, 1.2, 0.6))),
                 lerp(1700, FEET_Y, ease_back(prog(t, 0.05, 0.4))) + nod)
        if t >= self.t_weeks:
            k = ease(prog(t, self.t_weeks, 0.12))
            put(f, stamp_image("WEEKS, NOT DAYS", GOLD_TEXT, 76), 1300, 420, s=1.8 - 0.8 * k, alpha=k)

    def stills(self):
        return [1.0, self.t_weeks + 0.5]


# ---------- 12c. CTA close ----------

class S12cClose(Scene):
    clip = "12c_cta-close"
    gap = 3.2
    whip_out = False
    highlights = (("comment which type you are", "+"), ("follow", "^"), ("first boss", "*"), ("seven-second scan", "*"),
                  ("your arc starts now", "+"))
    subs = (("seven-second scan", ("7-SECOND", "SCAN")),)

    def setup(self):
        self.t_boss = self.t("the first boss")
        self.t_scan = self.t("the seven-second scan")
        self.t_arc = self.t("your arc starts now")
        self.cue(0.0, "pop", 0.6)
        for i in range(6):
            self.cue(0.05 + 0.08 * i, "pop", 0.4)
        for t, k in [(self.t_boss - 0.2, "whoosh"), (self.t_boss, "boss"), (self.t_scan, "rise"), (self.t_arc, "whoosh"),
                     (self.t_arc + 0.3, "pop"), (self.t_arc + 0.7, "pop")]:
            self.cue(t, k)

    def draw(self, f, t):
        if t < self.t_boss:
            out = ease_in(prog(t, self.t_boss - 0.25, 0.25))
            if out < 1:
                i = int(t / 0.45) % 6
                cx, cy = CARD_POS[i]
                cur = (cx + 70, cy + 90) if int(t * 4) % 2 == 0 or t > 1.0 else None
                fy = -900 * out
                put(f, banner_image("WHICH ONE ARE YOU?"), 960, 80 + fy)
                for j, (x, y) in enumerate(CARD_POS):
                    k = ease_back(prog(t, 0.05 + 0.08 * j, 0.25))
                    img = card_image(j + 1, face=FACES[j], outline=GREEN if j == i else None)
                    put(f, img, x, y + fy, s=0.6 + 0.4 * k)
                if cur:
                    put(f, cursor_image(), cur[0], cur[1] + fy)
        if self.t_boss - 0.2 <= t < self.t_arc + 0.3:
            out = ease_in(prog(t, self.t_arc, 0.3))
            shake = math.sin(t * 60) * 6 * (1 - prog(t, self.t_boss, 0.4))
            put(f, boss_stopwatch(440), 960 + shake - 1400 * out, lerp(1400, 520, ease(prog(t, self.t_boss - 0.2, 0.4))))
            put(f, boss_bar(int(100 * ease(prog(t, self.t_scan, 0.6)))), 960 - 1400 * out, 150,
                alpha=prog(t, self.t_boss, 0.3))
        if t >= self.t_arc:
            put_feet(f, character("determined-blue"), lerp(2300, 1480, ease(prog(t, self.t_arc, 0.45))))
            put(f, speech_bubble("COMMENT YOUR TYPE", 64, tail="right"), 760, 380, s=ease_back(prog(t, self.t_arc + 0.3, 0.35)))
            put(f, banner_image(WAITLIST, 40), 760, 600, s=ease_back(prog(t, self.t_arc + 0.7, 0.35)))
            if instagram():
                put(f, banner_image(COMMENT_CTA, 34, WHITE, RED), 760, 690, s=ease_back(prog(t, self.t_arc + 1.1, 0.35)))

    def stills(self):
        return [1.2, self.t_scan + 0.8, self.span - 1.0]


SCENES = [S01Hook, S02Seven, S03NewGrad, S04Switcher, S05LaidOff, S06Plug, S07Returner, S08Overqualified, S09Perfect,
          S10Numbers, S11Week, S12aExpect, S12bWaitlist, S12cClose]


def timeline():
    """Builds every scene and its global start time."""
    scenes, t = [], 0.0
    for cls in SCENES:
        sc = cls()
        sc.start = t
        scenes.append(sc)
        t += sc.span
    Scene.grind_t0 = next(sc.start for sc in scenes if isinstance(sc, S03NewGrad))
    return scenes, t


def section_id(sc):
    return sc.clip.split("_")[0]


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
    ap.add_argument("--sections", help="comma-separated section ids (01,02,…,12c); default all")
    ap.add_argument("--stills", help="save key-frame PNGs here instead of rendering video")
    ap.add_argument("--out", default=None, help="default: export/ep01_v2.mp4 (export/ep01_v2_instagram.mp4 for --platform instagram)")
    ap.add_argument("--platform", choices=["all", "instagram"], default="all",
                    help="instagram adds the 'Comment LANDED' prompt (only where an auto-DM tool answers it)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--audio-only", action="store_true", help="rebuild the soundtrack and re-mux build/video.mp4")
    args = ap.parse_args()
    os.environ["EP_PLATFORM"] = args.platform  # the section workers inherit it
    args.out = args.out or str(EP / ("export/ep01_v2_instagram.mp4" if args.platform == "instagram" else "export/ep01_v2.mp4"))
    if args.platform == "instagram":
        global BUILD
        BUILD = BUILD / "instagram"

    scenes, total = timeline()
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

    # the soundtrack, from the same cue list
    cues = [(sc.start + t, kind, gain) for sc in scenes for t, kind, gain in sc.cues]
    voice = [(sc.start, AUDIO / f"{sc.clip}.mp3") for sc in scenes]
    (BUILD / "cues.json").write_text(json.dumps({"total": total, "voice": [(s, str(p)) for s, p in voice],
                                                 "cues": cues}, indent=1), encoding="utf-8")
    if want:  # a partial render: mux each section with its slice of the soundtrack for review
        mix = sound.build_mix(voice, cues, total, BUILD / "mix.wav")
        for i, out in jobs:
            sc = scenes[i]
            final = BUILD / f"sec_{section_id(sc)}_av.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-ss", f"{sc.start:.3f}", "-t", f"{sc.span:.3f}",
                            "-i", str(mix), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)],
                           check=True)
            print(f"  {final}")
        return

    listing = BUILD / "sections.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for _, p in jobs), encoding="utf-8")
    video = BUILD / "video.mp4"
    if not args.audio_only:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                        str(video)], check=True)
    mix = sound.build_mix(voice, cues, total, BUILD / "mix.wav")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(mix), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    "-shortest", str(out)], check=True)
    lufs, peak = sound.measure(out)
    print(f"wrote {out} in {time.time() - t0:.0f} s: {total:.1f} s, {lufs} LUFS, true peak {peak} dBFS")


if __name__ == "__main__":
    main()
