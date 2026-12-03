# How we tear down an Instagram page

This is the method behind [animegainzofficial/](animegainzofficial/). It gives per-post views, likes, comments and shares, full captions, frame sheets of the top videos and their narration scripts. Instagram shows far more than its public pages do when you're logged in, and that's where most of the detail comes from.

## Setup (once)

```sh
python -m venv .venv
.venv/Scripts/pip install -r tools/requirements.txt   # macOS/Linux: .venv/bin/pip
```

You also need **Google Chrome** (the capture drives your installed Chrome) and **ffmpeg** on PATH (for frame sheets).

## Steps

| # | Command | What happens | Output |
|---|---|---|---|
| 1 | `.venv/Scripts/python tools/ig_capture.py <handle>` | A separate Chrome window opens. **The first time, log in to Instagram there**; the tool waits up to 15 minutes. It then opens the profile, scrolls the grid and the Reels tab at a human pace, and saves every data response the page loads. | Raw responses in `<temp>/ig-teardown/<handle>/` (outside the repo) |
| 2 | `.venv/Scripts/python tools/ig_dataset.py <handle>` | Keeps only the page's own posts and computes the stats | `research/instagram/<handle>/posts.json` and `reels.csv` |
| 3 | `.venv/Scripts/python tools/ig_media.py <handle> --top 3` | Downloads the top videos and makes contact sheets. **Run it the same day**: video links expire. | `research/instagram/<handle>/frames/` |
| 4 | `.venv/Scripts/python tools/yt_captions.py <handle> <youtube-channel-url> --top 40` | If the page's bio links a YouTube channel, matches posts to its videos and saves their captions as scripts | `research/instagram/<handle>/scripts/` and `youtube_matches.csv` |
| 5 | Read and write it up | Read the frame sheets and scripts, then write `README.md` using the [animegainzofficial teardown](animegainzofficial/README.md) as the template: numbers → topics → script blueprint → visual system → posting → how it's made | `research/instagram/<handle>/README.md` |
| 6 | Clean up | Delete the login session folder: `<temp>/ig-teardown-session` | |

`<temp>` is your system temp folder (`%TEMP%` on Windows).

## Privacy and safety rules

- **Use a separate Chrome profile, never your real one.** Chrome locks its cookie file while it's running, and it blocks automation of the main profile anyway. A separate window where you log in once is simpler and leaves your everyday browser alone.
- **Raw captures stay out of the repo.** They contain your own home feed, your account info and ads. Only the cleaned files (`posts.json`, `reels.csv`) go in the repo.
- The profile screenshot (`profile.png`, in the raw folder) shows "Followed by <your handle>". Don't copy it into the repo.
- **Keep it light.** One profile per run, human-paced scrolling, no mass downloading. Instagram can flag accounts for automated behaviour.
- **Delete the session folder when done.** It holds a logged-in Instagram session.

## What went wrong the first time (and the fixes now built into the tools)

| Problem | Cause | Fix |
|---|---|---|
| Logged-out page was empty | Instagram serves logged-out visitors an empty shell | Log in through the separate Chrome profile |
| `web_profile_info` API returned 404, even logged in | Instagram retired its old internal API (as of Dec 2026) | Don't call APIs; save the GraphQL responses the page itself loads (`PolarisProfilePostsQuery`, `PolarisProfileReelsTabContentQuery`) |
| Couldn't copy Chrome's cookies | Chrome locks the cookie database while it's open | The separate profile (above) |
| View counts missing from grid posts | Views (`play_count`) only come with the **Reels tab** data | The capture scrolls the Reels tab too |
| Ads and other accounts' posts mixed in | The home feed and ads load in the background | `ig_dataset.py` filters by the page owner's ID |
| Downloads failed with "bad URL" | Windows line endings (`\r`) in a URL list file | Downloads now happen in Python, with no text files in between |
| Speech-to-text model wouldn't download | Hugging Face downloads are blocked or reset on this network | Use YouTube captions instead (`yt_captions.py`). If a page has no YouTube channel, try `faster-whisper` again on another network |
| A short reel got the long video's script | Similar titles | Matching now pairs vertical reels only with YouTube Shorts, and long videos only with regular videos |
| `IpBlocked` from YouTube after about 60 caption requests | YouTube rate-limits the caption endpoint | Wait a few hours and run the same command again; saved scripts are skipped |
| Emoji crashed the console output | The Windows console isn't UTF-8 by default | The tools now set UTF-8 output |

## Status of the animegainzofficial capture (2026-12-03)

- All 32 posts captured, with stats.
- 29 matched to YouTube. **11 scripts saved; 18 not yet fetched** because of the rate limit. Re-run step 4 to fill them in.
- Frame sheets for the top 3 videos.
