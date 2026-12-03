# How we make an episode

This is the production process **as actually used for Episode 1** (2026-12-03). It replaces the Higgsfield-based pipeline first sketched in the plan. Who does what: **you** run things in your browser and judge by eye and ear; **Claude Code** writes, researches, reviews files and renders; the **Claude browser extension** does the clicking in ChatGPT and ElevenLabs.

```
topic ─► research.md ─► script.md ─► narration.md ─► voice clips ──────┐
             (sources)     (beats +       (clip text)    (ElevenLabs)     │
                            visuals)                                      ▼
character bible ─► art (ChatGPT) ─► review ─► cutouts ───────────► render/ ─► animatic ─► rough cut ─► polish ─► publish
```

## Episode 1 status

| # | Step | Status |
|---|---|---|
| 1 | Research and script | ✅ [research.md](episodes/01-every-type-of-job-seeker/research.md), [script.md](episodes/01-every-type-of-job-seeker/script.md): 1,104 words, about 5:52. The plug waits on the service. |
| 2 | Character design | ✅ [brand/characters/hiro.md](brand/characters/hiro.md), [brand/style.md](brand/style.md) |
| 3 | Character art | ✅ master sheet + 9 assets + cutouts in [brand/characters/hiro/](brand/characters/hiro/); 6 more poses and 3 silhouettes generated directly by Claude Code for the full render ([list](brand/characters/hiro.md#approved-assets), about $0.49) |
| 4 | Narration text | ✅ [narration.md](episodes/01-every-type-of-job-seeker/narration.md): 12 clips now, 2 later |
| 5 | Voice | ✅ draft: all 12 no-plug clips recorded by Claude Code through the ElevenLabs plugin (voice "hiro scripts", speed 0.93; [measurements](brand/voice.md#episode-1-measurements-final-takes-2026-12-03)), 5:24, 189 words per minute, with word timestamps. **Recorded on the Free plan: re-record on a paid plan before publishing.** |
| 6 | Animatic | 🔶 hook done: [hook_animatic_v1.mp4](episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1.mp4) ([key frames](episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1_stills.png)) |
| 7 | Rough cut (whole episode) | ⬜ extend the renderer to sections 2–12 once the clips exist. Steps 5–9 are bundled in the next-session prompt: [prompts/next-session/01-finish-episode-1.md](prompts/next-session/01-finish-episode-1.md) |
| 8 | Polish | ⬜ music, sound effects, loudness about −14 LUFS, exact caption timing |
| 9 | Cover, caption, publish | ⬜ caption template in script.md; publishing waits on the service and the landing page |

## The steps

| # | Step | Who and tool | In → out | Notes |
|---|---|---|---|---|
| 1 | **Research** | Claude Code (web search) | topic → `research.md` | Every statistic gets a source, caveats and **allowed wording**. Popular but shaky numbers are listed under "deliberately left out". |
| 2 | **Script** | Claude Code | research → `script.md` | Follow the blueprint ([plan §5](strategy/instagram-job-seeker-page.md)). Narration lines start with `>`, with on-screen directions under each. Section times assume about 188 words per minute. |
| 3 | **Character design** (once per character) | Claude Code | → `brand/characters/<name>.md` | Bible + prompts. The approved sheet overrides the text. |
| 4 | **Art** | Browser extension in **ChatGPT** ([Run 1](prompts/claude-in-chrome/01-hiro-character-sheets.md): sheets; [Run 2](prompts/claude-in-chrome/02-hiro-episode-1-assets.md): episode assets) | prompts → your Downloads folder | Run 2 stays **in the approved sheet's chat**, so no file uploads are needed. Run 1 took about 6 minutes, Run 2 about 14. |
| 5 | **Review the art** | Claude Code | Downloads → `brand/characters/<name>/` | Only files downloaded after the run started are opened. Claude Code crops heads next to the master to check the face and streak, checks for text, and saves keepers with clear names. |
| 6 | **Cutouts** | `tools/cutout.py` | images → `cutouts/*.png` | Removes only the white connected to the edges, so white sneakers, shirts and paper survive. Checked on a dark background. |
| 7 | **Narration text** | generated from `script.md` | → `narration.md` + the voiceover prompt | One clip per script section; numbers spelled out. Regenerate, never hand-edit. |
| 8 | **Voice** | Browser extension in **ElevenLabs** ([Run 3](prompts/claude-in-chrome/03-narrator-voice-audition.md): audition; [Run 4](prompts/claude-in-chrome/04-episode-1-voiceover.md): recording) | clip text → Downloads | You listen and approve; the extension can't hear. Record on a paid plan (commercial license). |
| 9 | **Check the voice** | Claude Code (ffmpeg) | clip → measurements | Pace (words per minute against the target), pauses between sentences, loudness and peaks. Saved under `episodes/NN/audio/`. |
| 10 | **Animatic / rough cut** | `render/` (Python + ffmpeg) | voice + cutouts + set → mp4 | Scene changes follow the clip's pauses. See [render/README.md](render/README.md). A scene renders in about 10 seconds. |
| 11 | **Polish** | editor or renderer | → final mp4 | Music under the voice, sound effects on every entrance, loudness, exact word-timed captions. |
| 12 | **Publish and review** | you | → Instagram, YouTube, TikTok | Caption template in the script; numbers at 48 h and 7 days. |

## Direct access (set up 2026-12-03)

The browser runs still work, but Claude Code can now do two steps itself:

| Step | Direct route | Status |
|---|---|---|
| Art (step 4) | `tools/gen_image.py` (OpenAI image API, approved art attached as references, optional transparent background, so no cutout step) | **Working** (2026-12-03, after the owner added $10 of API credit; API billing is separate from ChatGPT). Comparison test: [model_comparison_2026-12-03.png](brand/characters/hiro/tests/model_comparison_2026-12-03.png). Both models reproduce Hiro faithfully. **Default: gpt-image-2.6-sunburst**: native transparent background with clean edges, about 25 s per image, 1,372 output tokens. **gpt-image-2**: the closest match to the ChatGPT art, but no transparency and 5,488 output tokens. Use one model per episode so the look stays consistent. |
| Voice (step 8) and caption timing | The ElevenLabs plugin (official, a remote MCP server) | **Connected** (signed in 2026-12-03). Its tools load in a **new Claude Code session**. |

Sign-in tip: `claude mcp login` needs an interactive terminal. When Claude Code can't provide one, it opens a separate PowerShell window that runs the command, and the owner approves in the browser.

## How the browser-extension handoff works

1. Claude Code writes a run file in `prompts/claude-in-chrome/` (rules, steps, exact prompts, a checklist, a report format).
2. You paste the box into the extension. It stops whenever a choice needs your eyes or ears.
3. It downloads results to Downloads and writes a report.
4. You tell Claude Code "it's done". It opens **only the files newer than the run's start**, reviews them, saves the keepers into the repo and logs the run in the relevant doc.

Rules every run includes: only the named sites; never buy, upgrade, change settings, share or publish; stop on any login prompt; paste prompts exactly.

## Review checklists

- **Art:** the same face as the master; **the green streak on his left (the right of the picture)**; the outfit as prompted; flat 2D cel-shading; **no text anywhere**; a pure white background.
- **Voice:** the pace is near target (about 205 words per minute in hooks, about 188 overall); 0.3–0.5 s pauses between sentences; no clipping; no mispronounced, added or dropped words (your ear).
- **Animatic:** captions readable (darker green and gold for text on white); stamps don't cover other elements; scene changes land on sentence starts.

## Lessons learned (2026-12-03)

- **Detailed prompts give near-identical results** across tries and even across tools. That's what keeps a character consistent.
- **The streak's side drifted in 3 of 4 sheets.** Always state "his left side, on the right of the picture".
- **"Subtle paper grain" in a prompt produces textured backgrounds.** Asset prompts say "pure flat white, no paper texture".
- **Staying in one chat** kept Hiro consistent across 9 images. In Run 2 his skin came out slightly warmer than the master; use Run 2's look from now on.
- **Gemini's image generation failed during Run 1** (cause unknown). ChatGPT did everything.
- **The brand gold and green are too light for text on white.** Captions use darker shades (see style.md).
- **The narration pace benchmark is about 188 words per minute** (about 205 in hooks), not the 165 first assumed.
- **Hugging Face downloads are blocked on this network**, so there's no local speech-to-text. Workarounds: YouTube captions for research, ffmpeg pause detection for timing. Captions inside sentences are approximate until we get word timestamps.
- **YouTube rate-limits caption requests** after about 60 in a session. The tool resumes.

## Running costs so far

ChatGPT and Gemini (existing subscriptions); ElevenLabs free for the audition, then Starter (about $6/month) for commercial recording. No Higgsfield.
