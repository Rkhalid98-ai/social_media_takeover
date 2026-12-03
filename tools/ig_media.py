"""Step 3 of an Instagram teardown: download the top videos and make frame sheets.

For the N most-viewed videos it writes two contact sheets into <out>/frames/:
    NN_<slug>_overview.jpg   20 frames spread across the whole video
    NN_<slug>_first30s.jpg   one frame every 2.5 s of the first 30 s (the hook)
Videos are downloaded to <raw>/videos/ (kept out of the repo). Needs ffmpeg on PATH.
The signed video URLs expire within days, so run this soon after ig_dataset.py.

usage:
    python tools/ig_media.py <handle> [--top 3] [--raw DIR] [--out DIR]
"""
import argparse
import sys
import json
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path


def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower().replace("’", "").replace("'", "")).strip("-")
    return (s if len(s) <= 40 else s[:41].rsplit("-", 1)[0]) or "untitled"


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("handle")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--raw", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    raw = Path(args.raw or Path(tempfile.gettempdir()) / "ig-teardown" / args.handle)
    out = Path(args.out or Path("research/instagram") / args.handle)
    posts = json.loads((out / "posts.json").read_text(encoding="utf-8"))["posts"]
    urls = json.loads((raw / "media_urls.json").read_text(encoding="utf-8"))
    (raw / "videos").mkdir(parents=True, exist_ok=True)
    (out / "frames").mkdir(parents=True, exist_ok=True)

    videos = [p for p in posts if p["views"] and urls.get(p["code"], {}).get("video")][: args.top]
    for i, p in enumerate(videos, 1):
        path = raw / "videos" / f"{p['code']}.mp4"
        if not path.exists():
            req = urllib.request.Request(urls[p["code"]]["video"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                path.write_bytes(r.read())
        name = f"{i:02d}_{slug(p['title'])}"
        fps = 20 / probe_duration(path)
        for suffix, vf, pre in [
            ("overview", f"fps={fps},scale=480:-1,tile=4x5:padding=4", []),
            ("first30s", "fps=1/2.5,scale=480:-1,tile=4x3:padding=4", ["-t", "30"]),
        ]:
            subprocess.run(["ffmpeg", "-v", "error", "-y", *pre, "-i", str(path), "-vf", vf, "-frames:v", "1",
                            str(out / "frames" / f"{name}_{suffix}.jpg")], check=True)
        print(f"{name}: {p['views']:,} views")
    print(f"Frame sheets in {out / 'frames'}")


if __name__ == "__main__":
    main()
