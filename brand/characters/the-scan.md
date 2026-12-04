# Boss 1: The Scan (the Seven-Second Scan)

Status: **approved (2026-12-04)** for Episode 2. The reference for every image of The Scan is [the-scan/the-scan_v1.png](the-scan/the-scan_v1.png) (transparent background); a cropped copy for the renderer is [the-scan/the-scan_v1_cutout.png](the-scan/the-scan_v1_cutout.png).

![The Scan](the-scan/the-scan_v1.png)

Uses the world rules in [../style.md](../style.md). It's the first **boss** of the job hunt ("every obstacle is a boss").

## Who it is

The recruiter's first look at a resume, about seven seconds in Ladders' eye-tracking study, turned into a monster. It doesn't read; it **scans**: a red beam from its eyes sweeps the page and moves on. It's beaten by resumes that are easy to skim. Teased as a silhouette on Episode 1's end card ("next: the 7-second scan") and fought in Episode 2.

It never speaks (like Hiro). Its "voice" is sound design: the `boss` rumble, `glitch` when it's hurt, `shatter` when it's defeated.

## Design (locked by the approved image)

| Part | Spec |
|---|---|
| Body | A huge floating stopwatch, matte dark ink-navy metal, a thick rim with **red light segments**, a crown button and a side button on top |
| Face | A dark smoked-glass dial with **two sharply slanted, glowing red eyes** and a single red clock hand across it like a scar |
| Hands | Two small detached mechanical claw-hands made of black clock hands, floating at its sides |
| Glow | Red, around the eyes and (added in code) around the whole body, so it reads on the dark arena |
| Attack | A red scanning beam from its eyes (drawn in code, and in the V1 video clip) |

**Prompt used** (gpt-image-2.6-sunburst, transparent, 1024×1024, with `hiro_determined-blue_v1.png` attached for the art style; design 1 of 2 chosen for the red rim segments):

```
An original anime video-game boss monster called The Scan, front view, full body, transparent background, no text, no numbers, no letters. It is a huge floating stopwatch creature: a round body of matte dark ink-navy metal with a thick rim, a crown button and side button on top, its dial is a dark smoked-glass face with two glowing, sharply slanted angry red eyes, and a single red clock hand across it like a scar. Two small detached mechanical claw-hands made of black clock hands float at its sides. A faint red glow around the eyes. Menacing but clean and graphic, like a stylish boss from a modern anime game. Modern cel-shaded anime illustration, clean confident lineart, flat colors with one soft shadow tone, bold shapes that read at small size.
```

## In the renderer

- `kit.boss(height, glow10, hurt)`: the cutout with its red outer glow; `hurt=True` is the white-hot hit frame.
- Episode 2 draws it bobbing (`draw_boss`), knocked back on each hit, glitching sideways below 20 HP, and in the corner (`BOSS_AWAY`) while a move is being taught.
- The HP bar is `kit.hp_bar(hp, chip, title)`, titled "BOSS 1 · THE 7-SECOND SCAN".

## In video (ElevenLabs, Seedance 2.5): Episode 2 only

> Retired: future fights animate The Scan in code (bob, knockback, glitch, `boss(hurt=True)`); no AI video (decision 50).

The start frames are composed in code (arena + this cutout), so the design stays exact. V1 (the reveal) and V4 (the shatter) kept it on-model; see [Episode 2's script](../../episodes/02-beat-the-7-second-scan/script.md).
