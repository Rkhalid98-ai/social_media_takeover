"""Save a YouTube video's transcript into the research library.

Usage:
    python tools/fetch_transcript.py <youtube-url-or-id> [--out research/videos] [--lang en]

Writes a folder named YYYY-MM-DD_<slug> containing:
    transcript.md    readable transcript, split by chapter, with clickable timestamps
    transcript.json  raw caption segments (start, duration, text) plus video metadata
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi

PARAGRAPH_SECONDS = 45  # start a new paragraph after roughly this long, at a sentence end


def video_id_from(arg: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", arg)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", arg):
        return arg
    sys.exit(f"Could not find a video id in: {arg}")


def fetch_metadata(vid: str) -> dict:
    opts = {"skip_download": True, "quiet": True, "no_warnings": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
    return {
        "id": vid,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "title": info.get("title"),
        "channel": info.get("channel"),
        "channel_url": info.get("channel_url"),
        "upload_date": info.get("upload_date"),
        "duration": info.get("duration"),
        "chapters": [
            {"start": int(c["start_time"]), "title": c["title"]}
            for c in (info.get("chapters") or [])
        ],
        "description": info.get("description"),
    }


def fetch_segments(vid: str, lang: str) -> tuple[list[dict], dict]:
    transcripts = YouTubeTranscriptApi().list(vid)
    # Prefer human-written captions over auto-generated ones.
    try:
        t = transcripts.find_manually_created_transcript([lang])
    except Exception:
        t = transcripts.find_generated_transcript([lang])
    segments = [
        {"start": round(s.start, 2), "duration": round(s.duration, 2), "text": s.text}
        for s in t.fetch()
    ]
    return segments, {"language": t.language_code, "auto_generated": t.is_generated}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\n", " ")).strip()


def ts(seconds: float) -> str:
    s = int(seconds)
    h, m, s = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower().replace("’", "").replace("'", ""))
    return slug.strip("-")[:60].rstrip("-")


def paragraphs(segments: list[dict]) -> list[tuple[float, str]]:
    out, buf, start = [], [], None
    for seg in segments:
        text = clean(seg["text"])
        if not text:
            continue
        if start is None:
            start = seg["start"]
        buf.append(text)
        long_enough = seg["start"] + seg["duration"] - start >= PARAGRAPH_SECONDS
        if long_enough and re.search(r'[.!?]["”’)]?$', text):
            out.append((start, " ".join(buf)))
            buf, start = [], None
    if buf:
        out.append((start, " ".join(buf)))
    return out


def render_markdown(meta: dict, caption_info: dict, segments: list[dict]) -> str:
    vid = meta["id"]
    link = lambda sec: f"https://www.youtube.com/watch?v={vid}&t={int(sec)}s"
    date = meta["upload_date"] or ""
    date = f"{date[:4]}-{date[4:6]}-{date[6:]}" if len(date) == 8 else date
    words = sum(len(clean(s["text"]).split()) for s in segments)

    lines = [
        f"# {meta['title']}",
        "",
        f"- **Channel:** [{meta['channel']}]({meta['channel_url']})",
        f"- **Video:** {meta['url']}",
        f"- **Published:** {date}",
        f"- **Length:** {ts(meta['duration'] or 0)}",
        f"- **Captions:** {caption_info['language']}, "
        + ("auto-generated" if caption_info["auto_generated"] else "human-written")
        + f" · ~{words:,} words",
        "",
    ]

    chapters = meta["chapters"] or [{"start": 0, "title": "Full transcript"}]
    if meta["chapters"]:
        lines += ["## Chapters", ""]
        for c in chapters:
            anchor = re.sub(r"[^a-z0-9 -]", "", c["title"].lower()).replace(" ", "-")
            lines.append(f"- [{ts(c['start'])}]({link(c['start'])}) [{c['title']}](#{anchor})")
        lines.append("")

    lines += ["## Transcript", ""]
    bounds = [c["start"] for c in chapters[1:]] + [float("inf")]
    for c, end in zip(chapters, bounds):
        chunk = [s for s in segments if c["start"] <= s["start"] < end]
        if not chunk:
            continue
        lines += [f"### {c['title']}", ""]
        for start, text in paragraphs(chunk):
            lines += [f"[{ts(start)}]({link(start)}) {text}", ""]
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="YouTube URL or 11-character video id")
    ap.add_argument("--out", default="research/videos", help="library folder (default: research/videos)")
    ap.add_argument("--lang", default="en", help="caption language code (default: en)")
    args = ap.parse_args()

    vid = video_id_from(args.video)
    meta = fetch_metadata(vid)
    segments, caption_info = fetch_segments(vid, args.lang)

    date = meta["upload_date"] or "undated"
    date = f"{date[:4]}-{date[4:6]}-{date[6:]}" if len(date) == 8 else date
    folder = Path(args.out) / f"{date}_{slugify(meta['title'] or vid)}"
    folder.mkdir(parents=True, exist_ok=True)

    (folder / "transcript.md").write_text(render_markdown(meta, caption_info, segments), encoding="utf-8")
    (folder / "transcript.json").write_text(
        json.dumps({"video": meta, "captions": caption_info, "segments": segments}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"Saved {len(segments)} segments to {folder}")


if __name__ == "__main__":
    main()
