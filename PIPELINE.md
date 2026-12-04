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
| 6 | Animatic | ✅ hook test ([hook_animatic_v1.mp4](episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1.mp4)); superseded by step 7 |
| 7 | Full render (no-plug cut) | ✅ [render/ep01_full.py](render/ep01_full.py): all 12 recorded sections from script.md's directions, word-timed. **`episodes/01-every-type-of-job-seeker/export/ep01_v1.mp4`**: 5:38.4, 1920×1080, 30 fps, H.264 + AAC, 25 MB (git-ignored; rebuild with one command). [Contact sheet](episodes/01-every-type-of-job-seeker/export/ep01_v1_contact_sheet.jpg) |
| 8 | Polish | ✅ synthesized music and 224 effect cues (one on every graphic entrance), music 20 dB under the voice, **−14.0 LUFS, true peak −1.3 dBFS**, captions on real word timestamps |
| 9 | Cover, caption, publish | ✅ **v2 with the LandedBy waitlist plug, licensed voice (Creator plan): `export/ep01_v2.mp4`, 6:14.5, −14.0 LUFS** ([contact sheet](episodes/01-every-type-of-job-seeker/export/ep01_v2_contact_sheet.jpg)); caption updated. Publish once landedby.com is live. Earlier note: 🔶 [cover_v1.png](episodes/01-every-type-of-job-seeker/export/cover_v1.png) and [caption.txt](episodes/01-every-type-of-job-seeker/export/caption.txt) done. **Before publishing:** re-record the narration on a paid ElevenLabs plan (decision 22) and re-render (`render/ep01_full.py`, about 2 minutes). Clips 06 and 12b and the plug's scenes wait on the service. |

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
| 8 | **Voice** | **Claude Code with the ElevenLabs plugin** (one flow per episode, one node per clip, settings in [voice.md](brand/voice.md)); the browser runs remain a fallback | clip text → `episodes/NN/audio/*.mp3` + `*.words.json` | You only choose the voice. Record on a paid plan (commercial license). The speech call returns word timestamps. |
| 9 | **Check the voice** | [tools/narration_qc.py](tools/narration_qc.py) | clips → measurements | Pace against target, real pauses at sentence ends, loudness, peaks. Flagged clips get one re-record; the better take wins. |
| 10 | **Render** | [render/](render/README.md) (`kit.py` + an episode file) | words + art + set → stills → mp4 | One Scene per section, graphics placed on the words that name them. Review `--stills` first; the full episode renders in about 2 minutes. |
| 11 | **Sound** | [render/sound.py](render/sound.py) | cues + voice → mix | Synthesized effects on every graphic entrance, music ducked about 20 dB under the voice, −14 LUFS, true peak under −1.5 dBTP. `--audio-only` re-mixes without re-rendering. |
| 12 | **Publish and review** | you | → Instagram, YouTube, TikTok | Caption template in the script; numbers at 48 h and 7 days. |

## Direct access (set up 2026-12-03)

The browser runs still work, but Claude Code can now do two steps itself:

| Step | Direct route | Status |
|---|---|---|
| Art (step 4) | `tools/gen_image.py` (OpenAI image API, approved art attached as references, optional transparent background, so no cutout step) | **Working** (2026-12-03, after the owner added $10 of API credit; API billing is separate from ChatGPT). Comparison test: [model_comparison_2026-12-03.png](brand/characters/hiro/tests/model_comparison_2026-12-03.png). Both models reproduce Hiro faithfully. **Default: gpt-image-2.6-sunburst**: native transparent background with clean edges, about 25 s per image, 1,372 output tokens. **gpt-image-2**: the closest match to the ChatGPT art, but no transparency and 5,488 output tokens. Use one model per episode so the look stays consistent. |
| Voice (step 8) and caption timing | The ElevenLabs plugin (official, a remote MCP server) | **Used for all of Episode 1** (2026-12-03): auditions, 12 clips, 5 re-records and word timestamps, without the browser. Its tools load in a **new Claude Code session**. |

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

### Finishing Episode 1 (2026-12-03, second session)

- **The speech call already returns word timestamps.** No speech-to-text pass needed; save them with `narration_qc.py --words`.
- **ElevenLabs' word end times run into the next silence,** so gaps between timestamps understate pauses (0.04 s where the audio has 0.3 s). Measure pauses from the audio at the sentence boundaries the timestamps point to.
- **Same settings, different takes: pace varies about ±10%.** One re-record fixed 3 of 5 flagged clips; short clips (under 10 s) swing the most.
- **The Free plan queues generations** ("concurrency limit… retrying"); all 11 clips still finished in about 2 minutes.
- **gpt-image-2.6-sunburst with the sheet, the current look and the form's own image as references: 7 of 7 passed first try**, about $0.07 an image. Asking for a **back view** solves "turn around" without mirroring (which would move the streak).
- **Archivo Black has no ✓ glyph**; draw ticks. The caption markup characters (`* + ^ ~`) can't appear as literal text in cards ("QUEST + 2" lost its plus).
- **Leave time for a tick to read:** the first cut ticked the quest 0.2 s before the whip pan. Holds are now 1.1 s after a type.
- **Title cards must avoid the character** (anchored right of Hiro); a level-up banner needs room above the lanyard.
- **Mixing by numbers:** the first music level measured 23 dB under the voice, likely inaudible on phones; 20 dB is the setting now. An audit of cues against entrances found four silent ones.
- **The export is about 25 MB at CRF 18** for 5:38 of mostly flat graphics; renders are fast (2 minutes, 8 processes; stills in 5 seconds).

## Running costs so far

ChatGPT and Gemini (existing subscriptions); no Higgsfield.

| Episode 1 | Spend |
|---|---|
| OpenAI images (API) | Model test 2 images (earlier session) + 7 Episode 1 images: 24.6k input and 9.6k output tokens, about **$0.49** (image input $8/M, output $30/M; [log](logs/image_generations.csv)) |
| ElevenLabs | **Free plan: 8,681 of 10,000 monthly credits** (auditions 682, clips 5,389, re-records 2,610). $0, but not licensed for commercial use. Starter (about $6/month, 30,000 credits) covers the re-record (about 5,730). |
| Music and effects | $0 (synthesized in code) |
