# Narrator voice

Status: **chosen (2026-12-03): "hiro scripts", Multilingual v2, speed 0.93.** See [The chosen voice](#the-chosen-voice). Episode 1 was recorded on the Free plan as a draft and must be re-recorded on a paid plan before publishing.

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

**Chosen 2026-12-03** by the owner from two clip 01 auditions (speed 1.00 at 228 words per minute against speed 0.93 at 211). Use these exact values for every clip of every episode.

| | |
|---|---|
| Voice name in ElevenLabs | **`hiro scripts`** (the name "Arc Narrator" was never set; don't rename it, or saved flows lose track) |
| Voice ID | `HVPop0GtCmA4Mpst2MJu` |
| Came from | Voice Design, description **A "Friendly coach"** (below) |
| Model | **`eleven_multilingual_v2`** (Multilingual v2), language `en`, output `mp3_44100_128` |
| Settings | **speed 0.93**, stability 0.50, similarity 0.75, style 0, speaker boost on |
| Pace | target **about 188 words per minute** overall and **about 205 in hooks** (AnimeGainz measured: 185–193 overall, 180–216 in the first 15 s). Episode 1 came out at **189 overall, 211 in the hook**. |
| How it's recorded | By Claude Code through the ElevenLabs plugin: one **flow** per episode ([Episode 1 narration](https://elevenlabs.io/app/flows/uwoEGqIZ4YsIhPQtp3M6)), one text-to-speech node per clip with the settings above, one take per run. The speech call returns **word timestamps**, saved as `<clip>.words.json` next to each mp3 with [tools/narration_qc.py](../tools/narration_qc.py), which also measures pace, pauses and levels. |
| Cost | About 1 credit per character: Episode 1's 12 clips were 5,730 credits, plus auditions (682) and five re-records (2,610). |

> **Update 2026-12-04: re-recorded on the Creator plan (licensed), all 14 clips including the LandedBy plug; the Free draft is gone.** Earlier note: It was recorded on the **Free plan** (owner's choice, 2026-12-03), so it can't be used commercially, and upgrading later doesn't license it. Before publishing: upgrade to Starter or higher, re-run the same nodes in the flow (about 5,730 credits), re-save the words with `narration_qc.py`, and re-render. Nothing else changes.

### Episode 1 measurements (final takes, 2026-12-03)

Pace is words over the whole file. Pauses are the audio's real silences at each sentence boundary (ElevenLabs' word end times run into the following silence, so gaps between timestamps understate pauses).

| Clip | Length | Words per minute | Sentence pauses | LUFS / peak | Take |
|---|---|---|---|---|---|
| 01 Hook | 18.5 s | 211 (target 205) | 0.16–0.37 s | −18.1 / −2.1 | audition at speed 0.93 |
| 02 Seven-second problem | 15.4 s | 191 | 0.37–0.63 s | −18.2 / −2.4 | 1 |
| 03 New Grad | 42.6 s | 186 | 0.21–0.70 s | −17.7 / −2.0 | 1 |
| 04 Career Switcher | 43.0 s | 197 | 0.15–0.71 s | −17.8 / −1.7 | 2 (take 1 had a 1.2 s dead-air pause) |
| 05 Laid-Off Pro | 39.3 s | 189 | 0.22–0.84 s | −18.2 / −2.3 | 1 |
| 07 Gap Returner | 35.9 s | 195 | 0.16–0.51 s | −18.0 / −1.9 | 1 |
| 08 Overqualified | 33.8 s | 193 | 0.25–0.69 s | −17.9 / −1.5 | 2 (take 1 was 206, +10%) |
| 09 Perfect-on-Paper | 45.9 s | 173 (−8%) | 0.21–0.77 s | −18.3 / −2.2 | 1 (take 2 was slower, 166) |
| 10 Track your numbers | 17.9 s | 174 | 0.28–0.40 s | −17.4 / −2.3 | 2 (take 1 ran sentences together, 0.10 s pauses) |
| 11 A week you can copy | 16.0 s | 187 | 0.24–0.41 s | −17.5 / −2.1 | 1 |
| 12a Expectations | 7.5 s | 209 (+11%) | 0.23 s | −18.6 / −2.9 | 1 (take 2 was faster, 223) |
| 12c CTA close | 8.4 s | 194 | 0.26 s | −18.4 / −1.9 | 1 |
| **Total** | **5:24** | **189** | | about −18 | 1,024 words |

Alternate takes are in `episodes/01-every-type-of-job-seeker/audio/takes/`. Clips 06 and 12b (the service) aren't recorded yet.

**What the takes taught us:** one re-record fixes most outliers, but takes vary by ±10% in pace at the same settings, so judge each take on its numbers. Short clips (under 10 s) swing the most.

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
