"""Drive the already-open, signed-in Chromium over CDP (local debugging port only).

usage: pw.py <script.py> [url-substring]
The script runs with `page`, `ctx`, `browser` in scope and may `await`.
Nothing here reads cookies or storage; never point it at pages that display tokens.
"""
import asyncio, os, sys, textwrap, warnings
warnings.filterwarnings("ignore")
from playwright.async_api import async_playwright

async def main():
    code = open(sys.argv[1]).read()
    want = sys.argv[2] if len(sys.argv) > 2 else None
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(os.environ.get("CDP_URL", "http://127.0.0.1:9222"))
        ctx = browser.contexts[0]
        page = None
        if want:
            for pg in ctx.pages:
                if want in pg.url:
                    page = pg
                    break
        if page is None:
            page = ctx.pages[0] if (ctx.pages and not want) else await ctx.new_page()
        page.set_default_timeout(15000)
        ns = {"page": page, "ctx": ctx, "browser": browser, "asyncio": asyncio}
        src = "async def __run(page, ctx, browser):\n" + textwrap.indent(code, "    ")
        exec(src, ns)
        await ns["__run"](page, ctx, browser)

asyncio.run(main())
