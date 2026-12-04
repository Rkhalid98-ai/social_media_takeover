# Social profiles: bios, links and caption rules

Written 2026-12-04. The page name and handle are still open (DECISIONS.md); these bios work with any of them.

## Bios

| Platform | Bio | Link |
|---|---|---|
| Instagram (150 chars) | Your job hunt, played like an RPG 🎮<br>Find your type. Do the quest. Level up.<br>We're building LandedBy: the grind on auto ⬇️ | `https://landedby.com/?utm_source=instagram&utm_medium=bio&utm_campaign=bio` |
| TikTok (80 chars) | Your job hunt, played like an RPG 🎮 Join the LandedBy waitlist ⬇️ | `https://landedby.com/?utm_source=tiktok&utm_medium=bio&utm_campaign=bio` |
| YouTube (About) | Your job hunt, played like an RPG. Every episode sorts job seekers into types, explains why each one gets stuck, and gives you a quest you can do this week, backed by real hiring research. We're building LandedBy: it finds jobs that fit you, tailors your resume and cover letter to each one, and applies for you. Join the waitlist below. | Channel link "Join the LandedBy waitlist": `https://landedby.com/?utm_source=youtube&utm_medium=bio&utm_campaign=bio` |

## Captions (per episode, in `episodes/NN/export/`)

- **Instagram** (`caption_instagram.txt`): hook question first (only ~125 characters show before "more"), the payoff and "save this", one LandedBy line with **"Comment LANDED"** (auto-DM sends `...utm_source=instagram&utm_medium=dm&utm_campaign=epNN&utm_content=autodm`), sources, 3–5 hashtags. No URL in the caption (not clickable). Post the **`_instagram.mp4`** cut, which shows the comment prompt.
- **TikTok** (`caption_tiktok.txt`): hook question + one waitlist line + hashtags. Post the standard cut (no auto-DM there).
- **YouTube** (`youtube.txt`): title, description with the clickable per-episode link (`utm_medium=description&utm_campaign=epNN`), chapters, sources. Post the standard cut.
- Pin a comment on Instagram: "Which type are you? 👇 Comment LANDED for the waitlist link."

## Tracking links

`https://landedby.com/?utm_source=<instagram|tiktok|youtube>&utm_medium=<bio|description|dm>&utm_campaign=<bio|ep01|ep02…>&utm_content=<optional>`

All lowercase. The site should store these on landing and send them with the waitlist form (hidden fields), so every signup records where it came from.

## Covers (per episode, in `episodes/NN/export/`)

- **Instagram and TikTok:** `cover_vertical_v1.png` (1080x1920). Upload it as the cover; Instagram's profile grid shows the middle 3:4, so everything important sits between y=240 and y=1680.
- **YouTube:** `thumb_youtube_v1.png` (1280x720): a big reaction face, four words, six small faces. It has to read at thumbnail size.
- Made with `render/ep01_covers.py` from approved art; text is added in code, never by the image model.

## Profile picture (2026-12-04)

Hiro's head-and-shoulders portrait ([hiro_portrait-blue_v1.png](../brand/characters/hiro/hiro_portrait-blue_v1.png), transparent) on three backgrounds, 1080×1080, composed for Instagram's circle crop (face centered, readable at 32 px):

| Option | File | Note |
|---|---|---|
| **B: offer green (recommended)** | [avatar_b_v1.png](../brand/avatar/avatar_b_v1.png) | Strongest at feed size: black hair on green, the brand's "win" color |
| A: arena navy, glowing grid | [avatar_a_v1.png](../brand/avatar/avatar_a_v1.png) | Matches Episode 2, but dark hair merges with the dark background when tiny |
| C: grid paper, gold ring | [avatar_c_v1.png](../brand/avatar/avatar_c_v1.png) | Clean; blends into Instagram's white interface |

Use the same picture on TikTok and YouTube so the page is recognizable everywhere.

