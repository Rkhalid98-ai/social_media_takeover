"""Generate images with OpenAI's image API, using approved images as references.

This does what the browser runs did in ChatGPT, directly: attach the master sheet
(and other approved art) as references so the character stays consistent.

The API key is read from the OPENAI_API_KEY environment variable or from a `.env`
file at the repo root (git ignores it). The key is never printed.

usage:
    python tools/gen_image.py "<prompt>" --ref brand/characters/hiro/hiro_sheet_v1.png --out review/hiro_test.png
    python tools/gen_image.py "<prompt>" --ref <img> --ref <img> --out <file.png> [--size 1536x1024]
                              [--quality high|medium|low] [--transparent] [--n 2] [--model gpt-image-2.6-sunburst]

Models (tested 2026-12-03): gpt-image-2.6-sunburst is the default (supports --transparent, about 4x fewer
output tokens); gpt-image-2 matches the ChatGPT art most exactly but has no transparent background.
    python tools/gen_image.py --list-models

Each call appends a row to logs/image_generations.csv (time, model, prompt, refs, output, token usage).
"""
import argparse
import base64
import csv
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "logs" / "image_generations.csv"


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("--ref", action="append", default=[], help="reference image (repeatable)")
    ap.add_argument("--out", help="output .png path (with --n > 1, _1, _2 ... are added)")
    ap.add_argument("--size", default="1536x1024", help="e.g. 1536x1024 (landscape), 1024x1024, auto")
    ap.add_argument("--quality", default="high", choices=["high", "medium", "low", "auto"])
    ap.add_argument("--transparent", action="store_true", help="transparent background (no cutout needed)")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--model", default=None, help="default: OPENAI_IMAGE_MODEL from .env, else gpt-image-2.6-sunburst")
    ap.add_argument("--list-models", action="store_true", help="list the image models this key can use")
    args = ap.parse_args()

    load_env()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("No OPENAI_API_KEY. Put it in a .env file at the repo root (see .env.example).")
    from openai import OpenAI
    client = OpenAI()

    if args.list_models:
        names = sorted(m.id for m in client.models.list() if "image" in m.id)
        print("\n".join(names) or "(no image models visible to this key)")
        return
    if not args.prompt or not args.out:
        ap.error("a prompt and --out are required")

    model = args.model or os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2.6-sunburst")
    params = dict(model=model, prompt=args.prompt, size=args.size, quality=args.quality, n=args.n, output_format="png")
    if args.transparent:
        params["background"] = "transparent"

    import openai
    files = [open(ROOT / r if not Path(r).is_absolute() else r, "rb") for r in args.ref]
    try:
        resp = client.images.edit(image=files, **params) if files else client.images.generate(**params)
    except openai.APIError as e:  # e.g. no credits, bad model name, unsupported parameter
        sys.exit(f"OpenAI error ({getattr(e, 'status_code', '?')}): {getattr(e, 'message', e)}")
    finally:
        for f in files:
            f.close()

    out = Path(args.out)
    out = out if out.is_absolute() else ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    saved = []
    for i, item in enumerate(resp.data, 1):
        path = out if len(resp.data) == 1 else out.with_name(f"{out.stem}_{i}{out.suffix}")
        path.write_bytes(base64.b64decode(item.b64_json))
        if args.transparent:  # the API leaves the figure at ~99% opacity and a 1/255 haze; snap both
            from PIL import Image
            im = Image.open(path).convert("RGBA")
            im.putalpha(im.getchannel("A").point(lambda v: 0 if v <= 8 else 255 if v >= 245 else v))
            im.save(path)
        saved.append(path)
        print(f"saved {path.relative_to(ROOT)}")

    usage = getattr(resp, "usage", None)
    tin = getattr(usage, "input_tokens", "") if usage else ""
    tout = getattr(usage, "output_tokens", "") if usage else ""
    print(f"model {model} · tokens in {tin} · out {tout}")
    LOG.parent.mkdir(exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["time", "model", "size", "quality", "transparent", "refs", "prompt", "outputs", "input_tokens", "output_tokens"])
        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), model, args.size, args.quality, args.transparent,
                    ";".join(args.ref), args.prompt[:300], ";".join(str(p.relative_to(ROOT)) for p in saved), tin, tout])


if __name__ == "__main__":
    main()
