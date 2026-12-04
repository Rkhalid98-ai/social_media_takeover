"""Generate an episode's narration.md from its script.md: the narration lines only, one clip per section.

The voice reads exactly what's in narration.md, so this is where text is adjusted for speech:
  - "resume" / "resumes" → "résumé" / "résumés". Without the accents the narrator says the verb
    ("re-ZOOM"); with them it says the noun ("REZ-oo-may"). The owner chose this on 2026-12-04 after
    an A/B test. Captions and word lookups ignore accents (render/kit.py `deaccent`), so on screen it
    still reads RESUME.
  - Years (2012, 2018 …) → words ("twenty twelve"). Any other digit stops the script: spell numbers
    out in script.md's narration lines (the narration.md rule).
  - "LandedBy" must already be written "Landed By" in script.md's narration (decision 35).

File names: kept from the existing narration.md when the clip number matches, otherwise
<NN>_<slug-of-section-title>.mp3.

usage:
    python tools/make_narration.py episodes/02-beat-the-7-second-scan
"""
import re
import sys
from pathlib import Path

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
       "seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def two(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])


def year(m):
    y = int(m.group(0))
    hi, lo = divmod(y, 100)
    if lo == 0:
        return two(hi) + " hundred"
    return two(hi) + " " + ("oh " + ONES[lo] if lo < 10 else two(lo))


def speech(text):
    text = re.sub(r"\b(19|20)\d\d\b", year, text)
    text = re.sub(r"\b([Rr])esume(s?)\b", lambda m: ("R" if m.group(1) == "R" else "r") + "ésumé" + m.group(2), text)
    if re.search(r"\d", text):
        raise SystemExit(f"a digit is left in a narration line, spell it out in script.md: {text[:80]}…")
    return text


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ep = Path(sys.argv[1])
    md = (ep / "script.md").read_text(encoding="utf-8")
    old = {}
    if (ep / "narration.md").exists():
        for m in re.finditer(r"^## (\S+) · .+?\n\nFile: `([^`]+)`", (ep / "narration.md").read_text(encoding="utf-8"), re.M):
            old[m.group(1)] = m.group(2)
    clips = []
    for sec in re.split(r"^## ", md, flags=re.M)[1:]:
        m = re.match(r"(\d+[a-z]?)\. (.+?)(?: \(\d+:\d\d\).*)?\n", sec)
        if not m:
            continue
        lines = [ln[2:].strip() for ln in sec.splitlines() if ln.startswith("> ")]
        if not lines:
            continue
        cid = m.group(1).zfill(2) if m.group(1).isdigit() else m.group(1).zfill(3)
        title = m.group(2).split(", the open loop")[0]
        text = speech(" ".join(lines))
        clips.append((cid, title, old.get(cid, f"{cid}_{slug(title)}.mp3"), text))
    words = sum(len(t.split()) for *_, t in clips)
    chars = sum(len(t) for *_, t in clips)
    head = (f"# {ep.name.split('-', 1)[0].lstrip('0').join(['Episode ', ''])} narration (voiceover text)\n\n"
            "Generated from [script.md](script.md) by `tools/make_narration.py`: only the narration lines, cut into clips. "
            "Numbers are spelled out, and \"resume\" is written \"résumé\" so the voice says the noun. "
            "**If the script changes, regenerate this file. Don't edit it by hand.**\n\n"
            f"- Clips: **{len(clips)}**, {chars:,} characters, {words:,} words. \"LandedBy\" is spelled \"Landed By\" so the "
            "voice says two words.\n"
            "- Voice, model and settings: [brand/voice.md](../../brand/voice.md).\n"
            "- Audio files go in [audio/](audio/) with the file names below.\n")
    body = "".join(f"\n## {c} · {t}\n\nFile: `{f}` · {len(x)} characters\n\n{x}\n" for c, t, f, x in clips)
    (ep / "narration.md").write_text(head + body, encoding="utf-8")
    for c, t, f, x in clips:
        print(c, f, len(x.split()), "words")
    print(f"{len(clips)} clips, {words} words, {chars} characters → {ep / 'narration.md'}")


if __name__ == "__main__":
    main()
