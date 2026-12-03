# Renderer

Code that turns **voice clips + word timestamps + character art + the set** into a finished video, using Python (Pillow) to draw frames, numpy to make and mix the sound, and ffmpeg to encode. No editor needed.

| File | What it is |
|---|---|
| [kit.py](kit.py) | **Shared pieces**: colors, fonts, easing, word-timed captions (`Words`, `build_captions`), placement (`put`, `put_feet`), every device in style.md (below) and the ffmpeg `Encoder`. New episodes import from here. |
| [ep01_full.py](ep01_full.py) | **Episode 1, the whole thing.** One `Scene` class per script section, timed by the clip's word timestamps; every graphic entrance registers a sound cue. Sections render in parallel, join, and get muxed with the soundtrack. → `episodes/01-…/export/ep01_v1.mp4` |
| [sound.py](sound.py) | **Soundtrack**: 17 synthesized sound effects, a 16-bar lo-fi music loop (all original, made in code; saved in `brand/audio/`), and `build_mix`: voice + effects on every cue + music ducked under the voice, normalized to −14 LUFS, true peak under −1.5 dBTP |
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

## Next

- When the service exists: add scenes for clips 06 and 12b (the plug's product screen and the badge pop that the script originally placed there), insert them in `SCENES`, re-render.
- Episode 2: copy `ep01_full.py`'s structure, keep `kit.py` and `sound.py` as they are, and add new devices to the kit rather than to the episode file.
- Hiro is still a cutout that slides; a few Veo/Seedance motion shots could replace key beats later.
