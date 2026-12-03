# Next session: finish Episode 1

> **Done 2026-12-03** (no-plug cut): see [PIPELINE.md](../../PIPELINE.md) step 7–9. Still to do before publishing: re-record the narration on a paid ElevenLabs plan and re-render. Kept as a template for the next episode's prompt.

**How to use:** start a **new** Claude Code session in this repo (so the ElevenLabs tools load), fill in the three service lines if you can, and paste everything inside the box.

Written 2026-12-03, at the end of the session that built the hook animatic. Status then: art done, clip 01 recorded (take 1), hook animatic rendered, ElevenLabs connected, OpenAI image API working with $10 of credit.

````text
Let's finish Episode 1 ("Every Type of Job Seeker") end to end: a complete, publish-ready 16:9 video.

First read CLAUDE.md, PIPELINE.md, DECISIONS.md, render/README.md, brand/style.md, brand/voice.md, brand/characters/hiro.md and everything in episodes/01-every-type-of-job-seeker/. Then commit any uncommitted changes from the last session before starting.

MY INPUTS (fill in, or leave blank)
- Service name:
- What it does, in one line:
- Free offer / what the CTA should say:
If these are blank, make the "no-plug" version: skip clips 06 and 12b, render the episode without them, and keep the CTA generic ("the link is in our bio"). Never invent service details.

WHAT "DONE" MEANS
1. Narration: record every clip in narration.md with the ElevenLabs tools, saving to episodes/01-every-type-of-job-seeker/audio/ with the file names in narration.md. Use the same voice as take 1 ("hiro scripts"; look up its ID, model and settings). Before recording the rest, make clip 01 at its current speed and at speed 0.93 and ask me which to use. That's the only voice checkpoint. Check every clip's pace (target about 205 words per minute in the hook, about 188 overall), pauses and levels; re-record any outlier once.
2. Word timestamps: get them for every clip (ElevenLabs speech-to-text, or timestamps from the speech call), save them as JSON next to each clip, and use them for exact caption timing.
3. Art: generate anything the script's directions need that we don't have yet (for example extra Hiro poses or expressions, recruiter and hiring-manager silhouettes) with tools/gen_image.py (default gpt-image-2.6-sunburst, --transparent, with brand/characters/hiro/hiro_sheet_v1.png and hiro_hands-in-pockets_v1.png as --ref). Review each image against the art checklist in PIPELINE.md before using it, and save approved art into brand/. Spend cap: $3 of OpenAI credit for this episode (token usage is logged in logs/image_generations.csv). Ask me before going over.
4. Render: move the shared pieces of render/ep01_hook_animatic.py into render/kit.py, then build render/ep01_full.py, which renders every section from script.md's directions. Follow the scene grammar in render/README.md and the devices in brand/style.md (quest title cards, quest tracker, stamps, charts, funnel gauge, quest calendar, level-badge pop, the boss health bar teaser at the end). Render section by section, review key-frame stills of each section yourself (caption readability, overlaps, Hiro's streak on the right side of the picture), fix what's wrong, then render the whole episode.
5. Sound: add background music and sound effects (whoosh, pop, stamp, card flip). Generate them with ElevenLabs if my plan allows commercial use of them. Keep the music well under the voice, put a sound effect on every graphic entrance, and finish at about −14 LUFS with peaks under −1 dBFS.
6. Export: episodes/01-every-type-of-job-seeker/export/ep01_v1.mp4 (1920×1080, 30 fps, H.264 + AAC); a cover image (cover_v1.png: "WHICH ONE ARE YOU?" over the six forms on the set, built from frames/lineup_preview.png); and the Instagram caption (caption.txt, from the template in script.md).
7. Docs and git: update PIPELINE.md (status and lessons learned), DECISIONS.md, brand/voice.md (the final voice, model and settings) and render/README.md. Commit after each milestone (narration, art, render, final). Don't commit video files over 25 MB; git-ignore them and note where they are.

RULES
- Ask me only about: the voice choice in step 1, going over a spend cap, or anything about the service. Otherwise keep going, decide sensibly, and write the reason in DECISIONS.md.
- If the ElevenLabs tools aren't available in this session, stop and tell me (the browser fallback is prompts/claude-in-chrome/04-episode-1-voiceover.md).
- Check my ElevenLabs plan before recording. If it's Free, tell me: the free plan can't be used commercially. Stay within the plan's credits and ask before buying more.
- At the end, show me: the final video path, a key-frame contact sheet of the whole episode, the total runtime, the total cost (OpenAI tokens and ElevenLabs credits), and anything you weren't sure about.
````
