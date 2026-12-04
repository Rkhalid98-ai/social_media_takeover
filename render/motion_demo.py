"""Limited-animation test: Hiro animated in code from approved cutouts only (no AI video, $0).

v2 (2026-12-04): a living idle (`alive`: breathing, weight shift, root-to-tip hair, blazer flutter, 30 fps),
anti-aliased effects, a contact shadow, a bloom pass and the HQ encode (x264 tune=animation, crf 16).

6 seconds in the arena: idle (hair in the wind, body lean) → anticipation (squash, pull back, charge) →
smear frames into the strike pose with afterimages → impact (hair whips back and springs, boss hit) →
smear back to the stance, landing squash → idle. Drawn on twos (12 fps) like TV anime.

usage:
    python render/motion_demo.py            # → review/motion/motion_demo_v2.mp4 (+ a frame strip)
"""
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F401,F403
import sound  # noqa: E402

OUT = ROOT / "review/motion"
DUR = 6.0
X0, X1 = 400, 720                      # stance spot, lunge spot
T_ANT, T_SMEAR, T_HIT, T_BACK, T_LAND = 2.3, 2.7, 2.83, 4.3, 4.5
BOSS = (1450, 430)


def spring(t, t0, amp, freq=3.2, decay=4.0):
    """A damped spring kick: amp at t0, oscillating back to 0."""
    if t < t0:
        return 0.0
    d = t - t0
    return amp * math.exp(-decay * d) * math.cos(2 * math.pi * freq * d)


def put_scaled_feet(f, img, cx, sx=1.0, sy=1.0, alpha=1.0):
    if abs(sx - 1) > 0.003 or abs(sy - 1) > 0.003:
        img = img.resize((max(1, int(img.width * sx)), max(1, int(img.height * sy))), Image.BILINEAR)
    put_feet(f, img, cx, alpha=alpha)


def frame(t):
    f = arena_background(7, *BOSS).copy()
    tq = on_twos(t)
    # the boss: bob, knockback and a white-hot frame on the hit
    kb = 70 * math.exp(-5 * (t - T_HIT)) if t >= T_HIT else 0
    hurt = T_HIT <= t < T_HIT + 0.1
    put(f, boss(500, 10, hurt), BOSS[0] + kb, BOSS[1] + 14 * math.sin(t * 2.2))

    # contact shadow (follows the character)
    sx_ = X0 if t < T_SMEAR else X1 if t < T_BACK else X0
    if T_SMEAR <= t < T_HIT:
        sx_ = lerp(X0 - 60, X1, ease(prog(t, T_SMEAR, T_HIT - T_SMEAR)))
    elif T_BACK <= t < T_LAND:
        sx_ = lerp(X1, X0, ease_io(prog(t, T_BACK, T_LAND - T_BACK)))
    ground_shadow(f, sx_, 340)
    if t < T_ANT:                                           # idle: alive, smooth 30 fps
        put_feet(f, alive("stance-blue", CHAR_H, t, lit=True), X0)
    elif t < T_SMEAR:                                       # anticipation: squash and pull back
        k = ease_io(prog(t, T_ANT, T_SMEAR - T_ANT))
        img = alive("stance-blue", CHAR_H, t, wind_amp=12, lit=True)
        put_scaled_feet(f, img, X0 - 60 * k, sx=1 + 0.05 * k, sy=1 - 0.07 * k)
        sparkles(f, t * 2, X0 - 60 * k, FEET_Y - 380, 260, 14, color=GREEN)
    elif t < T_HIT:                                         # smear frames into the strike
        k = prog(on_twos(t, 30), T_SMEAR, T_HIT - T_SMEAR)
        x = lerp(X0 - 60, X1, ease(k))
        img = rim_lit("strike-blue", CHAR_H)
        sm, (ox, oy) = smear(img, (X1 - X0) * (1 - k * 0.6), 0, copies=8, fade=0.55)
        f.alpha_composite(sm, (int(x - img.width / 2 - ox), int(FEET_Y - img.height - oy)))
    elif t < T_BACK:                                        # the strike, held, hair whipping back
        o = 1 + 0.05 * math.exp(-12 * (t - T_HIT))          # overshoot settle
        whip = 22 + spring(t, T_HIT, 26)
        img = alive("strike-blue", CHAR_H, t, wind_amp=6, shift=1.5, whip=whip, lit=True)
        for i, gx in enumerate((X0 + 40, X0 + 140, X0 + 230)):  # afterimages fade out
            a = int(150 * (1 - prog(t, T_HIT + 0.05 * i, 0.35)))
            if a > 0:
                put_feet(f, tinted_ghost("strike-blue", CHAR_H, GREEN, a), gx)
        put_scaled_feet(f, img, X1, sx=o, sy=o)
        if t < T_HIT + 0.1:                                 # the beam
            aa_beam(f, (X1 + 0.42 * CHAR_H, FEET_Y - 0.64 * CHAR_H), BOSS, GREEN)
        if t - T_HIT < 0.55:
            put(f, impact_aa(GREEN, int((t - T_HIT) / 0.55 * 20), 320), *BOSS)
        if t - T_HIT < 1.2:
            put(f, dmg_text("-20", GREEN, 120), BOSS[0] + 170, BOSS[1] - 40 - 110 * ease((t - T_HIT) / 1.2),
                alpha=1 - prog(t - T_HIT, 0.85, 0.35))
        if t - T_HIT < 0.3:
            f.alpha_composite(focus_lines_aa(int(t * 30) % 6, alpha=70))
    elif t < T_LAND:                                        # smear back to the stance
        k = prog(on_twos(t, 30), T_BACK, T_LAND - T_BACK)
        x = lerp(X1, X0, ease_io(k))
        img = rim_lit("stance-blue", CHAR_H)
        sm, (ox, oy) = smear(img, -(X1 - X0) * 0.5 * (1 - k), 0, copies=6, fade=0.5)
        f.alpha_composite(sm, (int(x - img.width / 2 - ox), int(FEET_Y - img.height - oy)))
    else:                                                   # land (squash and stretch), back to idle
        sq = spring(t, T_LAND, 0.09, freq=2.5, decay=7)
        img = alive("stance-blue", CHAR_H, t, lit=True)
        put_scaled_feet(f, img, X0, sx=1 + sq * 0.6, sy=1 - sq)

    f = bloom(f)
    # flash and shake on the hit
    if T_HIT <= t < T_HIT + 0.14:
        f = flash(f, 0.75 * (1 - (t - T_HIT) / 0.14))
    sx, sy = shake(t, T_HIT, 30)
    f = offset_frame(f, sx, sy, ARENA_FLOOR)
    put(f, caption_image(((("ZERO AI VIDEO · $0 · V2", INK),))), 960, CAPTION_Y)
    return f


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    video = OUT / "_video.mp4"
    enc = Encoder(video, **HQ)
    for i in range(int(DUR * FPS)):
        enc.write(frame(i / FPS))
    enc.close()
    cues = [(T_ANT, "charge", 1.0), (T_SMEAR - 0.08, "slash", 1.0), (T_HIT, "hit", 1.0), (T_HIT + 0.05, "glitch", 0.7),
            (T_BACK, "whoosh", 0.8), (T_LAND, "tap", 1.0)]
    mix = sound.build_mix([], cues, DUR, OUT / "_mix.wav", limit_db=-3.0)
    out = OUT / "motion_demo_v2.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v",
                    "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", str(out)], check=True)
    # a strip of key moments
    ts = (0.6, 1.4, T_ANT + 0.3, T_SMEAR + 0.05, T_HIT + 0.02, T_HIT + 0.3, T_HIT + 0.9, T_BACK + 0.1, T_LAND + 0.1)
    strip = Image.new("RGB", (3 * 640, 3 * 360))
    for i, t in enumerate(ts):
        strip.paste(frame(t).convert("RGB").resize((640, 360)), ((i % 3) * 640, (i // 3) * 360))
    strip.save(OUT / "motion_demo_v2_strip.jpg", quality=88)
    print("wrote", out)


if __name__ == "__main__":
    main()
