"""Key-frame contact sheet of the exported Episode 2: a frame at every scene's still moments, taken from the mp4.

usage:
    python render/ep02_contact_sheet.py [out.jpg]   # default: export/ep02_v1_contact_sheet.jpg
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "render"))
from ep02_full import section_id, timeline  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

video = ROOT / "episodes/02-beat-the-7-second-scan/export/ep02_v1.mp4"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "episodes/02-beat-the-7-second-scan/export/ep02_v1_contact_sheet.jpg"
scenes, total = timeline()
moments = []
for sc in scenes:
    for t in sc.stills():
        t = min(t, sc.span - 0.35)
        moments.append((sc.start + t, section_id(sc)))
tw, th, cols = 384, 216, 6
rows = (len(moments) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (tw + 6) + 6, rows * (th + 30) + 70), (32, 36, 44))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype(str(ROOT / "brand/fonts/ArchivoBlack-Regular.ttf"), 18)
d.text((8, 14), f"Episode 2 · Beat the 7-Second Scan · ep02_v1.mp4 · {int(total // 60)}:{total % 60:04.1f} · "
                f"{len(moments)} key frames from the export", font=ImageFont.truetype(
    str(ROOT / "brand/fonts/ArchivoBlack-Regular.ttf"), 26), fill=(242, 179, 61))
tmp = ROOT / "review/_frame.png"
for i, (gt, sid) in enumerate(moments):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{gt:.3f}", "-i", str(video), "-frames:v", "1", str(tmp)],
                   check=True)
    im = Image.open(tmp).convert("RGB").resize((tw, th), Image.LANCZOS)
    r, c = divmod(i, cols)
    x, y = 6 + c * (tw + 6), 64 + r * (th + 30)
    sheet.paste(im, (x, y + 24))
    d.text((x, y + 2), f"§{sid}  {int(gt // 60)}:{gt % 60:04.1f}", font=f, fill=(255, 255, 255))
tmp.unlink()
sheet.save(out, quality=88)
print(out, sheet.size, len(moments), "frames")
