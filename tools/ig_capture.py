"""Step 1 of an Instagram teardown: browse a profile and save its raw data.

Opens Chrome on a separate, empty profile (your normal Chrome is never touched).
The first time, it waits up to 15 minutes for you to log in to Instagram in that
window. It then opens the profile, expands the bio, scrolls the grid, opens the
Reels tab, and saves every JSON data response the page receives.

usage:
    python tools/ig_capture.py <handle> [--raw DIR] [--session DIR]

--raw      where raw responses go (default: <temp>/ig-teardown/<handle>).
           Keep this OUT of the repo: it includes your own feed and account info.
--session  the separate Chrome profile holding the Instagram login
           (default: <temp>/ig-teardown-session). Delete it when you're done.
"""
import argparse
import sys
import json
import random
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def log(*a):
    print(*a, flush=True)


def pause(lo=2.0, hi=4.0):
    time.sleep(random.uniform(lo, hi))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("handle")
    ap.add_argument("--raw", default=None)
    ap.add_argument("--session", default=str(Path(tempfile.gettempdir()) / "ig-teardown-session"))
    args = ap.parse_args()

    raw = Path(args.raw or Path(tempfile.gettempdir()) / "ig-teardown" / args.handle)
    resp_dir = raw / "responses"
    resp_dir.mkdir(parents=True, exist_ok=True)
    counter = {"n": len(list(resp_dir.glob("*.json")))}

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            args.session, channel="chrome", headless=False, viewport={"width": 1280, "height": 900}
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        def on_response(resp):
            url = resp.url
            if "instagram.com" not in url or not ("/graphql" in url or "/api/v1/" in url):
                return
            try:
                text = resp.text()
            except Exception:
                return
            if not text or text[0] not in "{[":
                return
            counter["n"] += 1
            req = resp.request
            meta = {"url": url, "status": resp.status, "friendly_name": req.headers.get("x-fb-friendly-name")}
            (resp_dir / f"{counter['n']:03d}.json").write_text(
                json.dumps({"meta": meta, "body": text}, ensure_ascii=False), encoding="utf-8")

        def logged_in():
            return any(c["name"] == "sessionid" and c["value"] for c in ctx.cookies("https://www.instagram.com"))

        if not logged_in():
            page.goto("https://www.instagram.com/accounts/login/")
            log("Log in to Instagram in the Chrome window that just opened (waiting up to 15 min)...")
            deadline = time.time() + 900
            while not logged_in():
                if time.time() > deadline:
                    log("Timed out waiting for login.")
                    ctx.close()
                    raise SystemExit(2)
                time.sleep(3)
            log("Logged in.")
            pause(4, 6)

        page.on("response", on_response)
        page.goto(f"https://www.instagram.com/{args.handle}/", wait_until="domcontentloaded")
        page.wait_for_timeout(6000)
        try:
            page.get_by_text("more", exact=True).first.click(timeout=3000)
            page.wait_for_timeout(1500)
        except Exception:
            pass
        page.screenshot(path=str(raw / "profile.png"))
        for _ in range(10):
            page.mouse.wheel(0, 1400)
            pause()

        page.goto(f"https://www.instagram.com/{args.handle}/reels/", wait_until="domcontentloaded")
        page.wait_for_timeout(6000)
        for _ in range(8):
            page.mouse.wheel(0, 1400)
            pause()

        ctx.close()
    log(f"Saved {counter['n']} responses to {raw}")
    log(f"Next: python tools/ig_dataset.py {args.handle} --raw \"{raw}\"")


if __name__ == "__main__":
    main()
