# Teardown: @animegainzofficial

Captured 2026-12-03 from https://www.instagram.com/animegainzofficial/ (all 32 posts) and the matching YouTube channel, https://youtube.com/@anime-gainz.

| | |
|---|---|
| Followers | **137,443** (following 10) |
| Posts | 32, the first on **2026-11-12**: about 3 weeks to 137K |
| Total views | 22.6M (4 videos account for 87% of them) |
| Niche | "Simple, science-based fitness advice to help you build muscle, lose fat, and level up your physique." |
| Funnel | Bio → `topchallenger.app/ios` (with `utm_source=ig&utm_medium=social&utm_content=link_in_bio`), a free workout logger that gives XP. Other bio links: an Android waitlist, TikTok, YouTube. |

Files here (how they were made: [../METHOD.md](../METHOD.md)):
- [reels.csv](reels.csv): every post with its views, likes, comments, shares, length and format, sorted by views
- [posts.json](posts.json): the same data plus the profile, bio links and **full captions**
- [youtube_matches.csv](youtube_matches.csv): which YouTube video each post matches, with view counts on both platforms
- [scripts/](scripts/): narration from YouTube's auto-captions, named by Instagram rank. 11 saved so far (the top 8 plus three flops for contrast); re-run the captions step to add the other 18 matches.
- [frames/](frames/): contact sheets of the top 3 videos (`overview` = 20 frames spread across the video, `first30s` = one frame every 2.5 s)

## 1. The finding that matters most: long landscape videos, not reels

| Format | Posts | Median views | Best | Median length |
|---|---|---|---|---|
| **Long, 16:9 landscape** | 21 | **145,658** | 10,163,405 | 5 min 52 s |
| Short, 9:16 vertical | 11 | 19,310 | 81,804 | 47 s |

- All 12 of the most-viewed posts are long landscape videos. The account stopped posting shorts after 25 Nov.
- **The same videos also go out on their YouTube channel**, where they barely register: "Isometric Holds" has about 3.5K views there and **10.2M** on Instagram; "Train Your Hands" has about 1.8K there and **5.7M** on Instagram.
- Timeline: the YouTube channel started on 2026-10-03, and 15 long videos existed before the Instagram account's first post (2026-11-12). Instagram launched with some of that backlog. From then on, each new video was published on both platforms within 0–3 days of each other, Instagram often first.
- These are YouTube-style explainers posted on Instagram, where little else like them competes. **This arbitrage is the real strategy.** The anime character is the packaging.

## 2. Topics: what hit and what flopped

| Views | Topic | Pattern |
|---|---|---|
| 10.2M | Isometric holds | A neglected *method* with a large payoff |
| 5.7M | Train your hands | A neglected *body part* that holds everything else back |
| 2.5M | Every body type | *Find yourself*: a sorting video where each viewer looks for their own type |
| 1.4M | Tendons → pull-ups | A *hidden cause* of a visible result |
| 556K | 10-minute home abs | Fast and needs no equipment |
| 510K | Bone training | *Myth-bust* ("milk barely helps; jumping does") |
| 335K | Fix posture | A visible problem anyone can fix at home |
| 32K | Workout split tier list | Insider gym-goer topic ❌ |
| 22K | Train like Goku | Riding on borrowed IP ❌ |
| 9K / 7K | "Laziest way", "7 levels" (11–14 min) | Too long, too recent to judge |

The winners share four traits: **broad appeal (not just gym-goers), counter-intuitive, actionable at home, and backed by research.** Topics only regular gym-goers care about, and topics borrowed from anime franchises, flopped.

## 3. Script blueprint

Every long video follows this sequence. Measured pace: **about 185–193 words per minute** across whole videos and **about 205 in the first 15 seconds**; 875–1,395 words per video.

| Beat | When | Example (Isometric Holds, 10.2M) |
|---|---|---|
| **Counter-intuitive hook** | 0:00 | "Your muscles are actually stronger when they hold still than when they lift…" |
| **Promise + number** | ~0:10 | "So here are six holds you can do right at home." |
| **Open loop** | ~0:15 | "And the one that builds strength the fastest only lasts about five seconds." |
| (Optional) **Mechanism / "before the N…"** | 0:20–1:15 | "But before the five, you need to know where your grip actually comes from…" |
| **Technique 1…N** | the body | Each one gives: name → exact steps → common mistake → "a review of 26 studies found…" → sets/reps/rest → an easier version → an at-home alternative |
| **Bridges** between techniques | | "The push-up hold trains your upper body, so now let's train your legs." |
| **Open loop paid off** | middle | "Now, remember how I said… This is it." |
| **Product plug** | **45–55% in** | "Those extra seconds are easy to forget. **So we built Top Challenger**, a free app where you log every hold… every workout earns XP, so you literally level up." |
| **Bonus reason** | late | "There's one more reason you need these holds, and it has nothing to do with muscle…" (blood pressure) |
| **Copyable weekly plan** | end | "Monday: … Wednesday: … Friday: repeat. Busy day? Do just this, 5 minutes." |
| **Realistic expectations + safety** | end | "Give it about 12 weeks… stop if a joint actually hurts." |
| **CTA stack** | final 15 s | "Tonight, do X → log it in Top Challenger → **comment which one you're starting with** → subscribe so you catch the next episode. Let's go." |

Anime language runs throughout: *training arc, final form, episode, the hero holds his stance, level up, XP*. The product fits the same story, since the app turns workouts into XP.

## 4. Visual system (see [frames/](frames/))

- **One recurring original character** in every shot, with a fixed design: spiky black hair, shirtless, black gi pants with a gold crescent emblem, black wristbands. (The design is clearly inspired by Goku, a legal risk we should avoid; see the plan.) Other cast members are the same character in different body types or silhouettes.
- **A plain cream "paper" background** most of the time, with occasional flat teal or blue scenes for data.
- **Infographic overlays** in place of stock footage: fill gauges (HOLD vs LIFT), bar charts ("your hold times, week 1–4"), stopwatches, effort dials (7/10), muscle heat-map highlights, red ✕ and "SKIP IT" stamps, a weekly calendar grid.
- **Devices that keep viewers watching:**
  - "Mystery card" grid: 6 cards marked **?**, flipped one at a time, with the open-loop card outlined in red.
  - Progress tracker in the top-left corner (thumbnails 1–6, the current one highlighted, finished ones ticked).
  - Manga-style title cards ("TECHNIQUE TWO / THE SPLIT SQUAT HOLD") with speed lines.
  - "FINAL FORM" reveal with a light burst behind the character.
- **Captions:** bold condensed white capitals, a few words at a time, with key words colored (red, green, purple).
- **Ending:** a phone mockup of the app next to the character, then a "COMMENTS" speech bubble.
- **Grid covers:** 2–4 huge words ("THE 5-SECOND HOLD", "V-TAPER", "WHAT LEVEL ARE YOU?") above the character.

## 5. Posting and captions

- **Cadence:** 4 posts on day 1, then 1–3 a day for 3 weeks. That rate came from a 15-video backlog plus **about one new 5–7 minute video a day** through late November, which suggests a heavily templated or automated pipeline. The first breakout (5.7M) came on **day 4**.
- **Caption template:** a title line → "Did you know…" in 1–3 sentences → "I built a free app called Top Challenger that lets you track and log your workouts, then gives you XP to level up" → 3–4 hashtags, always including the branded `#topchallengerapp` (on 26 of 32 posts).
- **Engagement on the hits:** about 6.7 likes and 2.5 shares per 100 views. The top video had **307K shares** (3%). These videos spread through DM shares and saves, not through the follower feed.
- About **6 new followers per 1,000 views** across the account (137K followers ÷ 22.6M views).

## 6. How it's probably made (inferred from the frames, not confirmed)

- The character shots look like AI images animated into short clips: motion blur, small camera moves, one consistent character. That matches the "elements + Seedance" workflow in our [Higgsfield tutorial notes](../../videos/2026-11-16_the-ultimate-beginners-guide-to-higgsfield-ai/notes.md).
- The overlays (tracker, cards, charts, captions) are reusable motion-graphics templates (After Effects, CapCut or code), filled in again for each episode.
- The narration is one consistent voiceover, most likely AI-generated.
