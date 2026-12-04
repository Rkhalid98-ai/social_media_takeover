"""Episode 2 covers, composed from approved art in arena mode (no AI-rendered text):

    export/cover_vertical_v1.png   1080x1920  Instagram Reels / TikTok cover; the title, Hiro and the boss sit
                                              inside the centered 1080x1440 area the profile grid (3:4) keeps
    export/thumb_youtube_v1.png    1280x720   YouTube thumbnail: Hiro's strike, the boss taking the hit, the title

usage:
    python render/ep02_covers.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import (GOLD, GREEN, INK, RED, ROOT, WHITE, Image, arena_background, boss, focus_lines, hp_bar,  # noqa: E402
                 impact, rim_lit)
from ep01_covers import label, paste_c, title_block  # noqa: E402

EP = ROOT / "episodes/02-beat-the-7-second-scan"


def arena(w, h, gx, gy):
    a = arena_background(8, gx, gy)
    s = max(w / a.width, h / a.height)
    a = a.resize((int(a.width * s), int(a.height * s)), Image.LANCZOS)
    x0 = (a.width - w) // 2
    return a.crop((x0, a.height - h, x0 + w, a.height)).copy()


def vertical():
    W, H = 1080, 1920
    img = arena(W, H, 1400, 700)
    img.alpha_composite(focus_lines(3, (255, 255, 255), 50, 960, 700).resize((1920, 1080)).crop((420, 0, 1500, 1080))
                        .resize((W, 1080)), (0, 420))
    paste_c(img, title_block(["BEAT THE", "7-SECOND SCAN"], 92, outline=RED), W / 2, 420)
    paste_c(img, boss(520), 760, 860)
    paste_c(img, impact(GREEN, 5, 150), 590, 900)
    hero = rim_lit("strike-blue", 860)
    img.alpha_composite(hero, (int(400 - hero.width / 2), 1660 - hero.height))
    paste_c(img, label("BOSS FIGHT #1", 40, WHITE, RED), 780, 1240)
    return img


def youtube():
    W, H = 1280, 720
    img = arena(W, H, 980, 360)
    b = boss(470)
    paste_c(img, b, 1000, 430)
    paste_c(img, impact(GREEN, 5, 150), 820, 470)
    hero = rim_lit("strike-blue", 760)
    img.alpha_composite(hero, (int(270 - hero.width / 2), 770 - hero.height))
    paste_c(img, title_block(["BEAT THE", "7-SECOND SCAN"], 74, pad=26, outline=RED), 830, 120)
    paste_c(img, hp_bar(20, 40, "BOSS 1", w=560).resize((448, 102)), 1010, 660)
    return img


def main():
    out = EP / "export"
    out.mkdir(parents=True, exist_ok=True)
    vertical().convert("RGB").save(out / "cover_vertical_v1.png")
    youtube().convert("RGB").save(out / "thumb_youtube_v1.png")
    print("wrote", out / "cover_vertical_v1.png", "and", out / "thumb_youtube_v1.png")


if __name__ == "__main__":
    main()
