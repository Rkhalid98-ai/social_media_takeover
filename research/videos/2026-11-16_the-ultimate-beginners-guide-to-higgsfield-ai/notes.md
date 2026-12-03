# Notes: The Ultimate Beginner's Guide to Higgsfield AI

Source: [Metics Media on YouTube](https://www.youtube.com/watch?v=vUr95tjMedQ), published 2026-11-16, 1:11:28. Full text in [transcript.md](transcript.md).

A start-to-finish walkthrough of Higgsfield AI (image, video and voice generation) in five levels, using Claude to write every prompt. It ends by connecting Claude to Higgsfield so Claude does the generating as well. Model names and prices are as of November 2026; Higgsfield changes them often.

## The stack

| Tool | Role |
|---|---|
| **Higgsfield** (Starter / Plus / Ultra plans) | Generates images, video, voice; stores reusable "elements" |
| **Claude desktop app** + free Higgsfield skill | Writes Higgsfield-ready prompts; voice dictation is the creator's preferred input |
| **Higgsfield MCP connector** in Claude | Lets Claude run Higgsfield directly from a chat (level 5) |
| **Video editor** (Premiere Pro, CapCut, DaVinci Resolve) | Final cut: splice takes, add music and sound effects |

Free skill (from the video description): https://drive.google.com/file/d/1po1zgt191-mtprp1zbZ0-4pHQU1ZF1cd/view. The Higgsfield signup link in the description is an affiliate link.

## The five levels

1. **Generating** ([8:06](https://www.youtube.com/watch?v=vUr95tjMedQ&t=486s)). Image → Create Image. The prompt bar has references (+), elements (@), model, aspect ratio, quality and batch size. One image cost 6.5 credits; a batch of 4 cost 26. "Turn to video" sends the image to the video page (Seedance 2.5). Audio → Text to Speech with ElevenLabs voices; there are also Voice Change and Translate.
2. **Casting** ([24:08](https://www.youtube.com/watch?v=vUr95tjMedQ&t=1448s)). The same prompt gives a different result every time, so anything that must stay the same is saved as an **element**: a character, location or prop. Save one with ⋯ → Create element → Image element. Characters go on a three-angle character sheet. **Soul ID** (Image → Soul ID Character) needs 20+ photos of you from different angles. Then generate a character sheet of you in a specific outfit and save it as a character element. In a prompt, refer to elements by exact name, e.g. `@Briefcase`; a wrong name shows red.
3. **Remixing** ([42:38](https://www.youtube.com/watch?v=vUr95tjMedQ&t=2558s)). The **Genjutsu** tool: Motion Transfer, Object Swap, and a Motion Library with a Trending tab. Pick a trend → Recreate → swap the image for your character → generate at 480p → upscale (Video → Edit Video → Upscale, model *Topaz Starlight Precise*, up to 4K). Then post it to TikTok, Reels or Shorts the same day.
4. **Directing** ([47:45](https://www.youtube.com/watch?v=vUr95tjMedQ&t=2865s)). **Cinema Studio** keeps a multi-scene story in one project. The creator switches its default model to Seedance 2.5 Draft because the default is inconsistent. Each scene runs 10–15 s (never more than 20 s) at batch size 2. Pick the better take, upscale it and delete the rest. Scenes chain together into one continuous story.
5. **Automating** ([1:02:24](https://www.youtube.com/watch?v=vUr95tjMedQ&t=3744s)). Add Higgsfield as a custom connector in Claude (Customize → Connectors → Add custom connector, using the URL from Higgsfield's MCP menu). Then describe a scene in one chat. Claude replies with a shot list and the credit cost, generates a draft on "Go", and upscales it once approved. It can also create new elements and take attached references or voice clips. The creator made the opening film this way.

## Tactics worth reusing

- **Draft first.** Generate on *Seedance 2.5 Draft* at 480p to check the motion, then click "Generate in 1080p" only for the take you keep. This is the main way to save credits.
- **Iterate by giving Claude feedback** ("more circular swing, crowd reacts more") instead of re-rolling the same prompt.
- **Keep characters and locations on the same image model** so they match. Switch models only for a special need, such as rendering a real logo onto a prop.
- **Use batch size 4 when making elements** and keep the best one.
- **Tell Claude your element names exactly**, or fix them in the prompt with `@`.
- **Real voice lines:** an MP3 attachment doesn't carry the voice over. Export the recording as a video over a black screen, attach it, and refer to it as `@Video 1`.
- **Splice takes:** use the first half of one take and the second half of another.
- **The creator's two "secrets":** (1) run the whole thing from Claude with the MCP connector; (2) finish in an editor with your own music and sound effects.

## How this applies to our project

- **Level 3 (trend remixing)** gets you volume fastest: a consistent page character, posted on trending formats the same day.
- **Level 2 (elements and Soul ID)** gives a page a recognizable persona, human or AI, that looks the same in every post.
- **Prop elements** can be your own product or logo, so a digital product shows up the same way in every video.
- **Level 5** suggests installing the Higgsfield skill and MCP connector in Claude as part of this workspace's setup.
