"""Step 4 of an Instagram teardown: get the narration scripts from YouTube.

Many Instagram creators post the same videos to YouTube, where captions are free
to fetch. This lists the channel's videos and shorts, matches them to the top
Instagram posts by title (or by identical length), and saves each match's captions.

Writes into research/instagram/<handle>/:
    scripts/NN_<slug>_<views>.txt   timestamped narration, ordered by Instagram views
    youtube_matches.csv             which YouTube video matched which post, with both view counts

usage:
    python tools/yt_captions.py <handle> <youtube-channel-url> [--top 12] [--out DIR]
"""
import argparse
import sys
import csv
import json
import re
import time
from difflib import SequenceMatcher
from pathlib import Path

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi


def norm(t: str) -> str:
    t = re.sub(r"#\S+", "", (t or "").lower()).replace("’", "'")
    return re.sub(r"[^a-z0-9' ]+", " ", t).strip()


def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower().replace("’", "").replace("'", "")).strip("-")
    return (s if len(s) <= 40 else s[:41].rsplit("-", 1)[0]) or "untitled"


def short_count(n: int) -> str:
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n // 1000}K" if n >= 1000 else str(n)


def list_channel(url: str) -> list[dict]:
    vids = []
    with yt_dlp.YoutubeDL({"extract_flat": True, "quiet": True, "no_warnings": True}) as ydl:
        for tab in ("videos", "shorts"):
            try:
                info = ydl.extract_info(f"{url.rstrip('/')}/{tab}", download=False)
            except yt_dlp.utils.DownloadError:
                continue
            for e in info.get("entries") or []:
                vids.append({"id": e["id"], "title": e.get("title") or "", "duration": e.get("duration"),
                             "views": e.get("view_count"), "tab": tab})
    return vids


def best_match(post: dict, vids: list[dict]):
    best, best_score = None, 0.0
    want_tab = "shorts" if post.get("format") == "short 9:16" else "videos"
    for v in vids:
        if v["tab"] != want_tab:  # a vertical reel is a cut-down; don't credit it with the long video's script
            continue
        score = SequenceMatcher(None, norm(post["title"]), norm(v["title"])).ratio()
        if post.get("duration_s") and v.get("duration") and abs(post["duration_s"] - v["duration"]) <= 2:
            score += 0.4  # same length to the second is strong evidence it's the same video
        if score > best_score:
            best, best_score = v, score
    return (best, round(best_score, 2)) if best_score >= 0.6 else (None, round(best_score, 2))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("handle")
    ap.add_argument("channel")
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out or Path("research/instagram") / args.handle)
    posts = json.loads((out / "posts.json").read_text(encoding="utf-8"))["posts"]
    posts = [p for p in posts if p["views"]][: args.top]
    (out / "scripts").mkdir(exist_ok=True)

    vids = list_channel(args.channel)
    print(f"{len(vids)} YouTube videos/shorts found")
    api = YouTubeTranscriptApi()
    rows, blocked = [], False
    for i, p in enumerate(posts, 1):
        v, score = best_match(p, vids)
        row = {"rank": i, "ig_views": p["views"], "ig_title": p["title"], "ig_url": p["url"], "match_score": score,
               "yt_title": "", "yt_url": "", "yt_views": "", "captions": ""}
        saved = list((out / "scripts").glob(f"*_{slug(p['title'])}_*.txt"))
        if v:
            row.update(yt_title=v["title"], yt_url=f"https://www.youtube.com/watch?v={v['id']}", yt_views=v["views"])
        if v and saved:
            row["captions"] = "saved earlier"
        elif v and blocked:
            row["captions"] = "not fetched: YouTube rate limit"
        elif v:
            try:
                tl = api.list(v["id"])
                try:
                    t = tl.find_manually_created_transcript(["en"])
                except Exception:
                    t = tl.find_generated_transcript(["en"])
                lines = [f"# {p['title']}", f"# Instagram: {p['url']} ({p['views']:,} views)",
                         f"# YouTube: {row['yt_url']} ({'auto' if t.is_generated else 'manual'} captions)", ""]
                for s in t.fetch():
                    m, sec = divmod(int(s.start), 60)
                    lines.append(f"[{m}:{sec:02d}] {s.text.replace(chr(10), ' ')}")
                name = f"{i:02d}_{slug(p['title'])}_{short_count(p['views'])}.txt"
                (out / "scripts" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
                row["captions"] = "auto" if t.is_generated else "manual"
            except Exception as e:
                row["captions"] = f"failed: {type(e).__name__}"
                if type(e).__name__ in ("IpBlocked", "RequestBlocked"):
                    blocked = True
                    row["captions"] = "not fetched: YouTube rate limit"
            time.sleep(4)
        rows.append(row)
        print(f"{i:02d} {short_count(p['views']):>6} {p['title'][:50]:50} -> {row['yt_title'][:45] or 'no match'} ({score}) {row['captions']}")

    with open(out / "youtube_matches.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {out / 'youtube_matches.csv'} and {out / 'scripts'}")
    if blocked:
        print("YouTube is rate-limiting caption requests from this connection. Wait a few hours and run the same "
              "command again: scripts already saved are skipped.")


if __name__ == "__main__":
    main()
