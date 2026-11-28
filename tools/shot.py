"""Screenshot the signed-in portal tab (main content only, no sidebar with the account name).

usage: shot.py out.png [--sel CSS] [--full] [--scale 2]
"""
import argparse, asyncio, warnings
warnings.filterwarnings("ignore")
from playwright.async_api import async_playwright


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--sel", default="main"); ap.add_argument("--full", action="store_true")
    ap.add_argument("--scale", type=float, default=2.0); ap.add_argument("--maxh", type=int, default=0)
    a = ap.parse_args()
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctx = browser.contexts[0]
        page = next(pg for pg in ctx.pages if "app.agntid.ai" in pg.url)
        cdp = await ctx.new_cdp_session(page)
        vp = await page.evaluate("({w: window.innerWidth, h: window.innerHeight})")
        await cdp.send("Emulation.setDeviceMetricsOverride", {"width": vp["w"], "height": vp["h"], "deviceScaleFactor": a.scale, "mobile": False})
        try:
            loc = page.locator(a.sel).first
            if a.maxh:
                box = await loc.bounding_box()
                await page.screenshot(path=a.out, clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": min(box["height"], a.maxh)})
            else:
                await loc.screenshot(path=a.out)
        finally:
            await cdp.send("Emulation.clearDeviceMetricsOverride")
        print("saved", a.out)

asyncio.run(main())
