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
