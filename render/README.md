# Renderer

Code that turns **voice clips + word timestamps + character art + the set** into a finished video, using Python (Pillow) to draw frames, numpy to make and mix the sound, and ffmpeg to encode. No editor needed.

| File | What it is |
|---|---|
| [kit.py](kit.py) | **Shared pieces**: colors, fonts, easing, word-timed captions (`Words`, `build_captions`), placement (`put`, `put_feet`), every device in style.md (below) and the ffmpeg `Encoder`. New episodes import from here. |
| [ep01_full.py](ep01_full.py) | **Episode 1, the whole thing.** One `Scene` class per script section, timed by the clip's word timestamps; every graphic entrance registers a sound cue. Sections render in parallel, join, and get muxed with the soundtrack. → `episodes/01-…/export/ep01_v1.mp4` |
| [sound.py](sound.py) | **Soundtrack**: 17 synthesized sound effects, a 16-bar lo-fi music loop (all original, made in code; saved in `brand/audio/`), and `build_mix`: voice + effects on every cue + music ducked under the voice, normalized to −14 LUFS, true peak under −1.5 dBTP |
| [ep02_full.py](ep02_full.py) | **Episode 2, Boss Fight #1.** Same machinery plus the fight system: `arena_keys` (studio ↔ arena per section), `hp0`/`hit()` (beam, flash, shake, impact, −dmg, HP chip), `tick()` (move tracker), `video()` (ElevenLabs clips played full-frame, with HUD and captions on top), `MoveScene` (title card → teach with the boss in the corner → the hit). → `episodes/02-…/export/ep02_v1.mp4` |
| [ep02_covers.py](ep02_covers.py), [ep02_contact_sheet.py](ep02_contact_sheet.py) | Episode 2's vertical cover, YouTube thumbnail and contact sheet |
| [ep01_cover.py](ep01_cover.py) | The cover: "WHICH ONE ARE YOU?" over the six forms (`export/cover_v1.png`) |
| [ep01_contact_sheet.py](ep01_contact_sheet.py) | A key-frame contact sheet taken from the exported mp4 (`export/ep01_v1_contact_sheet.jpg`) |
| [ep01_hook_animatic.py](ep01_hook_animatic.py) | The first test: the hook from take 1, timed by pause detection ([hook_animatic_v1.mp4](../episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1.mp4)). Superseded by ep01_full.py; kept as the simplest example. |

```sh
.venv/Scripts/python render/ep01_full.py                                  # whole episode (about 3 minutes on 8 cores)
.venv/Scripts/python render/ep01_full.py --stills review/stills           # key frames of every section, no video (5 s)
.venv/Scripts/python render/ep01_full.py --stills review/stills --sections 05
.venv/Scripts/python render/ep01_full.py --sections 03,04                 # just these, each muxed with its slice of sound
.venv/Scripts/python render/ep01_cover.py
.venv/Scripts/python render/sound.py                                      # (re)make the effects and music, plus a demo WAV
```

Work loop: change a scene → `--stills` for that section → look → repeat; render video only when the stills are right. Intermediate files go to `episodes/<ep>/build/` (git-ignored).

**Timing comes from words, not guesses.** Each clip has `<clip>.words.json` (ElevenLabs' word timestamps, saved by `tools/narration_qc.py`). A scene asks `self.t("apply anyway")` for the moment a phrase starts, so a re-recorded clip re-times every graphic and caption automatically. If a phrase isn't found, the render stops with its name.

## The format (scene grammar)

This is the look approved on 2026-12-03. New scenes should follow it.

**Timing**
- **Graphics land on the words that name them** (word timestamps). Section changes are **whip pans** (0.28 s out, 0.25 s in, with motion blur) during the hold after each clip: 0.6 s normally, 1.1 s after a type section so the quest tick reads, 3.6 s after type 6 for the level-up, 3.2 s on the end card.
- **Captions:** built from the word timestamps (`build_captions`): up to 4 words or 22 characters, broken at punctuation, never a lone word. Each pops in over 0.08 s and stays until the next one, or clears during a pause longer than 0.7 s. Statistics show as digits (`subs`: "twelve thousand" → "12,000"); key phrases take a color (`highlights`).
- **Stamps** slam in on the caption that says the keyword ("EMPTY", "WRONG JOB", "HARDEST"): they scale from 1.8× to 1× over 0.12 s.
- **Character entrances** slide in over 0.45 s with an ease-out. **Whip transitions** push the whole scene sideways over 0.25 s.
- **Cards** pop in one after another, 0.12 s apart (scale 0.6 → 1 over 0.25 s), starting in the pause before their sentence.
- The video holds 0.6 s after the voice ends.

**Layout (1920×1080)**
- The set: `brand/assets/grid-studio-1920x1080.png`, with the floor line at y=742.
- Characters: cutouts scaled to **700 px tall, feet at y=905**. Single character: x≈600, with a prop on the right at x≈1180. Two characters: x≈560 and x≈1360.
- Captions: centered at **y=985**, on a white rounded label (radius 24, ink outline 6 px), Archivo Black 56 px.
- Character-select grid: six cards of 260×320 in a 3×2 grid, 300 px apart horizontally and 360 px vertically, starting at x=530, y=150. The "CHOOSE YOUR TYPE" banner sits at y=80.
- Stamps: rounded outline 10 px in the stamp color, rotated −9° to −12°.

**Layout added for the full episode**
- Hiro sits at **x≈420** whenever graphics share the frame (infographics use x 700–1800); alone, he's centered.
- **Quest tracker** top-left at (28, 24). **Source labels** top-right. **Title cards** at y=220, left edge at x=660 so they never cover Hiro. **Quest banners** at y≈300–330, x=1180.
- Silhouettes (recruiter, hiring manager, friend) stand on the same feet line as Hiro, at 430–690 px tall.

**Devices** (all in kit.py, all cached): `caption_image` (markup `*red*` `+green+` `^gold^` `~muted~`), `stamp_image`, `card_image` (number, "?", face, tick, dim, ghost), `banner_image`, `cursor_image`, `title_card`, `tracker_image`, `quest_banner` (with its checkbox), `source_tag`, `tag_pill`, `text_card` (header strip + markup lines), `speech_bubble`, `chat_bubble`, `counter_image`, `stopwatch`, `heatmap_resume`, `resume_image`, `resume_text`, `envelope`, `checklist_card`, `apply_button`, `search_bar`, `result_row`, `door_image`, `line_chart`, `timeline_image`, `crowd`, `thought_bubble`, `certificate`, `bars_image`, `funnel_image`, `calendar_image`, `burst`, `badge_card` (from the level-badge art, label added in code), `boss_bar`, `boss_stopwatch`, `profile_card`. Placement: `put`, `put_feet` (with `sx` for a turn-around squash), `put_tl`; motion: `ease`, `ease_in`, `ease_io`, `ease_back` (pop overshoot), `prog`.

**Never mirror Hiro's art**: flipping puts the streak on the wrong side. A turn is a squash to zero width and back with the other image (front ↔ back view).

**Sound grammar** (sound.py): every graphic entrance has a cue: whoosh (slides, whips), pop (cards, bubbles, labels), stamp, flip (card flips), tick (counters, checklists), ding (quest done, a fix), levelup, type, plus a few accents (alarm, error, ghost, tap, burst, rise, drop, boss). Music sits about 20 dB under the voice while he talks (measured from the stems) and comes up about 6 dB in the holds. The mix is normalized to −14 LUFS with true peaks under −1.5 dBTP (Episode 1: −14.0 LUFS, −1.4 dBFS).

**Colors:** ink `#1B2333`; red `#E5484D`; caption green `#118C4F`; caption gold `#B07000`; card numbers in brand gold `#F2B33D`. See [../brand/style.md](../brand/style.md).

## Added for Episode 2 (2026-12-04)

**Kit:** `arena_background`, `studio_arena`, `outer_glow`, `boss`, `rim_lit`, `hp_bar`, `move_tracker`, `impact`, `focus_lines`, `dmg_text`, `big_text`, `shake`/`offset_frame`, `flash`, `camera` (zoom), `confetti`, `sparkles`, `breathing`/`put_char` (idle breathing and a squash-and-stretch landing, so Hiro is never a still cutout), `VideoClip` (decodes an AI clip once to 1080p/30 fps JPEGs in `build/clips/`), `fight_resume` (one resume, a flag per fix, with a layout dict so graphics can point at its rows), `heat_overlay`/`scan_path` (an illustrated skim path), and `calendar_image` now takes a custom week.

**Sound:** `hit`, `slash`, `charge`, `glitch`, `shatter`, `victory`, and `battle_loop_v1.wav` (128 BPM, A minor). `build_mix(..., battle_spans=, limit_db=)`: the battle loop plays under arena time (computed from the scenes), and Episode 2 adds a −3 dBFS limiter because sharp impacts overshoot about 2 dB in the AAC encode (lesson in PIPELINE.md).

**Video clips (Episode 2 only; retired by decision 50, don't use for new episodes):** start frames were composed **in code** (arena + cutouts; `episodes/02-…/frames/v*_start.png`), so characters stay exact, then animated by Seedance 2.5 through ElevenLabs. Clips live in `episodes/02-…/video/` (committed; they cost credits). A clip can start mid-way (`video(name, t0, t1, start=1.0)`) to land its best moment on a beat.

## Limited animation (2026-12-04)

[motion_demo.py](motion_demo.py) is the reference: Hiro idle → anticipation → smear → strike with afterimages → hair whip → smear back → landing, 6 s rendered in 8 s, $0. Kit: `on_twos`, `mesh_warp` (Pillow MESH transform; no SciPy needed), `wind` (hair sway + body lean + whip, cached per 1/12 s), `smear`, `tinted_ghost`. Rules in [style.md](../brand/style.md#limited-animation-from-episode-3).

**v2 (quality pass):** `alive` (breathing, weight shift, root-to-tip hair, blazer flutter; uses `mesh_warp2` with 2-D displacement), `impact_aa`, `focus_lines_aa`, `aa_beam`, `ground_shadow`, `bloom`, and `HQ` encoder settings. Output: `review/motion/motion_demo_v2.mp4` (6 s in about 35 s on one core).

## Next

- Boss 2 ("Tell me about yourself", teased at the end of Episode 2): reuse `MoveScene`, `hit()` and the arena; design the boss (an interviewer's chair silhouette is the teaser).
- Move `Scene`/`MoveScene` into the kit once a third episode uses them.
