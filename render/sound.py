"""The soundtrack: synthesized sound effects and background music, and the final mix.

Everything here is generated from code (numpy), so it's original and has no license
attached. ElevenLabs could make effects and music too, but its Free plan doesn't allow
commercial use (decision 26). The rendered files are kept in brand/audio/ for reuse:
    brand/audio/sfx/<kind>.wav       one file per effect kind (whoosh, pop, stamp, flip, ...)
    brand/audio/music/arc_loop_v1.wav  a 16-bar lo-fi loop, 92 BPM
Delete a file to regenerate it.

build_mix(voice, cues, total, out): voice clips at their start times, an effect on every cue,
music ducked under the voice, then loudness-normalized to -14 LUFS with true peaks under -1.5 dBTP.

usage (preview every effect and the loop):
    python render/sound.py
"""
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
SFX_DIR = ROOT / "brand/audio/sfx"
MUSIC = ROOT / "brand/audio/music/arc_loop_v1.wav"
rng = np.random.default_rng(7)


# ---------- helpers ----------

def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, attack=0.005, release=None, curve=6.0):
    """Fast attack, exponential decay over the length (or `release` seconds)."""
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    rel = release or (n / SR)
    return a * np.exp(-curve * t / rel)


def lowpass(x, cutoff):
    """One-pole low-pass; cutoff may be an array (a sweep)."""
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # short sounds only
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def sweep(f0, f1, dur, shape="exp"):
    t = t_axis(dur)
    if shape == "exp":
        f = f0 * (f1 / f0) ** (t / dur)
    else:
        f = f0 + (f1 - f0) * t / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def norm_peak(x, peak):
    m = np.max(np.abs(x)) or 1.0
    return x * (peak / m)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def pad(x, dur):
    out = np.zeros(int(dur * SR))
    out[:len(x)] = x[:len(out)]
    return out


# ---------- effects ----------

def sfx_whoosh():
    d = 0.42
    n = noise(d)
    t = t_axis(d)
    cut = 400 + 3800 * np.sin(np.pi * t / d) ** 2
    x = highpass(lowpass(n, cut), 250)
    x *= np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return norm_peak(x, 0.55)


def sfx_pop():
    d = 0.12
    x = sweep(950, 320, d) * env(int(d * SR), 0.002, d, 5)
    x += 0.3 * noise(d) * env(int(d * SR), 0.0005, 0.012, 6)
    return norm_peak(x, 0.6)


def sfx_tick():
    d = 0.05
    x = np.sin(2 * np.pi * 2300 * t_axis(d)) * env(int(d * SR), 0.0005, 0.02, 6)
    x += 0.2 * highpass(noise(d), 3000) * env(int(d * SR), 0.0005, 0.006, 6)
    return norm_peak(x, 0.4)


def sfx_click():
    d = 0.06
    x = highpass(noise(d), 1500) * env(int(d * SR), 0.0003, 0.01, 6)
    x += 0.6 * np.sin(2 * np.pi * 1400 * t_axis(d)) * env(int(d * SR), 0.0005, 0.02, 6)
    return norm_peak(x, 0.55)


def sfx_stamp():
    d = 0.4
    n = int(d * SR)
    thump = sweep(140, 48, d) * env(n, 0.002, 0.25, 5)
    slap = lowpass(noise(d), 2500) * env(n, 0.0005, 0.05, 6)
    x = thump + 0.7 * slap
    return norm_peak(np.tanh(1.6 * x), 0.75)


def sfx_flip():
    d = 0.22
    x = np.zeros(int(d * SR))
    for start in (0.0, 0.08):
        s = int(start * SR)
        b = highpass(lowpass(noise(0.05), 6000), 1800) * env(int(0.05 * SR), 0.001, 0.02, 6)
        x[s:s + len(b)] += b
    return norm_peak(x, 0.5)


def bell(freq, d, decay=0.6):
    t = t_axis(d)
    x = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * (1 / decay) * r ** 0.5)
            for r, a in ((1, 1.0), (2.0, 0.35), (2.76, 0.25), (5.4, 0.08)))
    return x * np.clip(t / 0.003, 0, 1)


def sfx_ding():
    return norm_peak(bell(1318.5, 0.9, 0.35) + 0.6 * pad(bell(1975.5, 0.7, 0.3), 0.9), 0.45)


def sfx_levelup():
    d = 1.4
    x = np.zeros(int(d * SR))
    for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
        s = int(i * 0.08 * SR)
        b = bell(f, d - i * 0.08, 0.5)
        x[s:s + len(b)] += b
    sparkle = highpass(noise(d), 6000) * env(int(d * SR), 0.2, d, 4) * 0.08
    return norm_peak(x + sparkle, 0.6)


def sfx_type():
    d = 0.6
    x = np.zeros(int(d * SR))
    t = 0.0
    while t < d - 0.05:
        s = int(t * SR)
        k = sfx_click() * rng.uniform(0.4, 0.8)
        x[s:s + len(k)] += k[:len(x) - s]
        t += rng.uniform(0.06, 0.1)
    return norm_peak(x, 0.4)


def sfx_alarm():
    d = 0.5
    t = t_axis(d)
    f = np.where(t < 0.22, 330, 262)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = lowpass(x, 1800) * env(len(t), 0.005, d, 2.5)
    return norm_peak(x, 0.35)


def sfx_error():
    d = 0.3
    t = t_axis(d)
    x = np.sign(np.sin(2 * np.pi * 170 * t)) * env(len(t), 0.003, d, 3)
    return norm_peak(lowpass(x, 1500), 0.35)


def sfx_ghost():
    d = 0.7
    t = t_axis(d)
    x = sweep(900, 300, d) * 0.4 + highpass(lowpass(noise(d), 3000), 400) * 0.6
    x *= np.sin(np.pi * t / d) ** 2
    return norm_peak(x, 0.35)


def sfx_tap():
    d = 0.3
    x = np.zeros(int(d * SR))
    for start in (0.0, 0.14):
        s = int(start * SR)
        b = lowpass(noise(0.06), 1200) * env(int(0.06 * SR), 0.001, 0.03, 6)
        b += 0.5 * np.sin(2 * np.pi * 220 * t_axis(0.06)) * env(int(0.06 * SR), 0.001, 0.04, 6)
        x[s:s + len(b)] += b
    return norm_peak(x, 0.45)


def sfx_burst():
    d = 0.35
    x = pad(sfx_pop(), d) + 0.5 * highpass(noise(d), 5000) * env(int(d * SR), 0.002, 0.2, 5)
    return norm_peak(x, 0.55)


def sfx_rise():
    d = 0.8
    t = t_axis(d)
    x = sweep(200, 900, d) * 0.5 + highpass(lowpass(noise(d), 200 + 4000 * t / d), 200) * 0.5
    x *= np.clip(t / d, 0, 1) ** 1.2 * np.clip((d - t) / 0.05, 0, 1)
    return norm_peak(x, 0.45)


def sfx_drop():
    d = 0.35
    x = sweep(700, 160, d) * env(int(d * SR), 0.003, d, 3)
    return norm_peak(x, 0.45)


def sfx_boss():
    d = 1.3
    n = int(d * SR)
    x = sweep(90, 38, d) * env(n, 0.003, 0.9, 3)
    x += 0.6 * lowpass(noise(d), 300) * env(n, 0.002, 1.0, 3)
    return norm_peak(np.tanh(2 * x), 0.8)


SFX = {k[4:]: v for k, v in globals().items() if k.startswith("sfx_")}
LEVELS = {"whoosh": 0.55, "pop": 0.6, "tick": 0.45, "click": 0.6, "stamp": 0.8, "flip": 0.55, "ding": 0.5,
          "levelup": 0.75, "type": 0.45, "alarm": 0.45, "error": 0.45, "ghost": 0.45, "tap": 0.5, "burst": 0.55,
          "rise": 0.5, "drop": 0.5, "boss": 0.85}


def write_wav(path, x, channels=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.clip(x, -1, 1)
    pcm = (data * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        ch = w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32767
    return x.reshape(-1, ch) if ch > 1 else x


def sfx(kind):
    path = SFX_DIR / f"{kind}.wav"
    if not path.exists():
        write_wav(path, SFX[kind]())
    return read_wav(path)


# ---------- music ----------

def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def epiano(freq, d, vel=1.0):
    t = t_axis(d)
    x = (np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 6)
         + 0.08 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 9))
    trem = 1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)
    return vel * x * trem * np.clip(t / 0.006, 0, 1) * np.exp(-t * 1.6)


def make_music():
    """16 bars of warm lo-fi at 92 BPM: electric piano chords, round bass, soft drums, a sparse bell melody."""
    bpm = 92
    beat = 60 / bpm
    bars = 16
    total = bars * 4 * beat
    L = np.zeros(int(total * SR) + SR)
    R = np.zeros_like(L)

    def add(x, at, pan=0.0, gain=1.0):
        s = int(at * SR)
        e = min(len(L), s + len(x))
        L[s:e] += x[:e - s] * gain * (1 - max(pan, 0))
        R[s:e] += x[:e - s] * gain * (1 + min(pan, 0))

    # Cmaj9 – Am9 – Fmaj7 – G6/9 (MIDI notes)
    chords = [(48, [60, 64, 67, 71, 74]), (45, [57, 60, 64, 67, 71]), (41, [57, 60, 64, 65, 69]), (43, [59, 62, 64, 67, 69])]
    melody_a = [(0, 76), (1.5, 79), (3, 74), (4, 72), (6, 76), (8, 69), (9.5, 72), (11, 71), (12, 74), (14, 67)]
    melody_b = [(0, 79), (2, 76), (4, 81), (5.5, 79), (8, 76), (10, 72), (12, 74), (13.5, 76)]
    for bar in range(bars):
        root, notes = chords[bar % 4]
        t0 = bar * 4 * beat
        for hit, vel in ((0, 0.9), (1.5, 0.55), (2.5, 0.5)):
            for j, nt in enumerate(notes):
                add(epiano(midi(nt), 2.2, vel * 0.16), t0 + hit * beat + j * 0.012, pan=-0.25 + 0.12 * j)
        for b, nt in ((0, root), (2, root), (3.5, root + 7)):
            d = 0.9
            tb = t_axis(d)
            x = np.tanh(1.5 * np.sin(2 * np.pi * midi(nt - 12) * tb)) * np.exp(-tb * 2.5) * np.clip(tb / 0.01, 0, 1)
            add(x, t0 + b * beat, gain=0.35)
        # drums
        for b in (0, 2.5):
            kick = sweep(110, 42, 0.35) * env(int(0.35 * SR), 0.002, 0.3, 4)
            add(kick, t0 + b * beat, gain=0.5)
        for b in (1, 3):
            sn = lowpass(highpass(noise(0.2), 900), 5000) * env(int(0.2 * SR), 0.002, 0.15, 5)
            sn += 0.4 * np.sin(2 * np.pi * 190 * t_axis(0.2)) * env(int(0.2 * SR), 0.002, 0.08, 5)
            add(sn, t0 + b * beat, gain=0.16)
        for k in range(8):
            hh = highpass(noise(0.05), 7000) * env(int(0.05 * SR), 0.001, 0.03, 6)
            add(hh, t0 + k * beat / 2 + (0.03 if k % 2 else 0), pan=0.3, gain=0.06 if k % 2 else 0.09)
    # the bell melody: phrase A over bars 1-4 and 9-12, phrase B over 5-8 and 13-16
    for start_bar, mel in ((0, melody_a), (4, melody_b), (8, melody_a), (12, melody_b)):
        for b, nt in mel:
            add(bell(midi(nt), 1.6, 0.45), (start_bar * 4 + b) * beat, pan=0.2, gain=0.07)
    out = np.stack([L, R], axis=1)[:int(total * SR)]
    # a soft low-pass for warmth, then normalize
    out[:, 0] = lowpass_fast(out[:, 0], 5500)
    out[:, 1] = lowpass_fast(out[:, 1], 5500)
    return norm_peak(out, 0.7)


def lowpass_fast(x, cutoff):
    """One-pole low-pass for long signals (scipy-free, vectorized by blocks)."""
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    block = 4096
    for s in range(0, len(x), block):
        seg = x[s:s + block]
        out = np.empty_like(seg)
        for i in range(len(seg)):
            acc = (1 - a) * seg[i] + a * acc
            out[i] = acc
        y[s:s + block] = out
    return y


def music():
    if not MUSIC.exists():
        write_wav(MUSIC, make_music(), 2)
    return read_wav(MUSIC)


# ---------- the mix ----------

def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float32)


def smooth(x, attack, release):
    """Envelope follower over a per-sample control signal."""
    a_up, a_dn = np.exp(-1 / (attack * SR / 64)), np.exp(-1 / (release * SR / 64))
    xs = x[::64]
    y = np.empty_like(xs)
    acc = 0.0
    for i, v in enumerate(xs):
        acc = (a_up if v > acc else a_dn) * acc + (1 - (a_up if v > acc else a_dn)) * v
        y[i] = acc
    return np.repeat(y, 64)[:len(x)]


def build_mix(voice, cues, total, out, music_speech=0.155, music_gap=0.3, sfx_gain=0.55, lufs=-14.0, tp=-1.5):
    """voice: [(start, mp3)], cues: [(time, kind, gain)]. Writes a 48 kHz stereo WAV at `lufs`, peaks under `tp`."""
    n = int((total + 0.5) * SR)
    vo = np.zeros(n, dtype=np.float32)
    for start, path in voice:
        x = decode(path)
        s = int(start * SR)
        vo[s:s + len(x)] += x[:n - s]
    fx = np.zeros(n, dtype=np.float32)
    for t, kind, gain in cues:
        x = sfx(kind) * LEVELS.get(kind, 0.5) * gain
        s = int(max(t, 0) * SR)
        if s < n:
            fx[s:s + len(x)] += x[:n - s]
    # music: loop, duck under the voice, fade in and out
    m = music()
    reps = int(np.ceil(n / len(m)))
    mus = np.tile(m, (reps, 1))[:n]
    active = (np.abs(vo) > 0.02).astype(np.float32)
    duck = smooth(active, 0.05, 0.6)
    gain = music_gap + (music_speech - music_gap) * np.clip(duck * 1.4, 0, 1)
    fade = np.clip(np.arange(n) / (1.0 * SR), 0, 1) * np.clip((n - np.arange(n)) / (3.0 * SR), 0, 1)
    mus = mus * (gain * fade)[:, None]
    mix = mus + (vo + fx * sfx_gain)[:, None]
    raw = out.with_suffix(".f32")
    mix.astype("<f4").tofile(raw)
    # two-pass loudness normalization (EBU R128) to the target, true peak capped
    inp = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw)]
    first = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *inp, "-af",
                            f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    meas = json.loads(re.search(r"\{[^{}]+\}", first[first.rfind("Parsed_loudnorm"):], re.S).group(0))
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
          f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:"
          f"linear=true,aresample={SR}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-af", af, "-c:a", "pcm_s16le", str(out)], check=True)
    raw.unlink()
    return out


def measure(path):
    """Integrated loudness and true peak of a file, via ffmpeg's ebur128 filter."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null",
                        "-"], capture_output=True, text=True).stderr
    s = r[r.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for k in SFX:
        sfx(k)
    music()
    demo = np.concatenate([np.concatenate([sfx(k) * LEVELS[k], np.zeros(int(0.3 * SR))]) for k in SFX])
    write_wav(ROOT / "review/sfx_demo.wav", demo)
    print("effects:", ", ".join(SFX), "| music:", MUSIC.relative_to(ROOT), "| demo: review/sfx_demo.wav")
