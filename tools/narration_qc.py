"""Check an episode's narration clips, and save their word timestamps as JSON.

1. Word timestamps. ElevenLabs returns per-word start/end times with every speech
   generation (the MCP tools show them; there is no file to download). Paste them as plain
   text, one word per line ("word start end"), into <raw-dir>/<clip>.txt, e.g. 01.txt.
   --words <raw-dir> checks each list against the clip's text in narration.md (same words,
   same order) and writes <clip file>.words.json next to the mp3.

2. QC report. For every clip in narration.md that has an mp3 in <episode>/audio/: length,
   words, pace (words per minute over the whole file), the pauses between sentences (from
   the audio's silences at each sentence boundary the word timestamps point to), loudness
   (LUFS) and peak. Outliers are flagged: pace more than 8% off target, a sentence pause
   under 0.12 s (run-on) or over 0.9 s (dead air), a peak above -1 dBFS.

usage:
    python tools/narration_qc.py episodes/01-every-type-of-job-seeker [--words <raw-dir>] [--meta voice.json]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HOOK_WPM, BODY_WPM = 205, 188


def clips_from_narration(ep: Path):
    """[(clip_id, title, file name, text)] from narration.md."""
    md = (ep / "narration.md").read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^## (\S+) · (.+?)\n\nFile: `([^`]+)`.*?\n\n(.+?)\n", md, re.M | re.S):
        out.append((m.group(1), m.group(2).replace("⏸ record later", "").strip(), m.group(3), m.group(4).strip()))
    return out


def norm(w):
    import unicodedata
    w = "".join(c for c in unicodedata.normalize("NFKD", w) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def save_words(ep: Path, raw_dir: Path, meta: dict):
    for cid, title, fname, text in clips_from_narration(ep):
        raw = raw_dir / f"{cid}.txt"
        if not raw.exists():
            continue
        words = []
        expected = text.split()
        lines = [l for l in raw.read_text(encoding="utf-8").split("\n") if l.strip()]
        if len(lines) == 1 and len(expected) > 1:  # compact form: "s e s e ..." (or "s,e s,e"), words from narration.md
            nums = [float(x) for x in lines[0].replace(",", " ").split()]
            lines = [f"{w} {a} {b}" for w, a, b in zip(expected, nums[0::2], nums[1::2])]
            if len(nums) != 2 * len(expected):
                sys.exit(f"{cid}: {len(nums) // 2} timings for {len(expected)} words")
        for line in lines:
            w, s, e = line.rsplit(" ", 2)
            words.append({"text": w, "start": float(s), "end": float(e)})
        got = [w["text"] for w in words]
        if [norm(x) for x in expected] != [norm(x) for x in got]:
            bad = next(i for i, (a, b) in enumerate(zip(expected + [""] * 999, got + [""] * 999)) if norm(a) != norm(b))
            sys.exit(f"{cid}: word {bad} differs: narration {expected[bad:bad + 3]} vs timestamps {got[bad:bad + 3]}")
        for a, b in zip(words, words[1:]):
            if b["start"] < a["start"]:
                sys.exit(f"{cid}: timestamps go backwards at {b}")
        out = ep / "audio" / (Path(fname).stem + ".words.json")
        out.write_text(json.dumps({"clip": cid, "title": title, "audio": fname, "text": text, **meta, "words": words},
                                  indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {out.relative_to(ep)} ({len(words)} words)")


def probe(path: Path):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                               capture_output=True, text=True).stdout)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summary = r[r.rfind("Summary:"):]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary).group(1))
    return dur, lufs, peak


def silences(path: Path, noise="-40dB", d=0.08):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"silencedetect=noise={noise}:d={d}",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(starts, ends))


def sentence_pauses(words, sil):
    """The real silence at each sentence boundary (after . ? ! or a closing quote after one).

    ElevenLabs' word end times run into the following silence, so the gap between two words'
    timestamps understates the pause; measure the audio's silence around the boundary instead."""
    out = []
    for a, b in zip(words, words[1:]):
        if re.search(r"[.?!][\"”]?$", a["text"]):
            lo, hi = a["start"] + 0.1, b["end"] - 0.05
            cand = [e - s for s, e in sil if s < hi and e > lo and lo <= (s + e) / 2 <= hi]
            out.append(max(cand) if cand else 0.0)
    return out


def report(ep: Path):
    rows, flagged = [], []
    for cid, title, fname, text in clips_from_narration(ep):
        mp3 = ep / "audio" / fname
        if not mp3.exists():
            rows.append(f"| {cid} | {title} | not recorded | | | | |")
            continue
        n = len(text.split())
        dur, lufs, peak = probe(mp3)
        wpm = n / dur * 60
        target = HOOK_WPM if cid == "01" else BODY_WPM
        wj = mp3.with_name(mp3.stem + ".words.json")
        pauses = sentence_pauses(json.loads(wj.read_text(encoding="utf-8"))["words"], silences(mp3)) if wj.exists() else []
        p_txt = f"{min(pauses):.2f}–{max(pauses):.2f} s (avg {sum(pauses) / len(pauses):.2f})" if pauses else "–"
        notes = []
        if abs(wpm - target) / target > 0.08:
            notes.append(f"pace {wpm / target - 1:+.0%} vs {target}")
        if pauses and (min(pauses) < 0.12 or max(pauses) > 0.9):
            notes.append("pause outlier")
        if peak > -1:
            notes.append("peak > -1 dBFS")
        if notes:
            flagged.append(cid)
        rows.append(f"| {cid} | {title} | {dur:.1f} s | {n} | **{wpm:.0f}** (target {target}) | {p_txt} | {lufs:.1f} / {peak:.1f} | {'; '.join(notes) or 'ok'} |")
    print("| Clip | Section | Length | Words | Words per minute | Sentence pauses | LUFS / peak dBFS | Check |")
    print("|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    print(f"\nflagged: {', '.join(flagged) or 'none'}")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--words", help="folder of <clip>.txt word lists to turn into .words.json")
    ap.add_argument("--meta", help="JSON file with voice/model/settings to record in each .words.json")
    args = ap.parse_args()
    ep = Path(args.episode)
    if args.words:
        meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta else {}
        save_words(ep, Path(args.words), meta)
    report(ep)


if __name__ == "__main__":
    main()
