# Narrator voice

Status: **auditioning (2026-12-03).** No voice chosen yet. Fill in "The chosen voice" below after [Run 3](../prompts/claude-in-chrome/03-narrator-voice-audition.md).

## Who's talking

The narrator is an **off-screen guide** who talks to the viewer ("you"). **It isn't Hiro.** Hiro is the viewer's stand-in on screen and never speaks, only reacts (gasps, cheers, a sweat drop). That means no lip-sync, ever, which keeps production simple.

## Tool and plan

- **ElevenLabs**, with a voice made in **Voice Design** (an original voice generated from a description), not a stock library voice that other pages already use.
- **Audition on the free plan; record on Starter or higher.** The free plan can't be used commercially. Audio generated while subscribed to a paid plan keeps its commercial license even after cancelling. Starter (about $6 a month, 30,000 credits) covers Episode 1 (about 6,100 characters) with room for retakes. Daily episodes would need Creator.
- Free fallback if ElevenLabs doesn't work out: Gemini's text-to-speech in Google AI Studio (it also designs voices). Check its commercial-use terms first.

## Voice descriptions to audition

The preview text for all four is Episode 1's hook. A female narrator alongside a male hero is worth hearing too; it gives the page two distinct presences.

| | Name | Description (paste into Voice Design) |
|---|---|---|
| A | Friendly coach | A young American man in his mid-twenties with a warm, clear, confident voice, like a friendly older brother who survived a tough job hunt and now coaches you through yours. Upbeat but grounded, a hint of a smile in the voice, natural conversational rhythm, medium pace, crisp diction. Studio-quality close-mic recording, no background noise, no music. |
| B | Arc announcer | A young American man in his early twenties, energetic and punchy, like an anime narrator announcing the next arc, leaning on key words for drama but always clear and easy to follow. Medium-fast pace, bright tone, crisp diction. Studio-quality close-mic recording, no background noise, no music. |
| C | Calm mentor | An American man in his early thirties with a calm, warm, slightly deep voice, like a trusted career mentor explaining something simply. Relaxed, reassuring and confident, medium pace, clear diction. Studio-quality close-mic recording, no background noise, no music. |
| D | Recruiter friend | A young American woman in her mid-twenties with a warm, sharp, confident voice, like a friend who works in recruiting and tells you how hiring really works. Upbeat and conversational, medium pace, crisp diction, a hint of humor. Studio-quality close-mic recording, no background noise, no music. |

**What to listen for:** do you trust it within 3 seconds? Is it still pleasant after 6 minutes (energetic voices can get tiring)? Is it clear at 1.25× speed (many viewers speed videos up)? Does it fit a page about stressful job hunts (encouraging, not salesy)?

## The chosen voice

*(fill in after Run 3)*

| | |
|---|---|
| Voice name in ElevenLabs | `Arc Narrator` |
| Came from | description ? |
| Model | ? |
| Settings | speed ?, stability ?, similarity ?, style ? |
| Pace | target **about 188 words per minute** overall and **about 205 in hooks** (AnimeGainz measured: 185–193 overall, 180–216 in the first 15 s). Episode 1 then runs about 5:52. |

### Take 1 measurements (Episode 1 hook, 2026-12-03)

From `episodes/01-every-type-of-job-seeker/audio/takes/01_hook_take1.mp3`. The download's file name suggests the voice is called **"hiro scripts"**, made with Voice Design ("gen"), stability 50, model "m2" (probably Multilingual v2). Confirm in ElevenLabs.

| Measure | Take 1 | Target | Verdict |
|---|---|---|---|
| Length | 17.4 s for 65 words | about 19 s | |
| Pace | **224 words per minute** | about 205 in a hook | A little fast, about 4% quicker than AnimeGainz's fastest hook. If it sounds rushed, set speed to about **0.93** |
| Pauses between sentence groups | 0.30 s, 0.28 s | 0.3–0.5 s | Tight |
| Loudness | −17.9 LUFS, peak −2.8 dBFS | normalize to about −14 LUFS in the final mix | Fine (no clipping, steady level) |

## Rules for every episode

- **Same voice, model and settings every time.** A changed setting sounds like a different person.
- **Record one clip per script section** (from the episode's `narration.md`), so one section can be redone without re-recording the rest.
- **Spell out numbers** in the narration text ("twelve thousand", "sixty-two percent").
- Re-record a clip if it mispronounces a word, adds or drops a word, or changes tone mid-sentence. Claude Code checks each clip's length against its word count to catch pacing problems.
