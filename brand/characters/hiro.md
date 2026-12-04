# Hero character: Hiro (working name)

Status: **master sheet approved (2026-12-03).** The reference for every image of Hiro is [hiro/hiro_sheet_v1.png](hiro/hiro_sheet_v1.png) (ChatGPT, Run 1, the 14:39 try). When the sheet and the text below disagree, **the sheet wins**.

![Hiro master sheet](hiro/hiro_sheet_v1.png)

Uses the world rules in [../style.md](../style.md).

**Details the master sheet locked in** (repeat these in prompts when a detail drifts):
- The green streak is on **his left** side: on the **right of the picture** when he faces us, and visible in the right-facing side view.
- The tired shadows under his eyes are clearly visible: part of his look, not a mistake.
- The badge is a light card in a clear holder with a clip, on a black lanyard.
- The trousers came out dark charcoal, almost black. Keep them that way.

## Approved assets

Made in ChatGPT on 2026-12-03 ([Run 2](../../prompts/claude-in-chrome/02-hiro-episode-1-assets.md), in the master sheet's chat). All nine passed review on the first try: the streak is on the correct side in every one, and the face matches. Transparent versions are in [hiro/cutouts/](hiro/cutouts/), made with `tools/cutout.py`.

| Asset | File | Script name |
|---|---|---|
| Master sheet | [hiro_sheet_v1.png](hiro/hiro_sheet_v1.png) | `@Hiro` |
| Expression sheet (6) | [hiro_expressions_v1.png](hiro/hiro_expressions_v1.png) | reaction shots |
| Default pose | [hiro_hands-in-pockets_v1.png](hiro/hiro_hands-in-pockets_v1.png) | test shot / normal Hiro |
| New Grad | [hiro_newgrad_v1.png](hiro/hiro_newgrad_v1.png) | `Hiro NewGrad` |
| Career Switcher | [hiro_switcher_v1.png](hiro/hiro_switcher_v1.png) | `Hiro Switcher` |
| Laid-Off Pro | [hiro_laidoff_v1.png](hiro/hiro_laidoff_v1.png) | `Hiro LaidOff` |
| Gap Returner | [hiro_returner_v1.png](hiro/hiro_returner_v1.png) | `Hiro Returner` |
| Overqualified | [hiro_overqualified_v1.png](hiro/hiro_overqualified_v1.png) | `Hiro Overqualified` |
| Perfect-on-Paper | [hiro_perfect_v1.png](hiro/hiro_perfect_v1.png) | `Hiro Perfect` |
| Level badges | [../assets/level-badges_v1.png](../assets/level-badges_v1.png) | `Badge` |

**Added 2026-12-03 for the full Episode 1 render** (Claude Code with [tools/gen_image.py](../../tools/gen_image.py): gpt-image-2.6-sunburst, transparent background, 1024×1536, with the master sheet and the hands-in-pockets image as references, plus the form's own image for form variants). All seven passed the art checklist on the first try: the face matches, the streak is on the right of the picture in every front view, and there's no text. Cropped versions are in [hiro/cutouts/](hiro/cutouts/).

| Asset | File | Used for |
|---|---|---|
| Shocked gulp (sweat drop, hands up) | [hiro_shocked_v1.png](hiro/hiro_shocked_v1.png) | §2 "seven seconds to make sense" |
| Thinking (hand on chin) | [hiro_thinking_v1.png](hiro/hiro_thinking_v1.png) | §10 track your numbers |
| Determined, **blue badge** (Lv 2) | [hiro_determined-blue_v1.png](hiro/hiro_determined-blue_v1.png) | After the level-up; §12 |
| New Grad pressing a button | [hiro_newgrad-apply_v1.png](hiro/hiro_newgrad-apply_v1.png) | §3 "apply anyway" |
| Career Switcher, back view | [hiro_switcher-back_v1.png](hiro/hiro_switcher-back_v1.png) | §3 "pointing the wrong way" (mirroring the art would put the streak on the wrong side) |
| Laid-Off Pro on his phone, box on the floor | [hiro_laidoff-phone_v1.png](hiro/hiro_laidoff-phone_v1.png) | §5 "start now… tell your old coworkers" |
| Silhouettes: recruiter at a desk, hiring manager, friend | [../assets/silhouettes/](../assets/silhouettes/) | §4, §8, §9 (solid ink, no faces) |

Cost: 24.6k input and 9.6k output tokens, about $0.49 (logged in `logs/image_generations.csv`).

**Drift to watch:** compared with the master sheet, the Run 2 images have slightly warmer (tanner) skin and bolder lineart. They match *each other*, which is what matters within an episode. For future batches, treat the **Run 2 look as current**, and attach [hiro_hands-in-pockets_v1.png](hiro/hiro_hands-in-pockets_v1.png) alongside the master sheet as a second reference.

Preview of all six forms on the set: [episodes/01-every-type-of-job-seeker/frames/lineup_preview.png](../../episodes/01-every-type-of-job-seeker/frames/lineup_preview.png).

**Run 1 log (2026-12-03):** ChatGPT made 3 sheets; Gemini made only 1 before it stopped working (cause unknown). All four came out nearly identical, so the prompt holds the design steady. Rejected: the streak on the wrong side (3 of 4), a paper-texture background (1), a pin without the arrow and a side view facing the wrong way (Gemini). Rejected sheets stay in Downloads, not the repo.

**Added 2026-12-04 for Episode 2** (Claude Code, `tools/gen_image.py`: gpt-image-2.6-sunburst, transparent, 1024×1536, references: master sheet + hands-in-pockets + determined-blue). All six wear the **blue Lv 2 badge** (he leveled up at the end of Episode 1) and passed the art checklist on the first try (face, streak on the right of the picture, blank badge, no text). Cropped versions in [hiro/cutouts/](hiro/cutouts/). Cost: about $0.45 (with the boss, $0.61).

| Asset | File | Used for |
|---|---|---|
| Fighting stance (three-quarter, facing right) | [hiro_stance-blue_v1.png](hiro/hiro_stance-blue_v1.png) | His default pose in the arena; the V2 video's start frame |
| Pointing strike (lunging right, arm out) | [hiro_strike-blue_v1.png](hiro/hiro_strike-blue_v1.png) | Every hit; the beam starts at his fingertip (found from the cutout's alpha) |
| Exhausted (slumped, sweat drop) | [hiro_exhausted-blue_v1.png](hiro/hiro_exhausted-blue_v1.png) | §6 "the grind" |
| Victory (resume held high, shouting) | [hiro_victory-blue_v1.png](hiro/hiro_victory-blue_v1.png) | The V3 video's start frame; BOSS DEFEATED |
| Shocked, blue badge | [hiro_shocked-blue_v1.png](hiro/hiro_shocked-blue_v1.png) | §1–2 (replaces the gray-badge shocked pose from now on) |
| Showing his resume (three-quarter, facing right) | [hiro_showing-blue_v1.png](hiro/hiro_showing-blue_v1.png) | §9 the seven-second test with a friend |
| Head-and-shoulders portrait (1024×1024, transparent) | [hiro_portrait-blue_v1.png](hiro/hiro_portrait-blue_v1.png) | Profile pictures ([options](../../strategy/social-profiles.md#profile-picture-2026-12-04)), channel icons; 1 of 2 variations, about $0.18 |

**In motion (Episode 2):** in the ElevenLabs/Seedance clips (start frames composed in code from these cutouts), Hiro stayed on-model through a slow push-in to a close-up (V2) and a gold energy blast (V3). Strong colored light tints his hair (red in V2, gold in V3); that reads as lighting, not drift. In the arena the renderer adds a red rim light on his right edge (`kit.rim_lit`).

## Who he is

**Hiro** is 23, a few months into a job hunt that isn't working yet: smart, a little tired, stubborn about not giving up. He's the viewer's stand-in, so every fix in an episode is something *he* tries. His **lanyard badge** shows how far he's gotten (gray → blue → purple → gold).

- **Why the name:** short, easy to remember, and it sounds like "hire-o" (*Hiro gets hired*). It's a common Japanese given name, but it's also the name of the lead in Disney's *Big Hero 6*, so check trademark and handle availability before committing. Alternatives: **Ren**, **Kai**, **Juno**.
- **Why a young man:** the "training arc" is a shonen-anime convention, so this reads instantly as anime. Swapping to a female or more androgynous lead only means changing the description in the prompts below. A second recurring character (for example a friend who already got hired) can broaden the cast later.
- **Personality on screen:** determined grin as the default; big anime reactions to mistakes (sweat drop, shock lines); quietly proud when he levels up.

## Design

| Part | Spec | Why |
|---|---|---|
| Build | Lean, average height, natural proportions | A job seeker, not a fighter. Relatable. |
| Hair | Spiky, messy jet-black hair with a navy tint; **one tall cowlick** at the crown; **one offer-green streak** at the front left | The silhouette and the green streak make him recognizable at thumbnail size |
| Eyes | Determined, dark; faint tired shadows underneath | "Three months of applying" |
| Top | **Oversized navy blazer, sleeves pushed to the elbows, over a light-gray hoodie** with the hood outside the collar | Half ready for the office, half still on the couch. Where every job seeker is. |
| Lapel | Small round green pin with an upward arrow | Brand mark; can become the service's logo later |
| Lanyard | ID badge on a lanyard, blank card, color by level | The level system |
| Legs | Slim dark-charcoal trousers (near black on the master sheet) | |
| Shoes | White high-top sneakers with **green laces** | Repeats the hair streak's green |

Colors: blazer `#26335C`, hoodie `#D9DCE1`, hair `#1A1F33` with a `#1FB56B` streak, trousers `#3A3F4B`, badge gray `#9AA3AE`.

## Pilot first: ChatGPT and Gemini (recommended before buying Higgsfield)

**Decided 2026-12-03:** make Episode 1 with tools we already pay for, and buy Higgsfield only if the pilot hits the limits listed in the [plan's §0](../../strategy/instagram-job-seeker-page.md).

**Automated with the Claude browser extension** in two runs with a checkpoint between them:
1. [Run 1: character sheets](../../prompts/claude-in-chrome/01-hiro-character-sheets.md). 3 tries each in ChatGPT and Gemini, downloaded and checked.
2. **Checkpoint (done 2026-12-03):** reviewed the downloads and approved the ChatGPT 14:39 sheet, saved as `hiro/hiro_sheet_v1.png`.
3. [Run 2: Episode 1 assets](../../prompts/claude-in-chrome/02-hiro-episode-1-assets.md). Expressions, badges, a test shot and the six forms, all made **in the approved sheet's chat**, so the sheet stays in context without uploading files. This replaces "new chat + attach the sheet" below when the extension is doing the work; if Hiro drifts late in the chat, redo the drifted items by hand with the sheet attached.

| Job | Tool | How |
|---|---|---|
| **Character sheet** | **ChatGPT Images** (gpt-image-2, the same model Higgsfield uses by default) **and Gemini** (Nano Banana; use "Redo with Pro" for the stronger model) | Paste the step 1 prompt below into both, 2–3 tries each. Keep the best as `hiro_sheet_v1.png` in this folder. |
| **Every other image** (expressions, poses, the six forms) | Whichever made the better sheet | **A new chat each time**, attach `hiro_sheet_v1.png`, and start with the reference line below |
| **Background** | **No AI** | [../assets/grid-studio-1920x1080.png](../assets/grid-studio-1920x1080.png), built from the palette |
| **Motion** | **Code (limited animation)**, since 2026-12-04 | No AI video (decision 50): animate approved poses in `render/` with `alive`, `smear`, afterimages and squash/stretch ([style.md](../style.md#limited-animation-from-episode-3)). Missing a pose? Generate the still, not a clip. |
| **Putting Hiro on the set** | The editor's background remover (e.g. CapCut) | Generate Hiro on a plain flat background, cut him out, place him on the grid background |

**Reference line** (start every prompt after the sheet exists with this, and attach the sheet):

```
Use the attached character sheet as the exact reference for Hiro: same face, hair (tall cowlick, bright green streak at the front left), outfit, proportions and cel-shaded anime art style. Plain flat off-white background, 16:9 landscape, no text. Draw:
```

Then describe the shot. The Higgsfield prompts below translate directly: replace `@Hiro` with the reference line, skip the location element (use the background file instead), and keep everything else.

**(Retired 2026-12-04, kept for reference: we don't use AI video.)** For Veo clips, attach the still you want to animate and write: "Animate this image: [the motion]. Camera still. 2D cel-shaded anime animation; keep the flat illustrated style, no realistic or 3D shading. No text."

**Tips**
- Long chats drift, so start a new one per image, with the sheet attached.
- If a fix takes more than two tries, regenerate from scratch instead.
- Save every approved image into `brand/characters/hiro/` with a clear name (`hiro_newgrad_v1.png` and so on), so episodes reuse the same art.

## Making him in Higgsfield (the guide's Level 2 casting workflow)

> Reference only: we don't use Higgsfield, and its video steps (Seedance) are replaced by code animation (decision 50).

Use this section if and when we buy Higgsfield (see the pilot section above).

Work through these in order. Use **Create Image, aspect ratio 16:9, batch size 4**. Generate as many rounds as it takes; the character sheet is the one asset every episode depends on.

**Which model:** the guide's skill picks models per job. Test the character sheet prompt on 2–3 image models (a batch of 4 each) and keep the one whose anime style is cleanest. Then **use that same model for every character variant and for the location.** If you have the free Higgsfield skill installed in Claude, you can paste the prompts there and ask it to adapt them to the chosen model.

### 1. Character sheet → save as character element `Hiro`

```
Character turnaround sheet of one original anime character, full body, shown three times side by side on a plain off-white background: front view, side view facing right, back view. Identical character, outfit and proportions in all three views, neutral standing pose, arms relaxed at his sides.
The character: Hiro, a 23-year-old young man with a lean build and average height. Spiky, messy jet-black hair with a navy tint, one tall cowlick sticking straight up at the crown, and a single bright green streak in the front left of his fringe. Determined dark eyes with faint tired shadows under them, a confident half-smile.
Outfit: an oversized navy-blue blazer with the sleeves pushed up to the elbows, worn over a light-gray hoodie with the hood lying outside the blazer collar. A small round green pin with an upward arrow on the left lapel. A lanyard around his neck holding a blank gray ID badge card. Slim charcoal trousers. White high-top sneakers with bright green laces.
Style: modern cel-shaded anime illustration, clean confident lineart, flat colors with one soft shadow tone, subtle paper grain, bright even lighting. No text, no letters, no logos, no watermark, nothing in the background.
```

**Check before saving:** the green streak is in all three views; the cowlick is visible; the badge is blank; the sleeves are pushed up; there's no text anywhere; the face matches across views. Save it with ⋯ → Create element → Image element, name `Hiro`, category **Character**.

### 2. Expression sheet (for reaction shots)

```
Expression sheet of @Hiro, head and shoulders only, six panels in a 3x2 grid on a plain off-white background, same character and outfit in every panel: 1) determined grin, 2) shocked with wide eyes and a sweat drop, 3) exhausted at 2 a.m. with bags under his eyes, 4) thinking with a hand on his chin, 5) triumphant shout with a raised fist, 6) nervous smile with a tiny wave. Modern cel-shaded anime illustration, clean lineart, flat colors. No text, no panel numbers.
```

### 3. The studio → save as location element `Grid Studio`

```
Empty minimalist studio set for an animated explainer video: a pale blue-gray wall covered in faint graph-paper grid lines, meeting a slightly darker floor at a soft horizon line about one third from the bottom. Soft, even, bright lighting, lots of empty space, no objects, no people, no text. Flat anime background art, clean and calm.
```

Use the **same model as the character sheet**. Save it as a **Location** element.

### 4. Level badge → save as prop element `Badge`

```
Four blank ID badges hanging from lanyards, side by side on a plain off-white background: gray, blue, purple, gold. Rounded rectangle cards with a clip at the top, completely blank, no text, no logos. Cel-shaded anime prop illustration, clean lineart, flat colors.
```

### 5. Test shot (to check the elements work together)

```
@Hiro standing in @Grid Studio, full body, front view, centered, determined grin, hands in his blazer pockets. Cel-shaded anime illustration, 16:9. No text.
```

Then try **Turn to video** on it with **Seedance Draft at 480p** (the guide's credit-saving trick, [16:54](https://www.youtube.com/watch?v=vUr95tjMedQ&t=1014s)), with a simple motion: "Hiro looks up at the camera and grins, slight idle sway, camera still. 2D cel-shaded anime animation; keep the flat illustrated style, no realistic or 3D shading." If he still looks like Hiro in motion, the casting works.

## Keeping him animated (not realistic)

Hiro is a **2D anime character**, but the guide's examples are photorealistic, and some of its tools pull that way:

- **Don't use Soul ID for Hiro.** Soul ID ([33:10](https://www.youtube.com/watch?v=vUr95tjMedQ&t=1990s)) builds a *realistic* likeness of a real person from photos. Hiro comes from the character sheet only.
- **The model decides the style as much as the prompt does.** The guide's realistic picks (e.g. FLUX.2 Pro for the photo-real monkey) may push toward semi-realistic faces and skin. If a batch comes back looking 3D, painterly or photo-like, switch models rather than rewording.
- **Lock the style in every video prompt.** Video models drift toward realism when the motion gets complex. End every Seedance prompt with: "2D cel-shaded anime animation; keep the flat illustrated style, no realistic or 3D shading."
- **Reject drift early.** Any take where his face gets realistic shading or his proportions change goes in the bin, even if the motion is great.

## Episode 1 variants: Hiro in six "forms"

Episode 1 shows Hiro as each type of job seeker (one character, six costumes; the same trick AnimeGainz used for body types). Generate each one with `@Hiro` attached, pick the best of 4, and save each as its own character element.

| Element name | Prompt addition (after "Full body, front view, @Hiro, standing on a plain off-white background,") |
|---|---|
| `Hiro NewGrad` | "wearing only the gray hoodie (no blazer), a graduation cap tilted on his head, holding a rolled diploma, a backpack on one shoulder, hopeful grin" |
| `Hiro Switcher` | "wearing a café barista apron over the hoodie with the navy blazer on top, holding a laptop under one arm, looking off to the side, thoughtful" |
| `Hiro LaidOff` | "wearing a full navy suit with a loosened tie and light stubble, holding a cardboard box of desk items (a plant, a mug), tired but steady expression" |
| `Hiro Returner` | "wearing a cozy oatmeal cardigan over the hoodie, a travel backpack, looking a little nervous but hopeful" |
| `Hiro Overqualified` | "wearing a sharp three-piece suit and thin glasses, carrying a tall stack of certificates and degrees under one arm, polite but slightly bored expression" |
| `Hiro Perfect` | "his normal outfit, perfectly neat, holding up a flawless resume, confident smile" (the editor makes him fade out to show he's invisible to searches) |

End every prompt with: "Same face and hair as @Hiro, green streak visible. Modern cel-shaded anime illustration, clean lineart, flat colors. No text."
