"""Tiny command runner for the signed-in portal tab (CDP on 127.0.0.1:9222).

usage: do.py 'goto /runtimes' 'click View Details' 'snap 3000'
commands:
  goto <path|url>          navigate the portal tab
  click <name>             click button/link/tab/menuitem/checkbox by accessible name (exact, then substring), else visible text
  clicksel <css/pw sel>    click by selector
  fill <selector> :: <v>   fill input
  fillph <placeholder|label> :: <v>
  press <key>
  wait <ms>
  snap [maxchars]          print url + visible text + controls
  text <selector>          print inner text of selector
  js <expr>                evaluate JS and print result
"""
import asyncio, os, re, sys, warnings
warnings.filterwarnings("ignore")
from playwright.async_api import async_playwright

BASE = "https://app.agntid.ai"

async def snap(page, n=4000):
    await page.wait_for_timeout(900)
    print("URL:", page.url)
    txt = await page.inner_text("body")
    txt = re.sub(r"\n\s*\n+", "\n", txt)
    txt = re.sub(r"achr_bt_[A-Za-z0-9]+", "[token]", txt)
    txt = re.sub(r"sk-ant-[A-Za-z0-9_\-]{12,}", "[key]", txt)
    # drop the constant left navigation
    nav_end = txt.find("\nDocs\nToggle theme\n")
    if 0 < nav_end < 600:
        txt = txt[nav_end:].split("\n", 4)[-1]
    print(txt[:n])
    ctl = await page.eval_on_selector_all(
        "button, [role=button], [role=tab], [role=menuitem], [role=switch], [role=checkbox], input, select, textarea",
        """els => els.filter(e => e.offsetParent !== null).map(e => {
            const t = (e.innerText || e.getAttribute('aria-label') || e.placeholder || e.name || e.title || '').trim().replace(/\\s+/g,' ').slice(0,45);
            const k = e.tagName === 'INPUT' ? 'I[' + (e.type||'') + ']' : e.tagName === 'SELECT' ? 'S' : e.tagName === 'TEXTAREA' ? 'T' : (e.getAttribute('role') || 'b');
            const st = e.getAttribute('aria-checked') || e.getAttribute('aria-selected') || (e.disabled ? 'disabled' : '');
            return k + ':' + t + (st ? '(' + st + ')' : '');
        }).filter(s => s.length > 4)""")
    skip = {"b:Toggle theme", "b:Build Information"}
    print("CONTROLS:", " | ".join(c for c in dict.fromkeys(ctl) if c not in skip and not c.endswith("'s Org") and len(c) > 4)[:2500])

async def click(page, name):
    for role in ("button", "tab", "link", "menuitem", "switch", "checkbox", "radio", "option"):
        for exact in (True, False):
            loc = page.get_by_role(role, name=name, exact=exact)
            n = await loc.count()
            if n:
                for i in range(n):
                    if await loc.nth(i).is_visible():
                        await loc.nth(i).click()
                        return f"{role}{'=' if exact else '~'}"
    loc = page.get_by_text(name, exact=False)
    n = await loc.count()
    for i in range(n):
        if await loc.nth(i).is_visible():
            await loc.nth(i).click()
            return "text"
    raise SystemExit(f"NOT FOUND: {name}")

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(os.environ.get("CDP_URL", "http://127.0.0.1:9222"))
        ctx = browser.contexts[0]
        page = next((pg for pg in ctx.pages if "app.agntid.ai" in pg.url), None) or await ctx.new_page()
        page.set_default_timeout(12000)
        for cmd in sys.argv[1:]:
            op, _, arg = cmd.partition(" ")
            arg = arg.strip()
            if op == "goto":
                await page.goto(arg if arg.startswith("http") else BASE + arg, wait_until="domcontentloaded")
                await page.wait_for_timeout(1500)
            elif op == "click":
                print(f"[click {arg!r} via {await click(page, arg)}]")
                await page.wait_for_timeout(700)
            elif op == "clicksel":
                await page.locator(arg).first.click(); await page.wait_for_timeout(700)
            elif op == "fill":
                sel, _, val = arg.partition(" :: ")
                await page.locator(sel).first.fill(val)
            elif op == "fillph":
                key, _, val = arg.partition(" :: ")
                loc = page.get_by_placeholder(key)
                if not await loc.count(): loc = page.get_by_label(key)
                await loc.first.fill(val)
            elif op == "press":
                await page.keyboard.press(arg)
            elif op == "wait":
                await page.wait_for_timeout(int(arg))
            elif op == "snap":
                await snap(page, int(arg) if arg else 4000)
            elif op == "text":
                print(await page.locator(arg).first.inner_text())
            elif op == "js":
                print(await page.evaluate(arg))
            else:
                raise SystemExit("unknown op " + op)

asyncio.run(main())
