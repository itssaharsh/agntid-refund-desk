"""Record the signed-in portal tab (CDP screencast) into numbered JPEG frames with their times, for a fallback clip.
Records only the page itself, never the browser's own UI; stops after SECONDS or on Ctrl-C.

usage: CDP_URL=http://127.0.0.1:9223 .venv/bin/python tools/screencast.py <out_dir> [seconds]
Then: final/clip.py frames <out_dir> <out.mp4>
"""
import asyncio
import base64
import json
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")
from playwright.async_api import async_playwright


async def main(out: str, seconds: float) -> None:
    os.makedirs(out, exist_ok=True)
    frames = []
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(os.environ.get("CDP_URL", "http://127.0.0.1:9223"))
        page = next(pg for pg in browser.contexts[0].pages if "app.agntid.ai" in pg.url)
        cdp = await browser.contexts[0].new_cdp_session(page)

        async def on_frame(ev):
            name = f"{out}/f{len(frames):05d}.jpg"
            open(name, "wb").write(base64.b64decode(ev["data"]))
            frames.append((os.path.basename(name), time.time()))
            await cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})

        cdp.on("Page.screencastFrame", lambda ev: asyncio.ensure_future(on_frame(ev)))
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 85, "maxWidth": 1920, "maxHeight": 1080})
        try:
            await asyncio.sleep(seconds)
        except asyncio.CancelledError:
            pass
        finally:
            await cdp.send("Page.stopScreencast")
            json.dump({"frames": frames, "end": time.time()}, open(f"{out}/frames.json", "w"))
            print(len(frames), "frames ->", out)


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 120))
    except KeyboardInterrupt:
        pass
