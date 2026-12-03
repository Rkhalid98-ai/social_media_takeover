# Renderer

Code that turns **voice clips + character cutouts + the set** into video, using Python (Pillow) to draw frames and ffmpeg to encode. No editor needed for animatics and rough cuts.

| Script | Makes | Example |
|---|---|---|
| [ep01_hook_animatic.py](ep01_hook_animatic.py) | Episode 1's hook (clip 01), about 18 s | [hook_animatic_v1.mp4](../episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1.mp4) · [key frames](../episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1_stills.png) |

```sh
.venv/Scripts/python render/ep01_hook_animatic.py episodes/01-every-type-of-job-seeker/audio/takes/01_hook_take1.mp3 episodes/01-every-type-of-job-seeker/frames/hook_animatic_v1.mp4 --stills <folder>
```

`--stills` also saves one PNG per key moment, so the look can be reviewed without playing the video. Needs Pillow (in `tools/requirements.txt`) and ffmpeg on PATH.

## The format (scene grammar)

This is the look approved on 2026-12-03. New scenes should follow it.

**Timing**
- **Scene changes land on sentence starts.** The renderer finds the pauses in the voice clip (ffmpeg `silencedetect`, at −40 dB for 0.25 s or more) and lines them up with the sentence groups in the script. If the counts don't match, it falls back to spreading sentences by character count.
- **Captions:** 2–5 words at a time, timed by character count within each sentence (approximate until we have word timestamps). Each caption pops in over 0.08 s and stays until the next one.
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

**Devices built so far** (reuse these functions): `caption_image` (sticky note, with `*red*`, `+green+`, `^gold^` markup), `stamp_image`, `resume_image` (empty / wrong-job versions), `card_image` (number, "?", outline, ghost silhouette), `silhouette`, `banner_image`, plus `put` / `put_feet` placement and `ease`.

**Colors:** ink `#1B2333`; red `#E5484D`; caption green `#118C4F`; caption gold `#B07000`; card numbers in brand gold `#F2B33D`. See [../brand/style.md](../brand/style.md).

## Next

- Pull the shared pieces into a `render/kit.py` once a second scene needs them, rather than copying code.
- Add the quest tracker, quest title cards, level-badge pop and charts (all specced in style.md) as sections 2–12 call for them.
- Swap approximate caption timing for real word timestamps when available (ElevenLabs' timestamped export, or an editor's auto-captions).
