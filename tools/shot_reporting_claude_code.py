# Capture the Reporting rows for Claude Code's own issue_refund calls (MCP caller "claude-code") on 28 Nov:
# runs with only the amount rule (allowed) and runs with the pinned rule (denied at policy).
import re
await page.goto("https://app.agntid.ai/reporting", wait_until="domcontentloaded")
await page.wait_for_timeout(4000)
print("url:", page.url.split("?")[0])
cdp = await ctx.new_cdp_session(page)
await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1900, "height": 1700, "deviceScaleFactor": 1.5, "mobile": False})
try:
    await page.locator('input[placeholder*="Filter by tool"]').fill("issue_refund")
    rows = page.locator("tbody tr")
    for _ in range(14):
        await page.wait_for_timeout(1500)
        if await rows.count(): break
    n = await rows.count()
    texts = [await rows.nth(i).inner_text() for i in range(n)]
    idx = [i for i, t in enumerate(texts) if re.search(r"claude-code\s*\n?\s*.*claude-code", t.replace("\t", " "), re.S) and re.search(r"08:(2[0-9]|3[0-9])", t)]
    print("rows", n, "match", idx)
    for i in idx: print("  ", " | ".join(x.strip() for x in texts[i].split("\n") if x.strip())[:230])
    if idx:
        a, b = rows.nth(idx[0]), rows.nth(idx[-1])
        await a.evaluate("e => e.scrollIntoView({block: 'start'})"); await page.wait_for_timeout(700)
        ba, bb = await a.bounding_box(), await b.bounding_box()
        await page.screenshot(path="evidence/reporting-claude-code-before-after.png", clip={"x": ba["x"], "y": ba["y"], "width": ba["width"], "height": bb["y"] + bb["height"] - ba["y"]})
        print("shot:", round(ba["width"]), round(bb["y"] + bb["height"] - ba["y"]), "contiguous:", idx == list(range(idx[0], idx[-1] + 1)))
finally:
    await cdp.send("Emulation.clearDeviceMetricsOverride")
