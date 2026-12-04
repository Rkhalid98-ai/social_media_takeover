# Project context

This repo is the working space for growing social media pages with AI-generated content (AI art and voice, animated in code). The pages exist to send viewers to the owner's own websites and digital products, and those sites then turn visitors into customers. Strategy, content and tooling for that whole path, from page to post to funnel to sale, live here.

**Current niche and product:** job seekers. The pages funnel to the owner's online service that applies to jobs on people's behalf. The working plan is [strategy/instagram-job-seeker-page.md](strategy/instagram-job-seeker-page.md): long 16:9 animated explainers with one original recurring character, modeled on the teardown in `research/instagram/animegainzofficial/`.

**Status (2026-12-04):** Episode 1 is finished with the LandedBy waitlist plug (`episodes/01-every-type-of-job-seeker/export/ep01_v2.mp4`, licensed voice). Episode 2, "Beat the 7-Second Scan (Boss Fight #1)", is finished too (`episodes/02-beat-the-7-second-scan/export/ep02_v1.mp4`): arena mode, hit combos and four ElevenLabs (Seedance) video clips; see `render/ep02_full.py` and the boss in `brand/characters/the-scan.md`. The service is **LandedBy** (landedby.com, a waitlist landing page for now): it finds jobs that fit you, tailors your resume and cover letter to each, and applies for you. Claim nothing beyond that; no promises of jobs or interviews. The website and the service are **not finalized**. The plan is a draft, and its §0 lists the open decisions. Don't invent service details (pricing, features, name); use `[Service]` placeholders and ask.

## Animation: code, not AI video (decision 50)

**Don't spend credits on AI video.** Since Episode 3, characters are animated in code from approved poses ("limited animation"): key poses, smear frames, afterimages, a living idle (`alive`: breathing, weight shift, hair and blazer in the wind), squash and stretch, plus the quality pass (anti-aliased effects, contact shadows, bloom, the `HQ` encode). The rules are in [brand/style.md](brand/style.md#limited-animation-from-episode-3); the reference is `render/motion_demo.py`.

- Don't call ElevenLabs video (`creative_generate_video`, Seedance, Veo, LTX), Higgsfield or Gemini/Veo for an episode. Episode 2's four clips cost ~67K credits (~$12) and the owner judged them not worth it and not feasible at several videos a day.
- When an action needs a pose the library lacks, generate the **pose** (a still, `tools/gen_image.py`, about $0.07) and animate it in code. Check `brand/characters/hiro.md` for existing poses first.
- An exception needs the owner's explicit OK for that specific shot, after pricing it with `estimate_only` on the cheapest model (LTX-2 Fast ≈ 1,450 credits per clip).

## Direct access to generation tools

- **Python:** use the repo's `.venv` (`.venv/Scripts/python`), which has everything in `tools/requirements.txt` plus `openai`. Don't rely on scratch environments.
- **OpenAI images:** `tools/gen_image.py`, which attaches approved art as `--ref` images to keep characters consistent, supports `--transparent`, and logs token usage to `logs/image_generations.csv`. Default model `gpt-image-2.6-sunburst` (transparent backgrounds); `gpt-image-2` can't do transparency. Test outputs go to `review/` (git-ignored); copy approved ones into `brand/`. The key comes from `OPENAI_API_KEY` (currently a Windows user environment variable) or a git-ignored `.env`. **Never print or commit the key. Ask the owner before spending on a new kind of batch.**
- **ElevenLabs:** the official `elevenlabs` plugin is installed (user scope), with a remote MCP server `plugin:elevenlabs:elevenlabs` (OAuth). Once signed in, use it for voice generation and speech-to-text (word timestamps for captions).

## Keep the docs current

The owner wants everything documented as we go so nothing is lost. After any meaningful step, update **[PIPELINE.md](PIPELINE.md)** (the status table and lessons learned) and **[DECISIONS.md](DECISIONS.md)** (new decisions with the reason; move resolved items out of "Still open"), as well as the file the step belongs to.

## Brand and episodes

- `brand/style.md` holds the visual rules (palette, art style, no text in AI images, on-screen devices). `brand/characters/<name>.md` holds a character bible and its Higgsfield prompts. Keep new characters and episodes consistent with these.
- Character art is made in **ChatGPT and Gemini** (not Higgsfield, for now), driven by the user's Claude browser extension using the prompts in `prompts/claude-in-chrome/`. Downloads land in the user's Downloads folder; review them there, then move approved images into `brand/characters/<name>/` and make transparent versions with `tools/cutout.py` (into `cutouts/`).
- The narrator is an off-screen ElevenLabs voice ("Arc Narrator"), not Hiro; Hiro never speaks. Voice, model and settings are recorded in `brand/voice.md` and must stay identical across episodes. Each episode's `narration.md` is generated from its `script.md` with `tools/make_narration.py` (one clip per section, numbers spelled out, "resume" written "résumé" so the voice says the noun), and so is the matching voiceover prompt in `prompts/claude-in-chrome/`; regenerate both when the script changes.
- `render/` holds code that renders finished episodes with Pillow + numpy + ffmpeg (Python). `kit.py` has the shared pieces and every style.md device; `sound.py` makes the effects and music (synthesized, in `brand/audio/`) and the −14 LUFS mix; `ep01_full.py` is Episode 1, one Scene per script section, timed by each clip's `<clip>.words.json`. Review with `--stills` before rendering video. For a new episode, copy `ep02_full.py`'s structure (fight scenes, HP bar, hits, arena; skip its `video()` clips), animate characters with the limited-animation kit, encode with `Encoder(out, **HQ)`, and add new devices to the kit. Never mirror Hiro's art (the streak would switch sides).
- `episodes/NN-<slug>/` holds `research.md` (every claim, its source and the allowed wording) and `script.md` (narration lines start with `>`, with directions under each). Any statistic in a script must appear in that episode's research.md.

## Reference library

- `research/instagram/<handle>/` holds teardowns of pages we model: a README with the analysis, `posts.json`/`reels.csv` with per-post stats, `scripts/` and `frames/`. To tear down a new page, follow [research/instagram/METHOD.md](research/instagram/METHOD.md) (tools `ig_capture` → `ig_dataset` → `ig_media` → `yt_captions`). Raw captures stay in the temp folder, never in the repo.
- `research/videos/<date>_<slug>/` holds the source material we work from: `transcript.md` (by chapter, with timestamped links), `transcript.json` (raw segments) and `notes.md` (takeaways).
- When a question touches a topic a reference video covers (Higgsfield, AI video workflows, content strategy), read its `notes.md` first and quote the transcript with timestamp links.
- The README's table indexes every video. Add new ones with `tools/fetch_transcript.py` (setup is in the README), then add a row to that table.
