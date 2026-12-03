# Social Media Takeover

Workspace for building AI-powered social media pages that grow an audience and send it to our own websites and digital products.

## Start here

- **[PIPELINE.md](PIPELINE.md):** how an episode gets made, step by step, with Episode 1's status and lessons learned
- **[DECISIONS.md](DECISIONS.md):** what we decided and why, plus the open decisions
- **[strategy/instagram-job-seeker-page.md](strategy/instagram-job-seeker-page.md):** the overall plan

## Layout

```
brand/               visual style guide and character bibles (with Higgsfield prompts)
episodes/            one folder per episode: research.md (sources) + script.md
prompts/             ready-to-paste prompts for other AI tools (e.g. claude-in-chrome/ runs)
render/              code that renders video (animatics now; reusable scene templates later)
strategy/            plans we're executing
research/instagram/  teardowns of Instagram pages we're modeling, one folder per handle
research/videos/     transcripts and notes from reference videos, one folder per video
tools/               helper scripts
```

## Strategy

- [Instagram job-seeker page plan](strategy/instagram-job-seeker-page.md) (**draft**: waits on the website and service decisions listed in its §0): an animated explainer page that funnels to our job-application service

## Brand and episodes

| Item | Status |
|---|---|
| [Visual style guide](brand/style.md) | Draft v1: palette, art style, level badge, on-screen devices |
| [Hero: Hiro](brand/characters/hiro.md) | **Episode 1 art complete**: master sheet, expressions, badges, default pose and six forms, all made in ChatGPT, with transparent cutouts |
| [Narrator voice](brand/voice.md) | Auditioning in ElevenLabs Voice Design ([Run 3](prompts/claude-in-chrome/03-narrator-voice-audition.md)), then recording ([Run 4](prompts/claude-in-chrome/04-episode-1-voiceover.md)) on a paid plan |
| [Ep 1: Every Type of Job Seeker](episodes/01-every-type-of-job-seeker/script.md) | Script draft v1 (about 5:52), sourced in [research.md](episodes/01-every-type-of-job-seeker/research.md); the plug waits on the service. **First animatic of the hook:** [hook_animatic_v1.mp4](episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1.mp4) (real voice and art, rendered by [render/ep01_hook_animatic.py](render/ep01_hook_animatic.py)) |

## Page teardowns

| Captured | Page | Why it matters |
|---|---|---|
| 2026-12-03 | [@animegainzofficial](research/instagram/animegainzofficial/) | 0 → 137K followers in 3 weeks with 5–7 min animated fitness explainers that funnel to their app |

To tear down another page, follow [research/instagram/METHOD.md](research/instagram/METHOD.md). It covers the four tools below, the privacy rules, and the problems we hit the first time.

## Reference library

| Date | Video | Folder |
|---|---|---|
| 2026-11-16 | The Ultimate Beginner's Guide to Higgsfield AI (Metics Media) | [research/videos/2026-11-16_the-ultimate-beginners-guide-to-higgsfield-ai](research/videos/2026-11-16_the-ultimate-beginners-guide-to-higgsfield-ai/) |

Each video folder holds:

- `transcript.md`: the full transcript, split by chapter, with timestamps that link to that moment in the video
- `transcript.json`: the raw caption segments and video metadata, for scripts
- `notes.md`: a summary and takeaways, where written

## Adding a video

```sh
python -m venv .venv
.venv/Scripts/pip install -r tools/requirements.txt   # macOS/Linux: .venv/bin/pip
.venv/Scripts/python tools/fetch_transcript.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

The script writes `research/videos/YYYY-MM-DD_<title-slug>/`. It uses human-written English captions when the video has them and auto-generated ones otherwise (`--lang` picks another language). After running it, add a row to the table above.

## Tools

| Tool | What it does |
|---|---|
| [gen_image.py](tools/gen_image.py) | Generates images with OpenAI's image API, with approved art attached as references; logs token usage to `logs/`. Needs `OPENAI_API_KEY` (see [.env.example](.env.example)) |
| [narration_qc.py](tools/narration_qc.py) | Checks an episode's voice clips (pace, sentence pauses, loudness, peaks) and saves their ElevenLabs word timestamps as `<clip>.words.json` |
| [cutout.py](tools/cutout.py) | Cuts characters out of plain white backgrounds into transparent PNGs (keeps the white parts inside the lineart) |
| [fetch_transcript.py](tools/fetch_transcript.py) | Saves a YouTube video's transcript, split by chapter, to `research/videos/` |
| [ig_capture.py](tools/ig_capture.py) | Teardown step 1: browses an Instagram profile in a separate logged-in Chrome window and saves its raw data (to the temp folder) |
| [ig_dataset.py](tools/ig_dataset.py) | Teardown step 2: produces clean per-post stats and captions (`posts.json`, `reels.csv`) |
| [ig_media.py](tools/ig_media.py) | Teardown step 3: downloads the top videos and makes frame contact sheets |
| [yt_captions.py](tools/yt_captions.py) | Teardown step 4: matches posts to the creator's YouTube videos and saves their narration scripts |
