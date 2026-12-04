# Visual style: the "job hunt arc" world

The rules every character, background and episode follows. AnimeGainz taught us the *structure* (one character, plain set, graphics do the explaining). This look is our own, so we don't borrow their trade dress: **a game interface on graph paper**, not manga panels on cream paper.

Status: **draft v1 (2026-12-03).** Colors and fonts are starting points; finalize them once the first character sheets come back from Higgsfield.

## The world in one line

The job hunt is an RPG and the viewer is the hero. Every video is an **episode**, every fix is a **quest**, every obstacle is a **boss**, and the hero's lanyard badge shows their **level**.

## Palette

| Role | Name | Hex | Used for |
|---|---|---|---|
| Background | Grid paper | `#EEF2F6` | The studio wall, 70% of shots |
| Grid lines | Grid line | `#D5DEE8` | Faint 1-px grid on the background |
| Text, outlines | Ink | `#1B2333` | Captions, UI frames, lineart |
| Wins, "do this" | Offer green | `#1FB56B` | HIRED stamps, checkmarks, the hero's hair streak and laces |
| Mistakes, "don't" | Rejection red | `#E5484D` | REJECTED stamps, ✕ marks, warnings |
| Level up | Hired gold | `#F2B33D` | Gold badge, level-up bursts, final-form moments |
| Data | Candidate blue | `#3B82F6` | Charts, the funnel gauge, blue badge |
| Hero outfit | Blazer navy | `#26335C` | The hero's blazer |
| Move 4, Lv 3 | Finalist purple | `#8B5CF6` | Move 4's hit color, the purple badge |
| Arena wall / floor | Arena ink | `#13192A` / `#0C101C` | Arena mode (below) |

## Art style (for every Higgsfield prompt)

> Modern cel-shaded anime illustration, clean confident lineart, flat colors with one soft shadow tone, subtle paper grain, bright even lighting.

- **No text inside generated images.** Every word (badges, signs, captions) is added in the editor, because AI-rendered text comes out garbled and is impossible to change later.
- Keep characters and locations on **the same image model** (the guide's rule, [31:45](https://www.youtube.com/watch?v=vUr95tjMedQ&t=1905s)).
- Backgrounds stay empty. The editor adds props and graphics.

## Level badge (the progress device that runs across episodes)

The hero always wears a lanyard ID badge. Its color shows where they are in the hiring funnel:

| Level | Badge | Funnel stage |
|---|---|---|
| Lv 1 | Gray, "VISITOR" | Applying, no callbacks yet |
| Lv 2 | Blue, "CANDIDATE" | Getting screens |
| Lv 3 | Purple, "FINALIST" | In interviews |
| Lv 4 | Gold, "HIRED" | Offer accepted (final form) |

Generate the badge **blank**, in the four colors; the label text goes on in the editor.

## Arena mode (added in Episode 2)

**Teaching happens on grid paper; fighting happens in the arena.** Whenever a boss is on screen, the studio goes dark: the same 48-px grid on an ink-navy wall, the grid lines glowing candidate blue, a glowing horizon line, a perspective grid on the floor, red light from the boss's side and a vignette (`kit.arena_background`). The two cross-fade (`kit.studio_arena`). The product plug, the bonus and the CTA go back to the light studio, which separates them from the fight.

- **Colors carry the fight:** each move has its own hit color (green, blue, gold, purple, then gold for the finisher); the win floods the screen gold.
- **Hit combo** (every landed move): a beam from Hiro's fingertip in the move's color, one white flash frame (fading over 0.14 s), screen shake (0.45 s), an impact star with a shock ring, focus lines, a floating "−20", and the HP bar draining with a white "chip" that catches up. The HUD (tracker, HP bar, captions) doesn't shake.
- **HUD:** MOVES tracker top-left (five slots, the fifth a gold "?" FINISHER until it lands); the boss HP bar top-right (x 860–1900); source tags move under the HP bar.
- **Music:** a 128 BPM battle loop replaces the lo-fi loop while the arena is up (0.6 s crossfades).
- Hiro gets a red rim light from the boss's side (`kit.rim_lit`); in the light studio he doesn't.
- Keep it to about half the runtime or less. Contrast is what makes it feel big.

## Limited animation (from Episode 3)

Characters move the way TV anime moves them, **in code, from approved poses**: no AI video (decision 50). The pieces are in `render/kit.py`; the reference is [render/motion_demo.py](../render/motion_demo.py) (`review/motion/motion_demo_v2.mp4`). **Don't use AI video** (ElevenLabs/Seedance, Veo, Higgsfield) for episodes: a missing pose is generated as a still (about $0.07) and animated here.

| Technique | Kit | Use |
|---|---|---|
| **Key poses** | a cutout per pose (~$0.07 each, reused) | Every action is 2–3 strong poses (stance → strike → stance), never a slide |
| **Anticipation** | squash (`sx`, `sy`) + pull back, then release | Before every attack or big move (0.3–0.4 s) |
| **Smear frames** | `smear(img, dx, dy)` | The 2–4 frames between two poses; reads as speed, hides the pose swap |
| **Afterimages** | `tinted_ghost(name, h, color, alpha)` | Trailing the strike in the move's color, fading over 0.35 s |
| **A living idle** (v2, preferred) | `alive(name, h, t, ...)` | Any held pose, at full 30 fps: breathing lifts the chest and shoulders, a slow weight shift (feet planted), hair waving root to tip with lagging, lifting tips, the blazer's edges fluttering; `whip` throws the hair back after a lunge |
| Secondary motion (v1) | `wind(name, h, tq, amp, lean, whip)` | Simpler hair sway on twos; superseded by `alive` |
| **Overshoot and springs** | scale 1.05 → 1; `spring()` in motion_demo.py | Landing a pose, landing a jump |
| **On twos** | `on_twos(t)` | Character motion updates 12 times a second (the anime look); camera and effects stay at 30 |
| **Breathing** | `put_char` / `breathing` | Any held pose |

**Quality pass (every frame from Episode 3):** effects drawn at 2× and scaled down (`impact_aa`, `focus_lines_aa`, `aa_beam`), a soft contact shadow under every standing character (`ground_shadow`), a bloom pass so glows actually glow (`bloom`), and the HQ encode (`Encoder(out, **HQ)`: x264 `tune=animation`, crf 16, preset slow).

Ask for a new pose when an action needs one (an "anticipation" crouch, a turn, a blink). Don't fake a pose by mirroring or heavy warping.

## On-screen devices

| Device | What it looks like | When |
|---|---|---|
| **Character select** | Six game-style cards in a 3×2 grid, each a "?" until revealed | "Every type of…" episodes; open loops |
| **Quest tracker** | Top-left strip of small icons (1…N); current one highlighted, finished ones ticked green | Every numbered list |
| **Quest title card** | A game-UI banner sliding in: small "QUEST 3" above, big title below | Start of each technique or type |
| **Level badge pop** | The badge flips to the next color with a gold burst | When a fix "levels you up" |
| **Boss health bar** | A red bar over an obstacle character (the ATS robot, the recruiter) | "Boss" episodes and beats |
| **Stamps** | REJECTED (red) / HIRED (green), slammed onto a resume | Mistake vs fix |
| **Funnel gauge** | Applied → Screened → Interview → Offer, as a horizontal bar | Diagnosing where someone gets stuck |
| **Resume heat map** | A resume with an eye-tracking glow over the titles | Recruiter-scan beats |
| **Quest calendar** | A Mon–Sun grid that fills in | The copyable weekly plan |
| **Boss HP bar** (Ep 2) | Ink bar with a gold frame, red fill, white damage chip, percentage | Arena mode, top-right |
| **Move tracker** (Ep 2) | MOVES 1–5, ticks green, the 5th is a gold FINISHER "?" | Fight episodes, top-left |
| **The resume that levels up** (Ep 2) | One resume fixed move by move: bold titles → one column → headers → bullets → headline | Any "fix your X" episode |
| **Sticky-note captions** | 2–5 words at a time on a white rounded label with an ink outline; key word in green/red/gold | The whole video |

## Type

Suggested free fonts (Google Fonts): **Archivo Black** for titles and stamps, **Inter Tight ExtraBold** for captions and UI. Captions all caps, 2–5 words at a time, timed to the voiceover's word timestamps.

- Archivo Black is in [fonts/](fonts/) (OFL license included) and is used by the renderer for captions, stamps and banners.
- **Caption text on white labels uses darker shades:** green `#118C4F` and gold `#B07000`. The brand green and gold are too light to read as text on white (found in the first animatic). Red `#E5484D` works as-is.

## Video specs

1920×1080 (16:9), 30 fps, H.264 + AAC. Voiceover about 188 words per minute (about 205 in hooks). Music about 20 dB under the voice, a sound effect on every graphic entrance (whoosh, pop, stamp, flip…), mixed to −14 LUFS with true peaks under −1 dBFS. See [render/README.md](../render/README.md).
