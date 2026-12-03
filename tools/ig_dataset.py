"""Step 2 of an Instagram teardown: turn raw captures into clean data files.

Reads the responses saved by ig_capture.py, keeps only posts owned by <handle>
(the raw data also holds ads and your own feed), and writes:

    research/instagram/<handle>/posts.json   profile + every post with full caption and stats
    research/instagram/<handle>/reels.csv    one row per post, sorted by views
    <raw>/media_urls.json                    signed video/thumbnail URLs (they expire; kept out of the repo)

usage:
    python tools/ig_dataset.py <handle> [--raw DIR] [--out DIR]
"""
import argparse
import sys
import csv
import json
import re
import statistics
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def collect(raw: Path, handle: str):
    media, user = {}, {}

    def walk(o):
        if isinstance(o, dict):
            if "code" in o and ("pk" in o or "id" in o) and ("taken_at" in o or "play_count" in o):
                media.setdefault(o["code"], {}).update({k: v for k, v in o.items() if v not in (None, "", [], {})})
            if o.get("username") == handle and ("biography" in o or "follower_count" in o):
                user.update({k: v for k, v in o.items() if v not in (None, "", [], {})})
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for f in sorted((raw / "responses").glob("*.json")):
        try:
            walk(json.loads(json.loads(f.read_text(encoding="utf-8"))["body"]))
        except (ValueError, KeyError):
            continue
    return media, user


def duration(m):
    mm = re.search(r'mediaPresentationDuration="PT(?:(\d+)H)?(?:(\d+)M)?([\d.]+)S"', m.get("video_dash_manifest") or "")
    return round(int(mm.group(1) or 0) * 3600 + int(mm.group(2) or 0) * 60 + float(mm.group(3)), 1) if mm else None


def title_of(caption: str) -> str:
    first = (caption or "").strip().splitlines()[0] if caption else ""
    return re.sub(r"\s*#\S+", "", first).strip()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("handle")
    ap.add_argument("--raw", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    raw = Path(args.raw or Path(tempfile.gettempdir()) / "ig-teardown" / args.handle)
    out = Path(args.out or Path("research/instagram") / args.handle)
    out.mkdir(parents=True, exist_ok=True)

    media, user = collect(raw, args.handle)
    if not user:
        raise SystemExit(f"No profile data for @{args.handle} in {raw}/responses. Did ig_capture.py run?")
    owner = str(user.get("pk") or user.get("id"))

    posts, urls = [], {}
    for code, m in media.items():
        pk = (m.get("owner_id") or {}).get("pk") or (m.get("user") or {}).get("pk") or (m.get("owner") or {}).get("pk")
        if str(pk) != owner:
            continue
        cap = m.get("caption")
        cap = cap.get("text") if isinstance(cap, dict) else cap
        w, h = m.get("original_width") or 0, m.get("original_height") or 0
        posts.append({
            "code": code,
            "url": f"https://www.instagram.com/{'reel' if m.get('product_type') == 'clips' else 'p'}/{code}/",
            "posted_utc": datetime.fromtimestamp(m["taken_at"], timezone.utc).strftime("%Y-%m-%d %H:%M") if m.get("taken_at") else None,
            "product_type": m.get("product_type"),
            "format": "long 16:9" if w > h else ("short 9:16" if h > w else "square"),
            "width": w, "height": h,
            "duration_s": duration(m),
            "views": m.get("play_count"),
            "likes": m.get("like_count"),
            "comments": m.get("comment_count"),
            "shares": m.get("reshare_count"),
            "pinned": bool(m.get("timeline_pinned_user_ids")),
            "audio_type": (m.get("clips_metadata") or {}).get("audio_type"),
            "title": title_of(cap),
            "caption": cap,
        })
        vv = sorted(m.get("video_versions") or [], key=lambda v: v.get("width", 0), reverse=True)
        urls[code] = {"video": vv[0]["url"] if vv else None,
                      "thumb": ((m.get("image_versions2") or {}).get("candidates") or [{}])[0].get("url")}
    posts.sort(key=lambda r: -(r["views"] or 0))

    profile = {k: user.get(k) for k in ["username", "full_name", "biography", "follower_count", "following_count",
                                         "media_count", "external_url", "is_verified"]}
    profile["bio_links"] = [{"title": b.get("title"), "url": b.get("url") or b.get("lynx_url")} for b in user.get("bio_links", [])]
    profile["captured_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")

    (out / "posts.json").write_text(json.dumps({"profile": profile, "posts": posts}, ensure_ascii=False, indent=1), encoding="utf-8")
    (raw / "media_urls.json").write_text(json.dumps(urls, indent=1), encoding="utf-8")
    with open(out / "reels.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["posted_utc", "format", "duration_s", "views", "likes", "comments", "shares",
                    "likes_per_view_pct", "shares_per_view_pct", "title", "instagram_url"])
        for r in posts:
            v = r["views"]
            w.writerow([r["posted_utc"], r["format"], r["duration_s"], v, r["likes"], r["comments"], r["shares"],
                        round(r["likes"] / v * 100, 2) if v and r["likes"] is not None else "",
                        round(r["shares"] / v * 100, 2) if v and r["shares"] is not None else "",
                        r["title"], r["url"]])

    print(f"@{args.handle}: {profile['follower_count']:,} followers, {len(posts)} of {profile['media_count']} posts captured")
    for fmt in sorted({r["format"] for r in posts}):
        views = [r["views"] for r in posts if r["format"] == fmt and r["views"]]
        if views:
            print(f"  {fmt}: {len(views)} posts, median views {statistics.median(views):,.0f}, max {max(views):,}")
    print(f"Wrote {out / 'posts.json'} and {out / 'reels.csv'}")


if __name__ == "__main__":
    main()
