# Decisions log

Newest last. Each entry: what was decided, why, and where the details live. Open decisions are at the bottom.

## 2026-12-03

| # | Decision | Why | Details |
|---|---|---|---|
| 1 | This repo is the workspace for AI-driven social pages that funnel to our own products; reference material is kept here as transcripts | One place to build up the playbook and refer back to | [README.md](README.md), [CLAUDE.md](CLAUDE.md) |
| 2 | Model the page on **@animegainzofficial**: long 16:9 animated explainers posted to Instagram | Their long videos got a median of 146K views against 19K for their reels; 137K followers in about 3 weeks | [teardown](research/instagram/animegainzofficial/README.md) |
| 3 | **Niche: job seekers.** Product: the owner's service that applies to jobs for people | The owner's business; the format fits a high-stakes, much-shared problem | [plan](strategy/instagram-job-seeker-page.md) |
| 4 | Copy their **structure**, not their look or character. Our world is "a game interface on graph paper" | Their character is Goku-inspired (a legal risk); a distinct look builds our own brand | [style.md](brand/style.md) |
| 5 | Hero **Hiro** (working name): an original 2D anime character, a 23-year-old job seeker; a lanyard badge shows his level | The viewer's stand-in; the badge is a progress device that runs across episodes | [hiro.md](brand/characters/hiro.md) |
| 6 | **Episode 1: "Every Type of Job Seeker"**, built on the structure of their 2.5M "Every Body Type" video | A sorting video works for everyone, needs no hard statistics in the hook, and sets up the series | [script.md](episodes/01-every-type-of-job-seeker/script.md) |
| 7 | Every statistic must have a source and allowed wording; myths are listed and left out | The audience is anxious and the advice affects income | [research.md](episodes/01-every-type-of-job-seeker/research.md) |
| 8 | **ChatGPT + Gemini first, not Higgsfield** | The format is mostly stills plus graphics; Higgsfield's credits expire monthly and it has billing complaints; the tutorial was affiliate-driven. Buy it only if the pilot hits consistency, video or volume limits, and then monthly. | [plan §0](strategy/instagram-job-seeker-page.md) |
| 9 | Hiro stays **animated** (no Soul ID, no realistic models) | The brand look; realism drift ruins consistency | [hiro.md](brand/characters/hiro.md) |
| 10 | **Automate generation with the Claude browser extension**, in runs with checkpoints for human judgment | The owner already has it; checkpoints keep taste decisions with the owner | [PIPELINE.md](PIPELINE.md) |
| 11 | **Master sheet: the ChatGPT 14:39 try** | The only one that passed all 8 checks (the streak on the specified side, the arrow pin, the side view facing right) | [hiro_sheet_v1.png](brand/characters/hiro/hiro_sheet_v1.png) |
| 12 | Episode 1 art approved (9 of 9) and cut out with our own tool | Consistent face and streak; clean cutouts verified on dark | [approved assets](brand/characters/hiro.md#approved-assets) |
| 13 | **Narrator: ElevenLabs with an original Voice Design voice**, an off-screen guide; **Hiro never speaks** | A unique voice rather than the stock voices everyone uses; no lip-sync needed. Audition on free, record on Starter (commercial license) | [voice.md](brand/voice.md) |
| 14 | **Pace target corrected to about 188 words per minute** (about 205 in hooks) | Measured from AnimeGainz's real narration; the earlier 165 was an assumption. Episode 1 is now about 5:52. | [voice.md](brand/voice.md) |
| 15 | **Render animatics and rough cuts in code** (`render/`, Python + ffmpeg) before any manual editing | The first hook animatic rendered in about 9 seconds and is easy to change; this is the route to a daily pace | [render/README.md](render/README.md) |
| 16 | Caption text uses **darker green and gold** on white labels | The brand shades were unreadable as text in the first animatic | [style.md](brand/style.md) |
| 17 | Brand font **Archivo Black** is stored in the repo | Free (OFL license); keeps renders on-brand on any machine | [brand/fonts/](brand/fonts/) |

| 18 | Give Claude Code **direct access**: the official ElevenLabs plugin (remote MCP, OAuth) and an OpenAI image tool in the repo (`tools/gen_image.py`) | Removes the copy-paste browser runs for generation; the ElevenLabs plugin also gives speech-to-text for exact caption timing | [PIPELINE.md](PIPELINE.md#direct-access-set-up-2026-12-03) |

| 19 | Use the **OpenAI API key already on this computer** (a Windows user variable) for image generation | The owner confirmed it's OK; they'll add credits when needed | [PIPELINE.md](PIPELINE.md#direct-access-set-up-2026-12-03) |

| 20 | Default image model: **gpt-image-2.6-sunburst**, with gpt-image-2 as the fallback | In the side-by-side test both matched Hiro; Sunburst gives transparent backgrounds natively (no cutout step) with about 4× fewer output tokens. One model per episode. | [comparison](brand/characters/hiro/tests/model_comparison_2026-12-03.png) |

| 21 | **Narrator: "hiro scripts", Multilingual v2, speed 0.93**, stability 0.5, similarity 0.75, style 0, speaker boost on | The owner picked it from two clip 01 auditions: speed 0.93 gave 211 words per minute with real pauses, close to the 205 hook target; 1.00 gave 228 with almost none. Episode 1 overall came out at 189 (target 188). | [voice.md](brand/voice.md#the-chosen-voice) |
| 22 | **Episode 1 narration recorded on the Free plan as a draft** | The owner's choice, so the episode could be finished now. Free-plan audio isn't licensed for commercial use, and upgrading later doesn't license it, so the clips get re-recorded on a paid plan (same flow, same settings, about 5,730 credits) before publishing. | [voice.md](brand/voice.md#the-chosen-voice) |
| 23 | **"No-plug" Episode 1**: clips 06 and 12b skipped; the CTA says only "the link is in our bio", on screen and in the caption, with no new narration | The service isn't defined, and we don't invent service details. Adding a narrated line would change the script and need its own recording; the on-screen line can be swapped once the service exists. | [script.md](episodes/01-every-type-of-job-seeker/script.md) |
| 24 | **Word timestamps come from the speech call itself**, not a separate speech-to-text pass | ElevenLabs returns per-word alignment with every generation: exact for that audio, and free. Saved as `<clip>.words.json` next to each clip. | [tools/narration_qc.py](tools/narration_qc.py) |
| 25 | **Voice QC rule:** flag a clip if its pace is more than 8% off target, a sentence pause is under 0.12 s or over 0.9 s, or a peak is above −1 dBFS; re-record a flagged clip once and keep whichever take measures better | Takes vary about ±10% in pace at identical settings, so one retry fixes most problems without chasing perfection. Episode 1: 5 flagged, 3 fixed by the retry, 2 kept as take 1 (09 at −8%, 12a at +11%, both close). | [voice.md](brand/voice.md#episode-1-measurements-final-takes-2026-12-03) |

| 26 | **Sound effects and music are synthesized in code** (render/sound.py, numpy), not generated with ElevenLabs | The Free plan doesn't license ElevenLabs output for commercial use. Code-made sound is original, costs nothing and is reproducible. Kept in `brand/audio/` for every episode. Revisit (ElevenLabs effects/music) on a paid plan if they sound thin. | [render/sound.py](render/sound.py) |
| 27 | **The level-badge pop moves to the end of type 6** (all six quests done → Lv 2 CANDIDATE), since the plug where the script put it is cut | The badge is the series' progress device; doing every type's quest is a fair reason to level up, and it pays off the tracker. Hiro wears the blue badge from then on (sections 12a and 12c). When the plug returns, decide whether the pop stays here or moves back. | [ep01_full.py](render/ep01_full.py) |
| 28 | Six extra Hiro poses and three silhouettes generated for Episode 1 (~$0.49), including a **back view** for "pointing the wrong way" | The script's directions needed them; mirroring the existing art would put the streak on the wrong side. | [hiro.md](brand/characters/hiro.md#approved-assets) |
| 29 | **Shared renderer code lives in render/kit.py; one Scene class per section, timed by word timestamps**; sections render in parallel | A re-recorded clip re-times its graphics and captions automatically; new episodes reuse the devices. The whole episode renders in a few minutes. | [render/README.md](render/README.md) |
| 30 | Captions show statistics as digits ("12,000", "62%", "10×") while the voice says the words | Digits read faster on screen; the narration still spells them out for the voice (narration.md rule). | [render/README.md](render/README.md) |
| 31 | Section changes are whip pans in the hold after each clip; holds are 0.6 s, 1.1 s after a type (so the quest tick reads), 3.6 s after type 6 (level-up) and 3.2 s on the end card | In the first stills the quest tick landed 0.2 s before the whip and was invisible. | [render/README.md](render/README.md) |
| 32 | Exported videos (`episodes/*/export/*.mp4`) and render intermediates (`episodes/*/build/`) are git-ignored | ep01_v1.mp4 is 25.1 MB, over the 25 MB limit, and each version would add that again; it's rebuilt from the repo with one command (`render/ep01_full.py`). The cover, caption and contact sheet are committed. | [.gitignore](.gitignore) |

| 33 | **The LandedBy plug: "the grind on AUTO"** (clip 06 at the halfway mark, 12b in the CTA, end card, caption) | Owner's choice (2026-12-04) to drive waitlist signups: a red APPLICATIONS SENT counter crawls through types 1–3 so the viewer feels the grind, then an AUTO-APPLY toggle flips it and the counter races; FIND → TAILOR → APPLY ticks; "JOIN THE WAITLIST · LANDEDBY.COM" stays on screen while it's said. Only claims the owner confirmed (finds jobs, tailors resume and cover letter, applies); no promise of jobs or interviews; "be first in" is the only waitlist benefit claimed. | [script.md](episodes/01-every-type-of-job-seeker/script.md) |
| 34 | **Episode 1 re-recorded on ElevenLabs Creator** (all 14 clips, licensed); the Free-plan draft and ep01_v1 export deleted | Commercial license for publishing. Same voice and settings; 6 flagged clips re-recorded once, better takes kept. | [voice.md](brand/voice.md) |
| 35 | The voice says "Landed By" (two words); screen and caption say "LandedBy" | Spelled as one word, the voice could run it together. | [narration.md](episodes/01-every-type-of-job-seeker/narration.md) |

| 36 | **Two cuts of each episode:** the Instagram cut adds "COMMENT “LANDED” · WE'LL DM YOU THE LINK" (render with `--platform instagram`); TikTok and YouTube get the standard cut | Comment-to-DM only works where an auto-DM tool answers (Instagram); elsewhere the prompt would promise a DM that never comes. YouTube gets the clickable link in its description instead. | [strategy/social-profiles.md](strategy/social-profiles.md) |

## 2026-12-04 (Episode 2)

| # | Decision | Why | Details |
|---|---|---|---|
| 37 | **Episode 2: "Beat the 7-Second Scan (Boss Fight #1)"**: one boss fight, five moves, each takes 20 HP | Episode 1's end card promised it; the Ladders source was already checked; a fight frame justifies the extra animation and color the owner asked for | [script.md](episodes/02-beat-the-7-second-scan/script.md) |
| 38 | **Arena mode**: teaching on grid paper, fighting in the dark arena; the plug, the bonus and the CTA return to the studio | More color and motion without losing the brand; contrast keeps the fight exciting | [style.md](brand/style.md#arena-mode-added-in-episode-2) |
| 39 | **The Scan**, the first boss (an original stopwatch creature), design 1 of 2 | Matches Episode 1's teaser silhouette; the red rim segments read on the dark arena | [the-scan.md](brand/characters/the-scan.md) |
| 40 | **AI video through ElevenLabs (Seedance 2.5)** for 4 big beats, at **720p**; start frames composed in code | Owner's choice to use ElevenLabs video. 1080p would have cost 150K credits (more than the balance); 720p cost 67K and scales cleanly. Code-made start frames keep the characters exact. | [PIPELINE.md](PIPELINE.md#episode-2-2026-12-04) |
| 41 | **Ladders figures cited via HR Dive** (8 Nov 2018) | The PDF Episode 1 linked is gone (404) and the archive can't be fetched here; HR Dive quotes the findings directly. No sample size quoted. | [research.md](episodes/02-beat-the-7-second-scan/research.md) |
| 42 | **One resume levels up through the episode** (each move fixes one thing on the same page) | The viewer sees progress accumulate; the final resume becomes the "loot" | [kit.py](render/kit.py) `fight_resume` |
| 43 | **Battle music** (128 BPM, synthesized) under arena time; lo-fi elsewhere | Energy for the fight, calm for teaching; still $0 and license-free | [sound.py](render/sound.py) |
| 44 | **A −3 dBFS limiter for Episode 2's mix** (`limit_db`); Episode 1 unchanged | AAC overshoot on sharp impacts put the export at +0.7 dBTP | [PIPELINE.md](PIPELINE.md#episode-2-2026-12-04) |
| 45 | Hiro wears the **blue Lv 2 badge** in every Episode 2 pose; six new poses | Continuity with Episode 1's level-up; he doesn't level up again here (Lv 3 "Finalist" means interviews) | [hiro.md](brand/characters/hiro.md) |
| 46 | Comment prompt: **"Comment your new headline"** (plus "LANDED" on the Instagram cut) | Easy, on-topic, and every comment shows the episode working | [captions](episodes/02-beat-the-7-second-scan/export/) |
| 47 | Episode 2's CTA teases **Boss 2: "Tell me about yourself"** | Keeps the series promise going (plan topic #9) | [script.md](episodes/02-beat-the-7-second-scan/script.md) |
| 48 | **Narration spells it "résumé"** (with accents); captions still show RESUME | The owner heard "re-ZOOM" (the verb) in the first cut. An A/B test (accents vs "rez-oo-may") picked the accents. `tools/make_narration.py` applies it to every episode; `kit.deaccent` keeps captions and word lookups working. Episode 2's six affected clips were re-recorded (3,822 credits with retakes). | [voice.md](brand/voice.md#rules-for-every-episode), [make_narration.py](tools/make_narration.py) |
| 49 | **Episode 2's audio is encoded at 320 kbps AAC** (Episode 1 stays at 192k) | At 192k the encoder overshot one transient by 3 dB (+1.1 dBTP); 320k keeps the export at −1.9 dBTP with no other change | [ep02_full.py](render/ep02_full.py) |

## Still open

| Decision | Blocks |
|---|---|
| The landing page (landedby.com) going live, and a tagged bio link (`?utm_source=instagram&utm_campaign=ep01`) | Measuring this video's conversion |
| The page's name and handle | Covers, bio, channels |
| An Instagram auto-DM tool (ManyChat or similar) answering "LANDED" with the tagged waitlist link | The Instagram cut's comment prompt |
| Hiro's final name ("Hiro" is also the *Big Hero 6* lead) | Trademark check, captions that mention him |
| What the LandedBy waitlist offers beyond "be first in" (early access, a free batch, a founding price?) | A stronger reason to sign up now in Episode 2's plug |
| Whether to launch before the service is live (a waitlist?) | Launch date |
| A budget for AI video per episode (Episode 2 used 67K of the month's 122K ElevenLabs credits) | How many clips Episode 3 can have, or a plan upgrade |
| Boss 2's design ("Tell me about yourself"), teased as an interviewer's chair | Episode 3 |
| **Episode 1 says "re-ZOOM"** (23 times, clips 01–10): re-record those clips with "résumé" (~6,000 credits) | Publishing Episode 1. The owner chose to fix Episode 2 only for now (2026-12-04) |
