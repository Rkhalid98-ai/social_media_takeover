# Project context

This repo is the working space for growing social media pages with AI-generated content (AI video in particular). The pages exist to send viewers to the owner's own websites and digital products, and those sites then turn visitors into customers. Strategy, content and tooling for that whole path, from page to post to funnel to sale, live here.

**Current niche and product:** job seekers. The pages funnel to the owner's online service that applies to jobs on people's behalf. The working plan is [strategy/instagram-job-seeker-page.md](strategy/instagram-job-seeker-page.md): long 16:9 animated explainers with one original recurring character, modeled on the teardown in `research/instagram/animegainzofficial/`.

**Status (2026-12-03):** the website and the service are **not finalized**. The plan is a draft, and its §0 lists the open decisions. Don't invent service details (pricing, features, name); use `[Service]` placeholders and ask.

## Keep the docs current

The owner wants everything documented as we go so nothing is lost. After any meaningful step, update **[PIPELINE.md](PIPELINE.md)** (the status table and lessons learned) and **[DECISIONS.md](DECISIONS.md)** (new decisions with the reason; move resolved items out of "Still open"), as well as the file the step belongs to.

## Brand and episodes

- `brand/style.md` holds the visual rules (palette, art style, no text in AI images, on-screen devices). `brand/characters/<name>.md` holds a character bible and its Higgsfield prompts. Keep new characters and episodes consistent with these.
- Character art is made in **ChatGPT and Gemini** (not Higgsfield, for now), driven by the user's Claude browser extension using the prompts in `prompts/claude-in-chrome/`. Downloads land in the user's Downloads folder; review them there, then move approved images into `brand/characters/<name>/` and make transparent versions with `tools/cutout.py` (into `cutouts/`).
- The narrator is an off-screen ElevenLabs voice ("Arc Narrator"), not Hiro; Hiro never speaks. Voice, model and settings are recorded in `brand/voice.md` and must stay identical across episodes. Each episode's `narration.md` is generated from its `script.md` (one clip per section, numbers spelled out), and so is the matching voiceover prompt in `prompts/claude-in-chrome/`; regenerate both when the script changes.
- `render/` holds code that renders video with Pillow + ffmpeg (Python). `ep01_hook_animatic.py` is the first one: it times scenes from the voice clip's pauses and draws the style guide's devices (sticky-note captions, stamps, character-select cards, banner) with Archivo Black from `brand/fonts/`. Reuse its pieces for later scenes rather than starting over.
- `episodes/NN-<slug>/` holds `research.md` (every claim, its source and the allowed wording) and `script.md` (narration lines start with `>`, with directions under each). Any statistic in a script must appear in that episode's research.md.

## Reference library

- `research/instagram/<handle>/` holds teardowns of pages we model: a README with the analysis, `posts.json`/`reels.csv` with per-post stats, `scripts/` and `frames/`. To tear down a new page, follow [research/instagram/METHOD.md](research/instagram/METHOD.md) (tools `ig_capture` → `ig_dataset` → `ig_media` → `yt_captions`). Raw captures stay in the temp folder, never in the repo.
- `research/videos/<date>_<slug>/` holds the source material we work from: `transcript.md` (by chapter, with timestamped links), `transcript.json` (raw segments) and `notes.md` (takeaways).
- When a question touches a topic a reference video covers (Higgsfield, AI video workflows, content strategy), read its `notes.md` first and quote the transcript with timestamp links.
- The README's table indexes every video. Add new ones with `tools/fetch_transcript.py` (setup is in the README), then add a row to that table.
